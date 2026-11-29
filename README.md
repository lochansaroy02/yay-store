# Yay Store

An app store for Arch Linux, powered by [`yay`](https://github.com/Jguer/yay), with a **Material 3 Expressive** design.
It's built with Qt 6 (the Material style), Kirigami and PySide6.

## Design
- **Colour:** a full Material 3 colour scheme (primary, secondary and tertiary roles, their containers, error, and surface-container levels) is generated from your **KDE accent colour** (`m3color.py`). Tones vary lightness while keeping the accent's hue, and every text/background pair meets at least 4.5:1 contrast.
- **Light and dark:** follows your KDE colour scheme. Changing the accent in System Settings re-themes the app live.
- **Calm by default:** quiet list rows, filled cards only for the home grids, surface-container levels for hierarchy, and no gradients or glass.
- **Expressive moments**, used only where they help:
  - the main **Install / Open** button on an app's page (large, with a shape morph when pressed)
  - the connected **Apps / All / AUR** button group (the selected segment springs to a full pill)
  - the **wavy progress bar** while installing or checking for updates
- **Reduced motion:** springs and the moving wave turn off when KDE's animation speed is set to instant.
- **Components:** `qml/M3*.qml`, `WavyProgress.qml` and `FlatProgress.qml`.

## Features
- **Explore**: a sidebar with search, *Installed*, *Updates* and app categories, plus a home page with *Popular apps* and *Top rated*.
- **App icons, names, descriptions and screenshots** from the distro's AppStream data (`archlinux-appstream-data`).
- **Star ratings** from [ODRS](https://odrs.gnome.org), the ratings service GNOME Software uses. They're cached for a week in `~/.cache/yay-store`. AUR packages show their AUR vote count.
- **Search** across the official repos and the AUR, including app names and keywords. For example, "video editor" finds Kdenlive. An *Apps / All* filter hides libraries.
- **App page**: Install, Remove, Open and Website actions, screenshots, a description and package details. AUR packages show a trust warning.
- **Installed**: your explicitly installed packages, with a filter field and *Apps / All / AUR* views.
- **Updates**: the list of pending updates and an **Update All** button (`yay -Syu`).
- **Live log** for every operation, with a Cancel button.

## Requirements
These are all already present on a typical Plasma install:
`yay`, `pyside6`, `kirigami`, `kirigami-addons`, `qqc2-desktop-style`, `kimageformats` (for JXL icons), and polkit.

## Install / run
```sh
./install.sh   # copies to ~/.local/share/yay-store and adds `yay-store` + a menu entry
yay-store
```

## Files
- `backend.py`: yay/pacman access, the AppStream catalog and ratings. It has no GUI code.
- `yay_store.py`: the Qt entry point and the bridge object exposed to QML as `backend`.
- `qml/`: the Kirigami UI (`Main.qml`, pages and components).

## How it works
yay runs non-interactively (`--noconfirm`, with the diff, edit and clean menus answered `None`) and with `--sudo pkexec`.
Whenever root access is needed, Plasma's password dialog appears.
Don't run the app as root.
