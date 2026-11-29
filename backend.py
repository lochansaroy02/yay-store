# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 lochansaroy
"""Backend for Yay Store: yay/pacman access, AppStream catalog, ODRS ratings.

This module has no GUI dependencies.
"""

import fcntl
import gzip
import json
import os
import pty
import re
import select
import struct
import subprocess
import sys
import termios
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET

CACHE_DIR = os.path.join(
    os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "yay-store"
)
SWCATALOG = "/usr/share/swcatalog"
RATINGS_URL = "https://odrs.gnome.org/1.0/reviews/api/ratings"
RATINGS_MAX_AGE = 7 * 24 * 3600
CATALOG_CACHE_VERSION = 2
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
APP_TYPES = ("desktop-application", "console-application", "web-application")

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[()][0-9A-B]")
SEARCH_RE = re.compile(r"^(\S+)/(\S+) (\S+)(.*)$")

# AUR name variants that usually ship the same app as a repo package.
VARIANT_SUFFIXES = (
    "-bin",
    "-git",
    "-appimage",
    "-beta",
    "-nightly",
    "-stable",
    "-latest",
    "-electron",
    "-wayland",
    "-dev",
    "-edge",
    "-canary",
)
# Names that are almost never end-user apps (used by the "Apps" filter).
NON_APP_PREFIXES = (
    "lib",
    "python-",
    "python2-",
    "perl-",
    "ruby-",
    "haskell-",
    "r-",
    "lua-",
    "lua5",
    "go-",
    "rust-",
    "nodejs-",
    "php-",
    "ocaml-",
    "java-",
    "gst-",
    "qt5-",
    "qt6-",
    "kf5-",
    "kf6-",
    "ttf-",
    "otf-",
    "font-",
    "texlive-",
    "linux-firmware",
    "mingw-",
    "lib32-",
    "jdk",
    "jre",
    "gnome-shell-extension-",
    "vim-",
    "emacs-",
    "hunspell-",
    "aspell-",
)
NON_APP_SUFFIXES = (
    "-docs",
    "-doc",
    "-headers",
    "-dkms",
    "-devel",
    "-debug",
    "-data",
    "-common",
    "-l10n",
    "-i18n",
    "-firmware",
)

# Flags that make yay fully non-interactive and use polkit for root.
# yay/pacman still ask their real questions ("Proceed with installation?",
# provider choices, conflicts); the GUI shows them as buttons. Only yay's
# PKGBUILD review menus are answered up front.
YAY_COMMON = [
    "--color",
    "never",
    "--answerclean",
    "None",
    "--answerdiff",
    "None",
    "--answeredit",
    "None",
    "--answerupgrade",
    "None",
    "--sudo",
    "pkexec",
]


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def run_capture(args, timeout=120):
    try:
        res = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "LC_ALL": "C"},
        )
        return res.stdout
    except Exception:  # noqa: BLE001
        return ""


def human_count(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return str(n)


def strip_variant(name):
    base, changed = name, True
    while changed:
        changed = False
        for s in VARIANT_SUFFIXES:
            if base.endswith(s) and len(base) > len(s):
                base, changed = base[: -len(s)], True
    return base


def parse_search(output):
    pkgs, cur = [], None
    for line in output.splitlines():
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            if cur is not None:
                cur["desc"] = (cur["desc"] + " " + line.strip()).strip()
            continue
        m = SEARCH_RE.match(line)
        if not m:
            continue
        repo, name, ver, rest = m.groups()
        votes = re.search(r"\(\+(\d+) ([\d.]+)\)", rest)
        cur = {
            "repo": repo,
            "name": name,
            "version": ver,
            "desc": "",
            "installed": "(Installed" in rest,
            "out_of_date": "(Out-of-date" in rest,
            "votes": int(votes.group(1)) if votes else None,
            "popularity": float(votes.group(2)) if votes else None,
        }
        pkgs.append(cur)
    return pkgs


def list_updates():
    out = run_capture(["yay", "-Qu", "--color", "never"], timeout=180)
    ups = []
    for line in out.splitlines():
        m = re.match(r"^(\S+) (\S+) -> (\S+)", line.strip())
        if m:
            ups.append({"name": m.group(1), "old": m.group(2), "new": m.group(3)})
    return ups


def package_info(name):
    out = run_capture(["yay", "-Si", "--color", "never", name], timeout=60)
    if not out.strip():
        out = run_capture(["pacman", "-Qi", name])
    info = []
    for line in out.splitlines():
        if " : " in line and not line.startswith(" "):
            k, v = line.split(" : ", 1)
            info.append([k.strip(), v.strip()])
        elif info and line.strip():
            info[-1][1] += "  " + line.strip()
    return dict(info)


# --------------------------------------------------------------------------- #
# Catalog: AppStream metadata + ODRS ratings + pacman databases
# --------------------------------------------------------------------------- #
def _parse_component(el, origin):
    def text_of(tag, parent=el):
        for ch in parent.findall(tag):
            if ch.get(LANG) is None:
                return (ch.text or "").strip()
        return ""

    pkg = text_of("pkgname")
    if not pkg:
        return None
    desc = []
    d = next((x for x in el.findall("description") if x.get(LANG) is None), None)
    if d is not None:
        for ch in d.iter():
            if ch.tag in ("p", "li") and ch.get(LANG) is None:
                t = " ".join("".join(ch.itertext()).split())
                if t:
                    desc.append(("•  " if ch.tag == "li" else "") + t)

    icons, stock = {}, ""
    for ic in el.findall("icon"):
        kind, val = ic.get("type"), (ic.text or "").strip()
        if not val:
            continue
        if kind == "cached":
            w = ic.get("width") or "64"
            icons[w] = os.path.join(SWCATALOG, "icons", origin, f"{w}x{w}", val)
        elif kind == "local" and val.startswith("/"):
            icons.setdefault(ic.get("width") or "128", val)
        elif kind == "stock":
            stock = val

    shots = []
    for s in el.findall("screenshots/screenshot"):
        imgs = s.findall("image")
        best = None
        for im in imgs:  # prefer a mid-size thumbnail, else the source image
            w = int(im.get("width") or 0)
            if im.get("type") == "thumbnail" and 600 <= w <= 1000:
                best = im
                break
        if best is None:
            best = next((im for im in imgs if im.get("type") == "source"), None)
        if best is not None and best.text:
            shots.append(best.text.strip())
        if len(shots) >= 4:
            break

    dev = text_of("developer_name")
    if not dev:
        dv = el.find("developer")
        if dv is not None:
            dev = text_of("name", dv)
    homepage = ""
    for u in el.findall("url"):
        if u.get("type") == "homepage" and u.text:
            homepage = u.text.strip()
            break
    launch = ""
    for la in el.findall("launchable"):
        if la.get("type") == "desktop-id" and la.text:
            launch = la.text.strip()
            break
    keywords = [
        k.text.strip()
        for k in el.findall("keywords/keyword")
        if k.get(LANG) is None and k.text
    ]
    return {
        "id": text_of("id"),
        "type": el.get("type", ""),
        "pkg": pkg,
        "name": text_of("name") or pkg,
        "summary": text_of("summary"),
        "desc": desc,
        "icons": icons,
        "stock": stock,
        "shots": shots,
        "dev": dev,
        "homepage": homepage,
        "launch": launch,
        "license": text_of("project_license"),
        "categories": [c.text for c in el.findall("categories/category") if c.text],
        "keywords": keywords,
    }


def _type_rank(c):
    return {"desktop-application": 3, "console-application": 2}.get(c["type"], 1)


def parse_appstream():
    comps = {}
    xml_dir = os.path.join(SWCATALOG, "xml")
    for fn in sorted(os.listdir(xml_dir)):
        path = os.path.join(xml_dir, fn)
        opener = (
            gzip.open
            if fn.endswith(".xml.gz")
            else open
            if fn.endswith(".xml")
            else None
        )
        if opener is None:
            continue
        try:
            with opener(path, "rb") as fh:
                origin = ""
                for event, el in ET.iterparse(fh, events=("start", "end")):
                    if event == "start":
                        if el.tag == "components":
                            origin = el.get("origin", "")
                        continue
                    if el.tag != "component":
                        continue
                    c = _parse_component(el, origin)
                    el.clear()
                    if c and (
                        c["pkg"] not in comps
                        or _type_rank(c) > _type_rank(comps[c["pkg"]])
                    ):
                        comps[c["pkg"]] = c
        except Exception as e:  # noqa: BLE001
            print(f"[yay-store] could not read {path}: {e}", file=sys.stderr)
    return comps


# What kind of files a package installs -> used to pick a fitting icon.
_FILE_KINDS = (
    ("/usr/share/fonts/", "font"),
    ("/usr/lib/firmware/", "firmware"),
    ("/usr/lib/modules/", "kernel"),
    ("/usr/lib/python3", "python"),
    ("/usr/share/themes/", "theme"),
    ("/usr/share/icons/", "theme-icons"),
    ("/usr/lib/systemd/system/", "service"),
    ("/usr/bin/", "cli"),
    ("/usr/share/doc/", "docs"),
    ("/usr/include/", "headers"),
)


def scan_installed_files():
    """Per installed package: its .desktop launchers and the kinds of files it ships."""
    info = {}
    for line in run_capture(["pacman", "-Ql"], timeout=120).splitlines():
        pkg, _, path = line.partition(" ")
        if not path or path.endswith("/"):
            continue
        rec = info.get(pkg)
        if rec is None:
            rec = info[pkg] = {"desktop": [], "kinds": set()}
        if path.startswith("/usr/share/applications/") and path.endswith(".desktop"):
            rec["desktop"].append(path)
        elif path.startswith("/usr/lib/") and ".so" in path.rsplit("/", 1)[-1]:
            rec["kinds"].add("lib")
        for prefix, kind in _FILE_KINDS:
            if path.startswith(prefix):
                rec["kinds"].add(kind)
                break
    return info


def desktop_icon(paths, pkg):
    """Icon= value from a package's launchers, preferring a visible one named like the package."""

    def read(path):
        icon, hidden, in_entry = "", False, False
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    line = line.strip()
                    if line.startswith("["):
                        in_entry = line == "[Desktop Entry]"
                    elif in_entry and line.startswith("Icon="):
                        icon = line[5:].strip()
                    elif in_entry and line in ("NoDisplay=true", "Hidden=true"):
                        hidden = True
        except OSError:
            pass
        return icon, hidden

    fallback = ""
    for path in sorted(paths, key=lambda p: (pkg not in os.path.basename(p), p)):
        icon, hidden = read(path)
        if icon and not hidden:
            return icon
        fallback = fallback or icon
    return fallback


class Catalog:
    def __init__(self):
        self.comps = {}  # pkgname -> AppStream component
        self.ratings = {}  # appstream id -> star counts (raw ODRS)
        self.sync = {}  # pkgname -> (repo, version)
        self.installed = {}  # pkgname -> version
        self.explicit = set()  # explicitly installed pkgnames
        self.files = {}  # installed pkgname -> {"desktop": [...], "kinds": {...}}
        self._rating_cache = {}

    # ---- loading (call from worker threads) ----
    def load_pacman(self):
        sync = {}
        for line in run_capture(["pacman", "-Sl"]).splitlines():
            parts = line.split()
            if len(parts) >= 3:
                sync.setdefault(parts[1], (parts[0], parts[2]))
        installed = {}
        for line in run_capture(["pacman", "-Q"]).splitlines():
            parts = line.split()
            if len(parts) >= 2:
                installed[parts[0]] = parts[1]
        explicit = {
            line.strip()
            for line in run_capture(["pacman", "-Qqe"]).splitlines()
            if line.strip()
        }
        self.sync, self.installed, self.explicit = sync, installed, explicit

    def load_files(self):
        """Installed packages' launchers and file kinds (for icons). ~2-3 s, run after load_pacman."""
        self.files = scan_installed_files()

    def load_appstream(self):
        xml_dir = os.path.join(SWCATALOG, "xml")
        if not os.path.isdir(xml_dir):
            return
        key = [CATALOG_CACHE_VERSION] + sorted(
            [fn, os.path.getmtime(os.path.join(xml_dir, fn))]
            for fn in os.listdir(xml_dir)
        )
        cache = os.path.join(CACHE_DIR, "appstream.json")
        try:
            with open(cache) as fh:
                data = json.load(fh)
            if data.get("key") == key:
                self.comps = data["comps"]
                return
        except Exception:  # noqa: BLE001
            pass
        self.comps = parse_appstream()
        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            with open(cache + ".tmp", "w") as fh:
                json.dump({"key": key, "comps": self.comps}, fh)
            os.replace(cache + ".tmp", cache)
        except OSError:
            pass

    def load_ratings(self):
        path = os.path.join(CACHE_DIR, "ratings.json")
        stale = (
            not os.path.exists(path)
            or time.time() - os.path.getmtime(path) > RATINGS_MAX_AGE
        )
        if stale:
            try:
                req = urllib.request.Request(
                    RATINGS_URL, headers={"User-Agent": "yay-store/1.0"}
                )
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = r.read()
                json.loads(data)  # validate
                os.makedirs(CACHE_DIR, exist_ok=True)
                with open(path + ".tmp", "wb") as fh:
                    fh.write(data)
                os.replace(path + ".tmp", path)
            except Exception as e:  # noqa: BLE001
                print(f"[yay-store] ratings download failed: {e}", file=sys.stderr)
        try:
            with open(path) as fh:
                self.ratings = json.load(fh)
            self._rating_cache = {}
        except Exception:  # noqa: BLE001
            self.ratings = {}

    # ---- queries ----
    def lookup(self, name):
        """Return (component, is_fuzzy) for a package name."""
        c = self.comps.get(name)
        if c:
            return c, False
        base = strip_variant(name)
        if base != name and base in self.comps:
            return self.comps[base], True
        return None, False

    def rating(self, comp, name):
        """Return (average, count) or None."""
        ck = (comp["id"] if comp else "", name)
        if ck in self._rating_cache:
            return self._rating_cache[ck]
        keys = {name, name + ".desktop"}
        if comp:
            cid = comp["id"]
            keys |= {cid, cid + ".desktop", cid.removesuffix(".desktop"), comp["pkg"]}
            if comp.get("launch"):
                keys.add(comp["launch"])
        stars = [0] * 6
        for k in keys:
            r = self.ratings.get(k)
            if r:
                for i in range(1, 6):
                    stars[i] += r.get(f"star{i}", 0)
        total = sum(stars[1:])
        res = (sum(i * stars[i] for i in range(1, 6)) / total, total) if total else None
        self._rating_cache[ck] = res
        return res

    def enrich(self, p):
        comp, fuzzy = self.lookup(p["name"])
        p["comp"], p["fuzzy"] = comp, fuzzy
        p["rating"] = self.rating(None if fuzzy else comp, p["name"])
        p["installed"] = p["name"] in self.installed
        return p

    def pkg_from_sync(self, name):
        repo, ver = self.sync.get(name, ("aur", self.installed.get(name, "")))
        return self.enrich({"name": name, "repo": repo, "version": ver, "desc": ""})

    def search(self, terms):
        terms = [t.lower() for t in terms]
        out = []
        for pkg, c in self.comps.items():
            if c["type"] not in APP_TYPES or pkg not in self.sync:
                continue
            hay = " ".join([pkg, c["name"], c["summary"], *c["keywords"]]).lower()
            if all(t in hay for t in terms):
                out.append(pkg)
        return out

    def apps(self, categories=None):
        """Repo apps (optionally filtered by AppStream categories), most-rated first."""
        res = []
        for pkg, c in self.comps.items():
            if c["type"] != "desktop-application" or pkg not in self.sync:
                continue
            if categories and not set(c["categories"]) & set(categories):
                continue
            res.append(self.pkg_from_sync(pkg))
        res.sort(
            key=lambda p: (
                -(p["rating"][1] if p["rating"] else 0),
                p["comp"]["name"].lower(),
            )
        )
        return res


def is_app(p):
    c = p.get("comp")
    if c and c["type"] in APP_TYPES:
        return True
    n = p["name"]
    if n.startswith(NON_APP_PREFIXES) or n.endswith(NON_APP_SUFFIXES):
        return False
    # Repo packages without AppStream data are usually libraries/tools.
    return p["repo"] not in (
        "core",
        "extra",
        "multilib",
        "core-testing",
        "extra-testing",
    )


# --------------------------------------------------------------------------- #
# Process runner (pseudo-terminal, streamed output)
# --------------------------------------------------------------------------- #
class Runner:
    """Run a command in a wide pseudo-terminal; stream raw output, accept input."""

    def __init__(self, args, on_output, on_done):
        self.args, self.on_output, self.on_done = args, on_output, on_done
        self.proc = None
        self.master = None

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def write(self, text):
        if self.master is not None:
            try:
                os.write(self.master, text.encode())
            except OSError:
                pass

    def _run(self):
        master, slave = pty.openpty()
        # A wide terminal makes pacman print full package names and progress bars.
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 220, 0, 0))
        try:
            self.proc = subprocess.Popen(
                self.args,
                stdin=slave,
                stdout=slave,
                stderr=slave,
                close_fds=True,
                start_new_session=True,
                env={**os.environ, "TERM": "xterm", "LC_ALL": "C"},
            )
        except Exception as e:  # noqa: BLE001
            os.close(master)
            os.close(slave)
            self.on_output(f"Failed to start: {e}\n")
            self.on_done(127)
            return
        os.close(slave)
        self.master = master
        while True:
            try:
                r, _, _ = select.select([master], [], [], 0.2)
                if r:
                    data = os.read(master, 8192)
                    if not data:
                        break
                    self.on_output(data.decode("utf-8", "replace"))
                elif self.proc.poll() is not None:
                    break
            except OSError:
                break
        code = self.proc.wait()
        self.master = None
        os.close(master)
        self.on_done(code)

    def cancel(self):
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, 15)
            except Exception:  # noqa: BLE001
                pass


# --------------------------------------------------------------------------- #
# Progress / prompt parser for yay + pacman + makepkg output
# --------------------------------------------------------------------------- #
_SIZE = r"[\d.]+\s*[KMGT]?i?B"
DL_RE = re.compile(
    r"^\s*(?P<name>\S.*?)\s+(?P<size>"
    + _SIZE
    + r")\s+(?P<rate>"
    + _SIZE
    + r"/s)\s+(?P<eta>[\d:]+|--:--)\s+\[[^\]]*\]\s+(?P<pct>\d{1,3})%\s*$"
)
DL_START_RE = re.compile(
    r"^\s*(?P<name>[\w@.+-]+-[\w.:+~]+-[\w.]+-(?:x86_64|any|i686|aarch64|armv7h))(?:\s+downloading\.\.\.)?\s*$"
)
STEP_RE = re.compile(
    r"^\(\s*(?P<i>\d+)/\s*(?P<n>\d+)\)\s+(?P<what>.+?)\s+\[[^\]]*\]\s+(?P<pct>\d{1,3})%\s*$"
)
HOOK_RE = re.compile(r"^\(\s*(?P<i>\d+)/\s*(?P<n>\d+)\)\s+(?P<what>\S.*?)\s*$")
CURL_RE = re.compile(
    r"^\s*(?P<pct>\d{1,3})\s+(?P<total>[\d.]+[kMGT]?)\s+\d{1,3}\s+(?P<recv>[\d.]+[kMGT]?)\s+\d+\s+\S+\s+"
    r"(?P<avg>[\d.]+[kMGT]?)\s+\S+\s+\S+\s+(?P<spent>[\d:-]+)\s+(?P<left>[\d:-]+)\s+(?P<speed>[\d.]+[kMGT]?)\s*$"
)
GIT_RE = re.compile(r"(Receiving objects|Resolving deltas):\s+(\d+)%")
PKGLIST_RE = re.compile(r"^Packages \((\d+)\)\s*(.*)$")
YAY_LIST_RE = re.compile(r"^(AUR|Sync|Repo)\b[^(]*\((\d+)\):\s*(.*)$")
YESNO_RE = re.compile(r"\[([Yy])/([Nn])\]\s*$")
NUMBER_RE = re.compile(r"Enter a number \(default=(\d+)\):?\s*$")
OPTION_RE = re.compile(r"(\d+)\)\s+(\S+)")
MENU_RE = re.compile(r"\[(\w+)\](\w*)")
INSTALL_VERBS = ("installing", "upgrading", "reinstalling", "downgrading", "removing")


PARTIAL_ESC_RE = re.compile(r"\x1b(?:\[[0-9;?]*[ -/]*|[()])?$")


def _ws(text):
    return re.sub(r"\s+", " ", text).strip()


def split_pkg(token):
    """'vlc-3.0.21-1' -> ('vlc', '3.0.21-1')."""
    parts = token.strip().strip(",").rsplit("-", 2)
    if len(parts) == 3:
        return parts[0], parts[1] + "-" + parts[2]
    return token.strip(), ""


class OpParser:
    """Turns raw terminal output into progress state, prompts and a clean log."""

    PHASE_TEXT = {
        "preparing": "Preparing…",
        "sync": "Refreshing package lists…",
        "confirm": "Waiting for your answer",
        "download": "Downloading packages…",
        "verify": "Checking packages…",
        "install": "Installing…",
        "remove": "Removing…",
        "hooks": "Finishing up…",
        "aur": "Fetching build files…",
        "build": "Building from source…",
        "done": "Done",
    }

    def __init__(self):
        self.buf = ""
        self.raw_tail = ""  # incomplete escape sequence carried to the next chunk
        self.log = []
        self.recent = []  # last few clean lines, for prompt context
        self.packages = {}  # name -> dict
        self.order = []
        self.collecting = None  # "packages" while reading a wrapped "Packages (N)" list
        self.prompt = None
        self._prompt_key = None
        self.declined = False
        self.changed = True
        self.st = {
            "phase": "preparing",
            "phaseText": self.PHASE_TEXT["preparing"],
            "overall": 0.0,
            "indeterminate": True,
            "speed": "",
            "downloaded": "",
            "totalDownload": "",
            "installSize": "",
            "removeSize": "",
            "eta": "",
            "current": "",
            "currentPct": -1,
            "currentDetail": "",
            "step": "",
        }

    # ---------------------------------------------------------------- helpers
    def _set(self, **kw):
        for k, v in kw.items():
            if self.st.get(k) != v:
                self.st[k] = v
                self.changed = True

    def _phase(self, phase, text=None, indeterminate=None):
        self._set(phase=phase, phaseText=text or self.PHASE_TEXT.get(phase, phase))
        if indeterminate is not None:
            self._set(indeterminate=indeterminate)

    def _overall(self, value):
        value = max(0.0, min(1.0, value))
        if value > self.st["overall"]:
            self._set(overall=value)

    def _pkg(self, name, version="", kind="repo"):
        if name not in self.packages:
            if len(self.order) >= 2000:
                return None
            self.packages[name] = {
                "name": name,
                "version": version,
                "kind": kind,
                "status": "pending",
                "progress": -1,
            }
            self.order.append(name)
            self.changed = True
        p = self.packages[name]
        if version and not p["version"]:
            p["version"] = version
        if kind == "aur":
            p["kind"] = "aur"
        return p

    def _status(self, name, status, progress=-1):
        p = self.packages.get(name) or self._pkg(name)
        if p and (p["status"] != status or p["progress"] != progress):
            p["status"], p["progress"] = status, progress
            self.changed = True

    def _match_file(self, fname):
        """Map a download file name like 'vlc-3.0.21-1-x86_64' to a package name."""
        for name in self.order:
            p = self.packages[name]
            if p["version"] and fname.startswith(f"{name}-{p['version']}"):
                return name
        base = fname
        for _ in range(3):
            base = base.rsplit("-", 1)[0]
            if base in self.packages:
                return base
        name, _v = (
            split_pkg(fname.rsplit("-", 1)[0]) if fname.count("-") >= 3 else (fname, "")
        )
        return name

    def packages_list(self):
        return [dict(self.packages[n]) for n in self.order]

    # ---------------------------------------------------------------- input
    def feed(self, raw):
        """Consume raw output. Returns clean log text to append (may be '')."""
        raw = self.raw_tail + raw
        cut = PARTIAL_ESC_RE.search(raw)  # escape sequence split across chunks
        if cut:
            self.raw_tail, raw = raw[cut.start() :], raw[: cut.start()]
        else:
            self.raw_tail = ""
        text = ANSI_RE.sub("", raw).replace("\x1b", "")
        self.buf += text
        parts = re.split(r"\r\n|\n|\r", self.buf)
        self.buf = parts[-1]
        out = []
        for seg in parts[:-1]:
            line = self._line(seg)
            if line is not None:
                out.append(line)
        if self.buf.strip():
            if DL_RE.match(self.buf) or STEP_RE.match(self.buf):
                self._line(self.buf, partial=True)
            self._check_prompt(self.buf)
        return "".join(line + "\n" for line in out)

    def _remember(self, line):
        self.log.append(line)
        if len(self.log) > 4000:
            del self.log[:1000]
        if line.strip():
            self.recent.append(line)
            self.recent = self.recent[-12:]

    def _line(self, seg, partial=False):
        """Handle one line. Returns the line for the log, or None for progress noise."""
        line = seg.rstrip()
        stripped = line.strip()

        # wrapped "Packages (N) a-1 b-2" list
        if self.collecting == "packages" and not partial:
            if stripped and line.startswith(" "):
                for tok in stripped.split():
                    self._pkg(*split_pkg(tok))
                self._remember(line)
                return line
            self.collecting = None

        m = DL_RE.match(line)
        if m:
            name, pct = m.group("name").strip(), int(m.group("pct"))
            if name.startswith("Total"):
                tm = re.match(r"Total\s*\(\s*(\d+)/\s*(\d+)\)", name)
                self._set(
                    speed=_ws(m.group("rate")),
                    downloaded=_ws(m.group("size")),
                    eta=m.group("eta"),
                )
                if tm:
                    self._set(step=f"{tm.group(1)}/{tm.group(2)}")
                if self.st["phase"] == "download":
                    self._overall(0.05 + 0.55 * pct / 100)
            elif self.st["phase"] == "sync":
                self._set(
                    current=name,
                    currentPct=pct,
                    currentDetail=_ws(m.group("size")),
                    speed=_ws(m.group("rate")),
                )
            else:
                if self.st["phase"] not in ("download",):
                    self._phase("download", indeterminate=False)
                pkg = self._match_file(name)
                self._status(pkg, "downloaded" if pct >= 100 else "downloading", pct)
                self._set(
                    current=pkg, currentPct=pct, currentDetail=_ws(m.group("size"))
                )
                if not self.st["step"]:  # single download: no Total line
                    self._set(
                        speed=_ws(m.group("rate")),
                        downloaded=_ws(m.group("size")),
                        eta=m.group("eta"),
                    )
                    self._overall(0.05 + 0.55 * pct / 100)
            return None if pct < 100 or partial else line

        m = STEP_RE.match(line)
        if m:
            i, n, what, pct = (
                int(m.group("i")),
                int(m.group("n")),
                m.group("what"),
                int(m.group("pct")),
            )
            verb = what.split()[0]
            if verb in INSTALL_VERBS and len(what.split()) > 1:
                name = what.split()[1]
                phase = "remove" if verb == "removing" else "install"
                frac = ((i - 1) + pct / 100) / max(n, 1)
                self._phase(
                    phase,
                    f"{verb.capitalize()} {i} of {n}: {name}",
                    indeterminate=False,
                )
                self._status(
                    name,
                    ("removed" if verb == "removing" else "installed")
                    if pct >= 100
                    else ("removing" if verb == "removing" else "installing"),
                    pct,
                )
                self._set(
                    current=name, currentPct=pct, currentDetail="", step=f"{i}/{n}"
                )
                self._overall(0.65 + 0.30 * frac)
            else:
                self._phase(
                    "verify", what[:1].upper() + what[1:] + "…", indeterminate=False
                )
                self._set(current="", currentPct=-1, step="")
                self._overall(0.60 + 0.05 * pct / 100)
            return None if pct < 100 or partial else line
        if partial:
            return None

        self._remember(line)

        if stripped.startswith(":: Synchronizing package databases"):
            self._phase("sync", indeterminate=True)
        elif stripped.startswith(":: Retrieving packages"):
            self._phase("download", indeterminate=False)
            self._set(step="")
            self._overall(0.05)
        elif stripped.startswith(":: Processing package changes"):
            self._phase("install", indeterminate=False)
            self._overall(0.65)
        elif stripped.startswith(":: Running post-transaction hooks"):
            self._phase("hooks", indeterminate=False)
            self._set(current="", currentPct=-1, step="")
            self._overall(0.95)
        elif stripped.startswith(":: Running pre-transaction hooks"):
            self._phase("hooks", "Preparing changes…", indeterminate=True)
        elif stripped.startswith("resolving dependencies") or stripped.startswith(
            "looking for conflicting"
        ):
            self._phase("preparing", "Resolving dependencies…", indeterminate=True)
        elif PKGLIST_RE.match(stripped):
            m = PKGLIST_RE.match(stripped)
            for tok in m.group(2).split():
                self._pkg(*split_pkg(tok))
            self.collecting = "packages"
        elif YAY_LIST_RE.match(stripped):
            m = YAY_LIST_RE.match(stripped)
            kind = "aur" if m.group(1) == "AUR" else "repo"
            for tok in re.split(r",\s*|\s{2,}", m.group(3)):
                if tok.strip():
                    name, ver = split_pkg(tok)
                    self._pkg(name, ver, kind)
        elif stripped.startswith("Total Download Size:"):
            self._set(totalDownload=stripped.split(":", 1)[1].strip())
        elif stripped.startswith("Total Installed Size:"):
            self._set(installSize=stripped.split(":", 1)[1].strip())
        elif stripped.startswith("Total Removed Size:"):
            self._set(removeSize=stripped.split(":", 1)[1].strip())
        elif stripped.startswith("==> Making package:"):
            name = stripped.split(":", 1)[1].split()[0]
            self._pkg(name, kind="aur")
            self._status(name, "building")
            self._phase("build", f"Building {name} from source…", indeterminate=True)
            self._set(current=name, currentPct=-1, currentDetail="")
            self._overall(0.15)
        elif stripped.startswith("==> Retrieving sources"):
            self._set(currentDetail="Downloading sources")
        elif stripped.startswith("==> Starting build()") or stripped.startswith(
            "==> Starting package()"
        ):
            self._set(
                currentDetail="Compiling" if "build" in stripped else "Packaging",
                currentPct=-1,
                speed="",
            )
            self._overall(0.30 if "build" in stripped else 0.50)
        elif stripped.startswith("==> Finished making:"):
            name = stripped.split(":", 1)[1].split()[0]
            self._status(name, "built")
            self._set(currentDetail="Built")
            self._overall(0.60)
        elif re.match(
            r"^:: \(\d+/\d+\) Downloaded PKGBUILD", stripped
        ) or stripped.startswith(":: PKGBUILD up to date"):
            self._phase("aur", indeterminate=True)
            self._overall(0.08)
        elif DL_START_RE.match(line) and self.st["phase"] in (
            "download",
            "preparing",
            "confirm",
        ):
            name = self._match_file(DL_START_RE.match(line).group("name"))
            self._status(name, "downloading", 0)
            return None
        elif HOOK_RE.match(stripped) and self.st["phase"] == "hooks":
            m = HOOK_RE.match(stripped)
            i, n = int(m.group("i")), int(m.group("n"))
            self._set(phaseText=f"Finishing up: {m.group('what')}", step=f"{i}/{n}")
            self._overall(0.95 + 0.05 * i / max(n, 1))
        else:
            cm = CURL_RE.match(line)
            if cm:  # makepkg source download (curl)
                self._set(
                    currentPct=int(cm.group("pct")),
                    speed=cm.group("speed") + "B/s",
                    currentDetail=f"Downloading sources · {cm.group('recv')}B of {cm.group('total')}B",
                )
                return None
            gm = GIT_RE.search(line)
            if gm:
                self._set(currentPct=int(gm.group(2)), currentDetail=gm.group(1))
                return None
        return line

    def _check_prompt(self, tail):
        key = (tail, len(self.log))
        if key == self._prompt_key:
            return
        prompt = None
        m = YESNO_RE.search(tail)
        if m:
            q = tail[: m.start()].strip().lstrip(":").strip()
            prompt = {
                "kind": "yesno",
                "question": q or "Continue?",
                "default": "y" if m.group(1) == "Y" else "n",
                "options": [
                    {"label": "Yes", "value": "y"},
                    {"label": "No", "value": "n"},
                ],
            }
        m = m or None
        if prompt is None:
            m = NUMBER_RE.search(tail)
            if m:
                opts, title = [], "Choose an option"
                for line in self.recent[-8:]:
                    for om in OPTION_RE.finditer(line):
                        opts.append({"label": om.group(2), "value": om.group(1)})
                    if "providers available" in line or "provider" in line:
                        title = line.strip().lstrip(":").strip()
                prompt = {
                    "kind": "choice",
                    "question": title,
                    "default": m.group(1),
                    "options": opts
                    or [{"label": "Default (" + m.group(1) + ")", "value": ""}],
                }
        if (
            prompt is None
            and tail.strip() == "==>"
            and self.recent
            and "[" in self.recent[-1]
        ):
            opts = [
                {"label": (a + b), "value": a}
                for a, b in MENU_RE.findall(self.recent[-1])
            ]
            q = (
                self.recent[-2].strip().lstrip("=>").strip()
                if len(self.recent) > 1
                else "Choose"
            )
            prompt = {
                "kind": "menu",
                "question": q,
                "default": opts[0]["value"] if opts else "",
                "options": opts,
            }
        if prompt:
            self._prompt_key = key
            prompt["context"] = [
                line
                for line in self.recent[-6:]
                if not line.strip().startswith("::")
                or "conflict" in line
                or "provider" in line
            ]
            self.prompt = prompt
            self._phase("confirm", indeterminate=False)
            self.changed = True

    def answered(self, value):
        if (
            self.prompt
            and self.prompt["kind"] == "yesno"
            and value.lower().startswith("n")
        ):
            if re.search(
                r"proceed|continue|remove these", self.prompt["question"], re.I
            ):
                self.declined = True
        self.prompt = None
        self._phase("preparing", "Continuing…", indeterminate=True)
        self.changed = True


def display_name(p):
    c = p.get("comp")
    return c["name"] if c else p["name"]


def summary_of(p):
    c = p.get("comp")
    if c and not p.get("fuzzy") and c["summary"]:
        return c["summary"]
    return p.get("desc") or (c["summary"] if c else "") or ""
