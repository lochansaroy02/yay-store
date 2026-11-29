# Yay Store

**A friendly app store for Arch Linux.** Search, install, remove and update apps from the official repositories and the AUR, without opening a terminal. Powered by [`yay`](https://github.com/Jguer/yay), with a Material 3 Expressive design that takes its colours from your KDE accent colour.

![Yay Store: Explore page](docs/screenshots/explore.png)

## Install

Open a terminal and paste this:

```sh
curl -fsSL https://raw.githubusercontent.com/lochansaroy02/yay-store/main/install.sh | sh
```

Then open **Yay Store** from your app menu, or run `yay-store`.

The installer:
- checks that it's running on an Arch-based system;
- checks for the [packages it needs](#requirements) and, if any are missing, **asks** before installing them with `sudo pacman`;
- installs Yay Store into your home folder (`~/.local/share/yay-store`) and adds it to your app menu. The app itself never needs root to install.

Prefer to look at the code first? Clone the repository and run the installer yourself:

```sh
git clone https://github.com/lochansaroy02/yay-store.git
cd yay-store
./install.sh
```

| Task | Command |
| --- | --- |
| Update to the latest version | Run the install command again, or `git pull && ./install.sh` |
| Uninstall | `curl -fsSL https://raw.githubusercontent.com/lochansaroy02/yay-store/main/install.sh \| sh -s -- --uninstall` (or `./install.sh --uninstall` from a cloned folder) |
| Show installer help | `./install.sh --help` |

## Features

**Find apps**
- Search the official repositories **and** the AUR in one place. Search understands app names and keywords, so "video editor" finds Kdenlive, Shotcut and Pitivi.
- Browse nine categories, plus *Popular apps* and *Top rated* on the home page.
- A **TUI** section with about 70 popular terminal programs (htop, btop, yazi, Neovim, lazygit, tmux, ncdu, newsboat, …), each with a short description.
- Real app icons, names, descriptions and screenshots from your distribution's app catalogue (AppStream).
- Star ratings from [ODRS](https://odrs.gnome.org), the review service GNOME Software uses. AUR packages show their AUR vote count.
- Every package gets a fitting icon: the app's own icon when it has one, its launcher's icon, or an icon for its kind (font, driver, command-line tool, library, …).
- An **Apps / All** switch hides libraries and plugins, so you only see real apps unless you ask for everything.

**Install, remove and update**
- One-click **Install**, **Remove** and **Open**.
- A progress window instead of a terminal: overall progress, download speed, amount downloaded, elapsed and remaining time, the current download, and every extra package being pulled in, each with its own status.
- yay's and pacman's questions ("Proceed with installation?", which provider to use, conflicts) appear as **buttons**, with the default answer highlighted.
- Your normal system password prompt (polkit) appears whenever administrator rights are needed.
- **Updates** lists pending updates and updates everything with one button (`yay -Syu`).
- **Installed** shows what you installed, with a filter box and *Apps / All / AUR* views.
- A clear warning before installing AUR packages, which are community-made and built on your computer.

**Looks**
- Material 3 Expressive design. The colour scheme is generated from your **KDE accent colour** and follows your light or dark theme.
- Changing the accent colour in System Settings re-colours the app instantly (the top title bar catches up the next time you open the app).
- Expressive touches only where they help: the main Install / Open button, the Apps / All / AUR switch, and a wavy progress bar while work is happening.
- Animations turn off when KDE's animation speed is set to *instant*.

## Screenshots

| | |
| --- | --- |
| ![Search results](docs/screenshots/search.png) **Search** across the repositories and the AUR | ![App page](docs/screenshots/app-page.png) **App page** with screenshots, ratings and details |
| ![Install question](docs/screenshots/install-question.png) **Questions as buttons**, with the package list and download size | ![Install progress](docs/screenshots/install-progress.png) **Live progress**: speed, sizes, time and every package |
| ![Explore in light mode](docs/screenshots/explore-light.png) **Light mode**, coloured from the same accent | ![Explore in dark mode](docs/screenshots/explore.png) **Dark mode** |

## Guide

### Find an app
Type in the **Search apps** box at the top of the sidebar. Results appear as you type. Click any app to open its page with screenshots, description, ratings and package details.

Can't find a library or tool? Search results show **Apps** by default; switch to **All** to include libraries, plugins and command-line tools.

### Install an app
1. Click **Install** (in a list, or the large button on the app's page).
2. The progress window opens. Before anything changes, pacman asks **"Proceed with installation?"** and lists every package that will be installed, with the download size. Click **Yes** to continue or **No** to cancel. Nothing is changed if you say no.
3. Enter your password when the system asks for it.
4. Watch the progress. **Show details** reveals the full yay output if you're curious or something goes wrong.

> **About the AUR:** packages marked **AUR** are made by the community, not by Arch. They are built from source on your computer and aren't reviewed by Arch. Only install AUR packages you trust.

### Remove an app
Click **Remove** next to an installed app (or on its page) and confirm. The app and the dependencies only it needed are removed (`yay -Rns`).

### Update your system
Open **Updates** in the sidebar. The badge shows how many updates are waiting. Click **Update all**. Arch updates everything together, which keeps your system consistent; partial updates aren't supported on Arch.

### Find terminal programs
**TUI** in the sidebar lists well-known programs that run inside a terminal: system monitors, file managers, editors, Git and Docker tools, music players, mail and chat clients, and network tools. Use the filter box to narrow the list. Only programs available in your repositories are shown.

### See what's installed
**Installed** lists the packages you installed yourself. Use **Apps / All / AUR** to switch views and the filter box to find something quickly.

### Change the colours
Yay Store follows **System Settings → Colours & Themes**:
- the **accent colour** sets the whole palette, and changes apply immediately (the top title bar updates the next time you open the app);
- a light or dark **colour scheme** switches the app between light and dark.

## Requirements

- An Arch-based distribution (Arch, Manjaro, EndeavourOS, CachyOS, …).
- [`yay`](https://github.com/Jguer/yay). If you don't have it, the installer shows how to get it.
- These packages, which the installer offers to install for you: `python`, `pyside6`, `kirigami`, `kirigami-addons`, `qqc2-desktop-style`, `kimageformats` (for app icons), `archlinux-appstream-data` (app names, icons and screenshots) and `polkit`.
- A polkit authentication agent, so the password prompt can appear. KDE Plasma, GNOME and most desktops include one.

Yay Store is designed for KDE Plasma (it uses your KDE accent colour and icon theme), but runs on other desktops too.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The `yay-store` command isn't found | `~/.local/bin` isn't in your `PATH`. Use the app menu entry, or add `export PATH="$HOME/.local/bin:$PATH"` to your shell's config file. |
| No password prompt appears and the install fails | Make sure a polkit agent is running (it is on KDE Plasma and GNOME by default). |
| An install or update failed | Click **Show details** in the progress window to see yay's full output. Common causes are a slow mirror, or another package manager running at the same time. |
| Downloads are very slow | That's your pacman mirror. Update your mirror list (on Manjaro: `sudo pacman-mirrors --fasttrack`). |
| Apps have no icons or descriptions | Install `archlinux-appstream-data`, then restart Yay Store. |
| Ratings are missing | Ratings are downloaded once a week. Check your internet connection; the app works without them. |
| Something looks stale | Delete the cache with `rm -rf ~/.cache/yay-store` and restart. |

To see warnings and errors, start the app from a terminal with `yay-store`.

## Privacy

Yay Store doesn't collect anything. It only goes online to:
- download the public ratings list from `odrs.gnome.org` (at most once a week, cached in `~/.cache/yay-store`);
- load screenshots from the app developers' own websites when you open an app's page;
- run `yay` and `pacman`, which contact your configured mirrors and the AUR as usual.

## How it works

Yay Store is a Qt 6 / QML app written in Python (PySide6), using Kirigami and Qt's Material 3 control style.

- **Packages:** it runs `yay` in a pseudo-terminal with `--sudo pkexec`, so administrator steps use your desktop's normal password prompt. yay's PKGBUILD review menus are answered automatically; pacman's own questions are shown to you as buttons.
- **Progress:** pacman's and makepkg's progress output is parsed live into progress, speed, sizes and per-package status.
- **App data:** names, icons, descriptions and screenshots come from AppStream (`/usr/share/swcatalog`); ratings come from ODRS.
- **Colours:** `m3color.py` turns your KDE accent colour into a full Material 3 colour scheme (primary, secondary, tertiary, error, and surface levels) for light or dark mode, with readable contrast on every text/background pair.

| File | Purpose |
| --- | --- |
| `install.sh` | Installer, updater and uninstaller |
| `yay_store.py` | App entry point and the bridge between Python and the QML interface |
| `backend.py` | yay/pacman access, the app catalogue, ratings and progress parsing (no GUI code) |
| `m3color.py` | Material 3 colour scheme generation |
| `qml/` | The interface: `Main.qml`, pages (`HomePage`, `ListPage`, `UpdatesPage`, `AppPage`, `OperationDialog`) and Material 3 components (`M3Button`, `M3ButtonGroup`, `WavyProgress`, …) |
| `yay-store.desktop` | App menu entry |

Don't run Yay Store as root. It asks for your password only when needed.

## License

Yay Store is free software, released under the [GNU General Public License v3.0 or later](LICENSE).
You can use, study, share and change it. If you distribute a modified version, it must stay under the same license.
