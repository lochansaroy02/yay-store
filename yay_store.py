#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 lochansaroy
"""Yay Store - a KDE (Qt/Kirigami) app store for Arch Linux, powered by yay."""

import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from PySide6.QtCore import Property, QFileSystemWatcher, QObject, QUrl, Signal, Slot  # noqa: E402
from PySide6.QtGui import QColor, QIcon  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import backend as be  # noqa: E402
import m3color  # noqa: E402

CATEGORIES = [
    (
        "Internet",
        "applications-internet",
        ("Network", "WebBrowser", "Email", "Chat", "InstantMessaging"),
    ),
    ("Productivity", "applications-office", ("Office",)),
    ("Graphics", "applications-graphics", ("Graphics",)),
    ("Music & Video", "applications-multimedia", ("AudioVideo", "Audio", "Video")),
    ("Developer Tools", "applications-development", ("Development",)),
    ("Games", "applications-games", ("Game",)),
    ("Education & Science", "applications-education", ("Education", "Science")),
    ("Utilities", "applications-utilities", ("Utility",)),
    ("System", "applications-system", ("System", "Settings")),
]

# Popular terminal (TUI) programs: (package, short description). Only those in
# the configured repositories are shown. AppStream rarely covers these.
TUI_APPS = [
    # System monitors
    ("htop", "Interactive process viewer"),
    ("btop", "Resource monitor with graphs for CPU, memory, disks and network"),
    ("bottom", "Graphical process and system monitor (btm)"),
    ("glances", "All-in-one system monitor"),
    ("nvtop", "GPU process monitor for AMD, Intel and NVIDIA"),
    ("atop", "Advanced system and process monitor with history"),
    ("zenith", "System monitor with zoomable charts"),
    ("s-tui", "CPU stress test and temperature monitor"),
    ("powertop", "Find what is draining your battery"),
    ("iotop-c", "Show which processes use the disk"),
    ("nmon", "Performance monitor for CPU, memory, disks and network"),
    # Files and disks
    ("yazi", "Fast file manager with image previews"),
    ("ranger", "File manager with Vim-style keys and previews"),
    ("nnn", "Tiny, very fast file manager"),
    ("lf", "Lightweight file manager inspired by ranger"),
    ("mc", "Midnight Commander, a classic two-panel file manager"),
    ("vifm", "File manager with Vim keys"),
    ("broot", "Explore and navigate directory trees"),
    ("ncdu", "See what is using your disk space"),
    ("gdu", "Fast disk usage analyser"),
    ("dua-cli", "Disk usage analyser with interactive cleanup"),
    # Editors
    ("neovim", "Modern, extensible Vim-based text editor"),
    ("vim", "The classic modal text editor"),
    ("helix", "Modal editor with built-in language support"),
    ("micro", "Easy editor with familiar shortcuts and mouse support"),
    ("nano", "Simple, beginner-friendly text editor"),
    ("kakoune", "Modal editor focused on selections"),
    ("emacs-nox", "GNU Emacs for the terminal"),
    # Development
    ("lazygit", "Simple terminal interface for Git"),
    ("gitui", "Fast Git interface"),
    ("tig", "Text-mode browser for Git history"),
    ("lazydocker", "Manage Docker containers and images"),
    ("ctop", "Top-like monitor for containers"),
    ("dive", "Explore the layers of a Docker image"),
    ("k9s", "Manage Kubernetes clusters"),
    ("visidata", "Explore and edit tables, CSV and spreadsheets"),
    # Terminal workspaces
    ("tmux", "Split one terminal into panes, windows and sessions"),
    ("zellij", "Terminal workspace with friendly layouts"),
    ("screen", "Keep terminal sessions running after you disconnect"),
    # Music and audio
    ("cmus", "Small, fast music player"),
    ("ncmpcpp", "Music player client for MPD"),
    ("termusic", "Music player with album art"),
    ("cava", "Audio visualiser"),
    ("pulsemixer", "Volume mixer for PulseAudio and PipeWire"),
    # Internet, mail and chat
    ("newsboat", "RSS and Atom feed reader"),
    ("neomutt", "Powerful email client"),
    ("aerc", "Modern email client"),
    ("weechat", "Extensible chat client for IRC and more"),
    ("irssi", "Classic IRC client"),
    ("profanity", "XMPP chat client"),
    ("w3m", "Text web browser that can show images"),
    ("lynx", "Classic text web browser"),
    ("elinks", "Text web browser with tabs"),
    ("amfora", "Browser for the Gemini protocol"),
    # Network
    ("bandwhich", "See which programs use your network"),
    ("nethogs", "Network usage per process"),
    ("iftop", "Network usage per connection"),
    ("bmon", "Bandwidth monitor"),
    ("trippy", "Network diagnostics combining traceroute and ping"),
    ("gping", "Ping with a live graph"),
    ("wavemon", "Wi-Fi signal monitor"),
    ("impala", "Wi-Fi manager for iwd"),
    # Productivity
    ("calcurse", "Calendar and to-do list"),
    ("taskwarrior-tui", "Interface for the Taskwarrior to-do manager"),
    ("khal", "Calendar that syncs with CalDAV"),
    # Fun
    ("cmatrix", "The falling characters from The Matrix"),
    ("asciiquarium", "An aquarium in your terminal"),
    ("sl", "A steam locomotive for when you mistype ls"),
]

APP_DIRS = [
    os.path.join(d, "applications")
    for d in [os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")]
    + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
]


KDEGLOBALS = os.path.expanduser("~/.config/kdeglobals")


def read_kde_accent():
    """KDE's accent colour (System Settings > Colours & Themes > Accent colour).

    Uses [General] AccentColor; falls back to the colour scheme's selection
    colour, then to an invalid QColor (QML then uses Kirigami's highlight)."""
    import configparser
    cfg = configparser.RawConfigParser(strict=False, delimiters=("=",))
    cfg.optionxform = str
    try:
        cfg.read(KDEGLOBALS, encoding="utf-8")
    except (configparser.Error, OSError):
        return QColor()
    for sec, key in (("General", "AccentColor"), ("Colors:Selection", "BackgroundNormal")):
        if cfg.has_option(sec, key):
            parts = [x.strip() for x in cfg.get(sec, key).split(",")]
            try:
                if len(parts) >= 3:
                    return QColor(*[int(x) for x in parts[:3]])
                c = QColor(parts[0])
                if c.isValid():
                    return c
            except ValueError:
                pass
    return QColor()


def scan_icon_names(theme, search_paths):
    """Collect every icon name in `theme`, its parents, hicolor and pixmaps.

    QIcon.hasThemeIcon() costs ~8 ms per call; a set lookup is instant.
    """
    names, seen, queue = set(), set(), [theme, "breeze", "hicolor"]
    paths = list(dict.fromkeys(search_paths + [os.path.expanduser("~/.local/share/icons"),
                                               os.path.expanduser("~/.icons"), "/usr/share/icons"]))
    while queue:
        t = queue.pop(0)
        if not t or t in seen:
            continue
        seen.add(t)
        for base in paths:
            d = os.path.join(base, t)
            if not os.path.isdir(d):
                continue
            try:
                with open(os.path.join(d, "index.theme"), errors="replace") as fh:
                    for line in fh:
                        if line.startswith("Inherits="):
                            queue.extend(x.strip() for x in line[9:].split(","))
                            break
            except OSError:
                pass
            for _root, _dirs, files in os.walk(d):
                for f in files:
                    names.add(f.rsplit(".", 1)[0])
    if os.path.isdir("/usr/share/pixmaps"):
        for f in os.listdir("/usr/share/pixmaps"):
            names.add(f.rsplit(".", 1)[0])
    return names


# Type icons for packages without their own icon: (name pattern, icon
# candidates in order of preference; the first one the icon theme has wins).
TYPE_ICON_RULES = [
    (r"^(ttf|otf|woff2?)-|-fonts?$|-fonts-|^noto-|^adobe-source-|^cantarell|-font$",
     ["font-x-generic", "preferences-desktop-font", "application-x-font-ttf"]),
    (r"firmware|-ucode$|^cpupower$|^thermald$|^b43-fwcutter$", ["cpu", "preferences-devices-cpu", "hwinfo"]),
    (r"^linux(\d+|-lts|-zen|-hardened|-rt)?(-headers)?$|^linux\d|-modules$|^dkms$|-dkms$|^memtest", ["computer", "hwinfo"]),
    (r"^(lib32-)?(nvidia|mesa|vulkan|amdvlk|intel-media|libva)|^xf86-video|^mhwd|^xorg-server",
     ["video-display", "preferences-desktop-display"]),
    (r"^python\d?(-|$)|^pyside|^miniconda|^anaconda", ["text-x-python", "text-x-script"]),
    (r"^(perl|ruby|lua\d*|php|tcl)(-|$)", ["text-x-script", "application-x-executable-script"]),
    (r"^(nodejs|npm|yarn|pnpm|deno|bun|electron)(\d*)(-|$)", ["text-x-javascript", "text-x-script"]),
    (r"^(rust|cargo)(-|$)", ["text-x-rust", "applications-development"]),
    (r"^go(-|$)", ["text-x-go", "applications-development"]),
    (r"^(qemu|libvirt|virt-|virtualbox|vmware|vagrant)|virtualbox-host", ["qemu", "virtualbox", "computer"]),
    (r"^(gcc|clang|llvm|cmake|make|meson|ninja|base-devel|git|github-cli|gdb|bazel|bazelisk|autoconf|automake|"
     r"pkgconf|binutils|jdk|java|jre|maven|gradle|android-tools|docker|podman|containerd|kubectl|debtap|"
     r"fakeroot|diffutils|yay|paru|pamac|ollama)", ["applications-development"]),
    (r"^(alsa|pipewire|pulseaudio|wireplumber|jack|sof-|sound-theme|libcanberra|lib32-libcanberra|"
     r"manjaro-alsa|manjaro-pipewire|gst-|manjaro-gstreamer|ffmpeg|phonon)", ["audio-card", "preferences-desktop-sound"]),
    (r"blue(z|tooth|devil|man)", ["preferences-system-bluetooth", "bluetooth"]),
    (r"^(cups|hplip|gutenprint|sane|system-config-printer|print-manager|manjaro-printer)", ["printer"]),
    (r"^(networkmanager|network|dnsmasq|openssh|openvpn|wireguard|iw|iwd|wpa_supplicant|dhc|curl|wget|"
     r"nss-mdns|avahi|samba|nfs|ufw|firewalld|iptables|nftables|ettercap|nmap|wireshark|modemmanager|"
     r"inetutils|bind|whois|traceroute|ethtool|manjaro-modem|wireless-regdb|usb_modeswitch|ntp|rclone|"
     r"rsync|sshfs|s-nail|kio-extras)", ["network-workgroup", "network-wired", "preferences-system-network"]),
    (r"progs$|tools$|^ntfs|^dosfstools|^exfat|^mtools|^cryptsetup|^lvm2|^mdadm|^device-mapper|^dmraid|"
     r"^parted|^gparted|^smartmontools|^udisks|^udiskie|^ecryptfs|^efibootmgr|^grub|^install-grub|"
     r"^update-grub|^os-prober|^mkinitcpio|^dracut|^jfsutils|^mtpfs|^timeshift", ["drive-harddisk-system", "drive-harddisk"]),
    (r"^(gnupg|pass|keepass|sudo|polkit|apparmor|firejail|clamav|veracrypt|ksshaskpass|pinentry|"
     r"gnome-keyring|kwallet|sbctl)", ["security-high", "dialog-password"]),
    (r"^(7zip|p7zip|zip|unzip|unrar|tar|xz|zstd|gzip|bzip2|lz4|lzip|cpio|unarchiver)$", ["application-x-archive", "ark"]),
    (r"^(steam|wine|lutris|proton|gamemode|mangohud|gamescope)", ["applications-games", "input-gaming"]),
    (r"^(evtest|libinput|xf86-input|solaar|piper|ibus|fcitx|numlockx|qt6-virtualkeyboard)",
     ["input-keyboard", "preferences-desktop-keyboard"]),
    (r"theme|-icons?$|icon-theme|cursor|-gtk\d?$|^breeze|^kvantum|^darkly|wallpapers|^plymouth|^sddm|"
     r"^kde-gtk|appmenu", ["preferences-desktop-theme", "preferences-desktop-icons"]),
    (r"-docs?$|^man-|-man$|^texinfo|^poppler-data", ["help-contents", "documentation"]),
    (r"^(cronie|acpid|acpi|systemd|tlp|power-profiles|powertop|earlyoom|irqbalance|haveged|rng-tools|"
     r"logrotate|fwupd|manjaro-system|manjaro-release|udev|xdg-|sysfsutils|usbutils|dmidecode|inxi|"
     r"fastfetch|hyfetch|neofetch)", ["preferences-system-services", "system-run"]),
    (r"^lib|-libs?$|imageformats$|^kimageformats", ["application-x-sharedlib", "application-x-object"]),
]
TYPE_ICON_RULES = [(re.compile(rx), cands) for rx, cands in TYPE_ICON_RULES]

# What kind of files a package installs -> icon candidates (installed packages).
FILE_KIND_ICONS = [
    ("font", ["font-x-generic", "preferences-desktop-font"]),
    ("firmware", ["cpu", "hwinfo"]),
    ("kernel", ["computer", "hwinfo"]),
    ("python", ["text-x-python", "text-x-script"]),
    ("theme", ["preferences-desktop-theme"]),
    ("theme-icons", ["preferences-desktop-icons", "preferences-desktop-theme"]),
    ("cli", ["utilities-terminal", "terminal"]),
    ("service", ["preferences-system-services", "system-run"]),
    ("lib", ["application-x-sharedlib", "application-x-object"]),
    ("docs", ["help-contents", "documentation"]),
]


def find_desktop_file(desktop_id):
    for d in APP_DIRS:
        path = os.path.join(d, desktop_id)
        if os.path.isfile(path):
            return path
    return ""


def kde_is_dark(app):
    """Dark/light from the KDE colour scheme's window background."""
    import configparser
    cfg = configparser.RawConfigParser(strict=False, delimiters=("=",))
    cfg.optionxform = str
    try:
        cfg.read(KDEGLOBALS, encoding="utf-8")
        parts = [int(x) for x in cfg.get("Colors:Window", "BackgroundNormal").split(",")[:3]]
        return QColor(*parts).lightnessF() < 0.5
    except Exception:  # noqa: BLE001
        return app.palette().window().color().lightnessF() < 0.5


M3_ROLES = list(m3color.scheme((103, 80, 164), True).keys())


def _make_m3_theme_class():
    """Material 3 colour roles generated from the KDE accent colour (seed).

    Each role is a QML property (m3.primary, m3.surfaceContainerHigh, ...),
    regenerated live when the accent or the light/dark scheme changes."""
    changed = Signal()

    def __init__(self, app, seed):
        QObject.__init__(self)
        self._app = app
        self._roles = {}
        self._dark = True
        self._seed = QColor()
        self.regenerate(seed)

    def regenerate(self, seed):
        if not seed.isValid():
            seed = QColor(103, 80, 164)   # Material baseline purple
        self._seed = QColor(seed)
        self._dark = kde_is_dark(self._app)
        roles = m3color.scheme((seed.red(), seed.green(), seed.blue()), self._dark)
        self._roles = {k: QColor(v) for k, v in roles.items()}
        self.changed.emit()

    attrs = {
        "changed": changed, "__init__": __init__, "regenerate": regenerate,
        "dark": Property(bool, lambda self: self._dark, notify=changed),
        "seed": Property(QColor, lambda self: self._seed, notify=changed),
    }
    for name in M3_ROLES:
        attrs[name] = Property(QColor, (lambda n: lambda self: self._roles[n])(name), notify=changed)
    return type("M3Theme", (QObject,), attrs)


M3Theme = _make_m3_theme_class()


class Backend(QObject):
    accentChanged = Signal()
    readyChanged = Signal()
    busyChanged = Signal()
    dataChanged = Signal()
    searchFinished = Signal(str, "QVariantList")
    updatesLoaded = Signal("QVariantList")
    infoLoaded = Signal(str, "QVariantList")
    opOutput = Signal(str)
    opState = Signal("QVariantMap")
    opPrompt = Signal("QVariantMap")
    opFinished = Signal(int, bool)

    def __init__(self):
        super().__init__()
        self.catalog = be.Catalog()
        self._ready = False
        self._busy = False
        self._search_gen = 0
        self._runner = None
        self._parser = None
        self._last_emit = 0.0
        self._icon_cache = {}
        self._accent = read_kde_accent()
        self.m3 = None
        # KDE rewrites kdeglobals atomically, so watch the folder as well.
        self._watcher = QFileSystemWatcher([os.path.dirname(KDEGLOBALS)] +
                                           ([KDEGLOBALS] if os.path.exists(KDEGLOBALS) else []))
        self._watcher.directoryChanged.connect(self._refresh_accent)
        self._watcher.fileChanged.connect(self._refresh_accent)
        self._icon_names = set()
        self._icon_theme = QIcon.themeName()
        self._icon_paths = list(QIcon.themeSearchPaths())

    # ------------------------------------------------------------ properties
    def _get_ready(self):
        return self._ready

    def _get_busy(self):
        return self._busy

    def _get_accent(self):
        return self._accent

    def _refresh_accent(self, *_):
        if os.path.exists(KDEGLOBALS) and KDEGLOBALS not in self._watcher.files():
            self._watcher.addPath(KDEGLOBALS)
        c = read_kde_accent()
        if c != self._accent:
            self._accent = c
            self.accentChanged.emit()
        if self.m3 is not None:
            self.m3.regenerate(self._accent)

    ready = Property(bool, _get_ready, notify=readyChanged)
    accentColor = Property(QColor, _get_accent, notify=accentChanged)
    busy = Property(bool, _get_busy, notify=busyChanged)

    # ------------------------------------------------------------ conversion
    def _icon_for(self, p):
        comp = p.get("comp")
        key = (comp["id"] if comp else "", p["name"])
        if key in self._icon_cache:
            return self._icon_cache[key]
        icon = ""
        if comp:
            for w in sorted(comp["icons"], key=lambda w: -int(w)):  # largest first
                if os.path.exists(comp["icons"][w]):
                    icon = "file://" + comp["icons"][w]
                    break
            if not icon and comp["stock"] and comp["stock"] in self._icon_names:
                icon = comp["stock"]
        if not icon:
            for name in (p["name"], be.strip_variant(p["name"])):
                if name in self._icon_names:
                    icon = name
                    break
        files = self.catalog.files.get(p["name"])
        if not icon and files and files["desktop"]:   # the app's own launcher icon
            icon = self._resolve_icon(be.desktop_icon(files["desktop"], p["name"]))
        if not icon:
            icon = self._type_icon(p, files)
        self._icon_cache[key] = icon
        return icon

    def _tui_icon(self, p):
        """Real app icons only (AppStream, pixmaps, the installed launcher's);
        otherwise a terminal, since names like "bottom" match unrelated theme icons."""
        icon = self._icon_for(p)
        if icon.startswith("file://"):
            return icon
        files = self.catalog.files.get(p["name"])
        if files and files["desktop"]:
            if icon == self._resolve_icon(be.desktop_icon(files["desktop"], p["name"])):
                return icon
        return "utilities-terminal"

    def _resolve_icon(self, value):
        """Turn a launcher's Icon= value into a theme icon name or a file URL."""
        if not value:
            return ""
        if value.startswith("/"):
            return "file://" + value if os.path.isfile(value) else ""
        base = value.rsplit(".", 1)[0] if value.endswith((".png", ".svg", ".xpm")) else value
        if base in self._icon_names:
            return base
        for ext in (".png", ".svg", ".xpm"):
            path = os.path.join("/usr/share/pixmaps", base + ext)
            if os.path.isfile(path):
                return "file://" + path
        return ""

    def _first_icon(self, candidates):
        return next((c for c in candidates if c in self._icon_names), "")

    def _type_icon(self, p, files):
        """An icon specific to the kind of package: font, firmware, CLI tool, library..."""
        for rx, cands in TYPE_ICON_RULES:
            if rx.search(p["name"]):
                icon = self._first_icon(cands)
                if icon:
                    return icon
        kinds = files["kinds"] if files else set()
        if {"lib", "headers"} <= kinds:   # ships shared libraries + C headers: a library
            icon = self._first_icon(["application-x-sharedlib", "application-x-object"])
            if icon:
                return icon
        for kind, cands in FILE_KIND_ICONS:
            if kind in kinds:
                icon = self._first_icon(cands)
                if icon:
                    return icon
        return self._first_icon(["application-x-executable", "applications-other"] if be.is_app(p)
                                else ["package-x-generic", "application-x-archive"])

    def _launchable(self, p):
        if not p.get("installed"):
            return ""
        comp = p.get("comp")
        ids = []
        if comp and comp.get("launch") and not p.get("fuzzy"):
            ids.append(comp["launch"])
        ids.append(p["name"] + ".desktop")
        for i in ids:
            path = find_desktop_file(i)
            if path:
                return path
        return ""

    def _to_qml(self, p, **extra):
        c = p.get("comp")
        real = c if c and not p.get("fuzzy") else None
        r = p.get("rating")
        d = {
            "name": p["name"],
            "displayName": be.display_name(p),
            "summary": be.summary_of(p),
            "repo": p["repo"],
            "version": p.get("version") or "",
            "installed": bool(p.get("installed")),
            "rating": float(r[0]) if r else 0.0,
            "ratingCount": int(r[1]) if r else 0,
            "votes": int(p["votes"]) if p.get("votes") is not None else -1,
            "outOfDate": bool(p.get("out_of_date")),
            "icon": self._icon_for(p),
            "isApp": be.is_app(p),
            "developer": real["dev"] if real else "",
            "homepage": real["homepage"] if real else "",
            "license": real["license"] if real else "",
            "description": "\n\n".join(real["desc"])
            if real and real["desc"]
            else be.summary_of(p),
            "screenshots": list(real["shots"]) if real else [],
            "launchable": self._launchable(p),
        }
        d.update(extra)
        return d

    # ------------------------------------------------------------ loading
    @Slot(bool)
    def reload(self, full=False):
        def work():
            self.catalog.load_pacman()
            self._icon_cache.clear()
            self.dataChanged.emit()
            self.catalog.load_files()   # launcher + type icons for packages without AppStream icons
            self._icon_cache.clear()
            self.dataChanged.emit()
            if full or not self._ready:
                self._icon_names = scan_icon_names(self._icon_theme, self._icon_paths)
                self.catalog.load_appstream()
                self._icon_cache.clear()
                self._ready = True
                self.readyChanged.emit()
                self.dataChanged.emit()
                self.catalog.load_ratings()
                self.dataChanged.emit()

        threading.Thread(target=work, daemon=True).start()
        self.loadUpdates()

    @Slot(result="QVariantMap")
    def homeData(self):
        if not self._ready:
            return {"popular": [], "topRated": []}
        apps = self.catalog.apps()
        popular = [p for p in apps if p["rating"]][:12] or apps[:12]
        names = {p["name"] for p in popular}
        top = [
            p
            for p in apps
            if p["rating"]
            and p["rating"][1] >= 15
            and p["rating"][0] >= 4.0
            and p["name"] not in names
        ]
        top.sort(key=lambda p: -p["rating"][0])
        return {
            "popular": [self._to_qml(p) for p in popular],
            "topRated": [self._to_qml(p) for p in top[:12]],
        }

    @Slot(result="QVariantList")
    def categories(self):
        return [
            {"index": i, "name": n, "icon": ic}
            for i, (n, ic, _c) in enumerate(CATEGORIES)
        ]

    @Slot(int, result="QVariantList")
    def categoryApps(self, index):
        if not 0 <= index < len(CATEGORIES):
            return []
        return [self._to_qml(p) for p in self.catalog.apps(CATEGORIES[index][2])[:200]]

    @Slot(result="QVariantList")
    def tuiApps(self):
        out = []
        for name, desc in TUI_APPS:
            if name not in self.catalog.sync:
                continue
            p = self.catalog.pkg_from_sync(name)
            if p.get("fuzzy"):  # a guessed AppStream match: keep our own text
                p["comp"] = None
            p["desc"] = desc
            out.append(self._to_qml(p, isApp=True, icon=self._tui_icon(p)))
        return out

    @Slot(result="QVariantList")
    def installedApps(self):
        out = []
        for name in self.catalog.explicit:
            p = self.catalog.pkg_from_sync(name)
            p["version"] = self.catalog.installed.get(name, p["version"])
            out.append(p)
        out.sort(key=lambda p: be.display_name(p).lower())
        return [self._to_qml(p) for p in out]

    @Slot(str, result=bool)
    def isInstalled(self, name):
        return name in self.catalog.installed

    @Slot(str, result=str)
    def launchableFor(self, name):
        return self._launchable(self.catalog.pkg_from_sync(name))

    @Slot(str)
    def search(self, term):
        term = term.strip()
        self._search_gen += 1
        gen = self._search_gen
        if len(term) < 2:
            return

        def work():
            terms = term.split()
            pkgs = be.parse_search(
                be.run_capture(["yay", "-Ss", "--color", "never", *terms])
            )
            if gen != self._search_gen:
                return
            seen = {p["name"] for p in pkgs}
            for p in pkgs:
                self.catalog.enrich(p)
            for name in self.catalog.search(terms):
                if name not in seen:
                    pkgs.append(self.catalog.pkg_from_sync(name))
            t = term.lower()

            def score(p):
                c = p.get("comp")
                dn = (c["name"] if c else p["name"]).lower()
                exact = p["name"] == t or dn == t
                prefix = p["name"].startswith(t) or dn.startswith(t)
                return (
                    not exact,
                    not prefix,
                    not (c and c["type"] in be.APP_TYPES),
                    -(p["rating"][1] if p["rating"] else 0),
                    p["repo"] == "aur",
                    -(p.get("votes") or 0),
                    p["name"],
                )

            pkgs.sort(key=score)
            result = [self._to_qml(p) for p in pkgs[:300]]
            if gen == self._search_gen:
                self.searchFinished.emit(term, result)

        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def loadUpdates(self):
        def work():
            ups = be.list_updates()
            out = []
            for u in ups:
                p = self.catalog.pkg_from_sync(u["name"])
                out.append(
                    self._to_qml(
                        p,
                        old=u["old"],
                        new=u["new"],
                        fromAur=u["name"] not in self.catalog.sync,
                    )
                )
            self.updatesLoaded.emit(out)

        threading.Thread(target=work, daemon=True).start()

    @Slot(str)
    def loadInfo(self, name):
        def work():
            info = be.package_info(name)
            wanted = [
                "Version",
                "Repository",
                "Licenses",
                "Download Size",
                "Installed Size",
                "Depends On",
                "Optional Deps",
                "Maintainer",
                "Votes",
                "Popularity",
                "Out-of-date",
                "Last Modified",
                "Install Date",
                "URL",
            ]
            rows = [
                {"key": k, "value": info[k]}
                for k in wanted
                if info.get(k) and info[k] != "None"
            ]
            self.infoLoaded.emit(name, rows)

        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------ actions
    @Slot(str, str, str)
    def runOperation(self, kind, name, repo):
        if self._busy:
            return
        if kind == "install":
            target = name if repo in ("aur", "") else f"{repo}/{name}"
            args = ["yay", "-S", "--needed", *be.YAY_COMMON, target]
        elif kind == "remove":
            args = ["yay", "-Rns", *be.YAY_COMMON, name]
        elif kind == "upgrade":
            args = ["yay", "-Syu", *be.YAY_COMMON]
        else:
            return
        self._busy = True
        self.busyChanged.emit()
        self._parser = be.OpParser()
        self._last_emit = 0.0
        self.opOutput.emit("$ " + " ".join(args) + "\n\n")
        self._emit_state(force=True)

        def output(raw):
            parser = self._parser
            log = parser.feed(raw)
            if log:
                self.opOutput.emit(log)
            if parser.prompt is not None and parser.changed:
                self.opPrompt.emit(dict(parser.prompt))
            self._emit_state()

        def done(code):
            parser = self._parser
            parser.feed("\n")
            if code == 0:
                parser._set(overall=1.0, phase="done", phaseText="Finished", indeterminate=False,
                            current="", currentPct=-1)
            self._emit_state(force=True)
            self._busy = False
            self.busyChanged.emit()
            self.opFinished.emit(code, parser.declined)
            self.reload(False)

        self._runner = be.Runner(args, output, done)
        self._runner.start()

    def _emit_state(self, force=False):
        parser = self._parser
        if parser is None or not (parser.changed or force):
            return
        now = time.monotonic()
        if not force and now - self._last_emit < 0.08 and parser.prompt is None:
            return  # throttle UI updates to ~12/s
        self._last_emit = now
        parser.changed = False
        state = dict(parser.st)
        state["packages"] = parser.packages_list()
        self.opState.emit(state)

    @Slot(str)
    def answerPrompt(self, value):
        if self._runner and self._parser:
            self._parser.answered(value)
            self._runner.write(value + "\n")
            self.opPrompt.emit({})
            self._emit_state(force=True)

    @Slot()
    def cancelOperation(self):
        if self._runner:
            self._runner.cancel()

    @Slot(str)
    def launch(self, desktop_path):
        if desktop_path:
            subprocess.Popen(
                ["kioclient", "exec", desktop_path],
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    @Slot(int, result=str)
    def humanCount(self, n):
        return be.human_count(n)


def main():
    if os.geteuid() == 0:
        print(
            "Do not run Yay Store as root; it will ask for your password when needed."
        )
        return 1
    for tool in ("yay", "pkexec"):
        if not shutil.which(tool):
            print(f"Required tool '{tool}' not found in PATH.")
            return 1

    app = QApplication(sys.argv)
    app.setApplicationName("yay-store")
    app.setApplicationDisplayName("Yay Store")
    app.setOrganizationName("yay-store")
    app.setDesktopFileName("yay-store")
    app.setWindowIcon(QIcon.fromTheme("system-software-install"))
    if not os.environ.get("QT_QUICK_CONTROLS_STYLE"):
        QQuickStyle.setStyle("Material")   # Qt's Material 3 control style

    engine = QQmlApplicationEngine()
    bridge = Backend()
    bridge.m3 = M3Theme(app, bridge._accent)
    # Global Material defaults, so Kirigami parts that read Qt's default Material
    # palette (app bar, passive notifications) also use the generated scheme.
    m3 = bridge.m3
    os.environ["QT_QUICK_CONTROLS_MATERIAL_THEME"] = "Dark" if m3.dark else "Light"
    os.environ["QT_QUICK_CONTROLS_MATERIAL_ACCENT"] = m3.primary.name()
    os.environ["QT_QUICK_CONTROLS_MATERIAL_PRIMARY"] = m3.surfaceContainer.name()
    os.environ["QT_QUICK_CONTROLS_MATERIAL_BACKGROUND"] = m3.surface.name()
    os.environ["QT_QUICK_CONTROLS_MATERIAL_FOREGROUND"] = m3.onSurface.name()
    engine.rootContext().setContextProperty("backend", bridge)
    engine.rootContext().setContextProperty("m3", bridge.m3)
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
        return 1
    bridge.reload(True)
    code = app.exec()
    del engine  # tear down QML before the backend object goes away
    return code


if __name__ == "__main__":
    sys.exit(main())
