# CtrlWheel

[Español](README.md) · [English](README.en.md)

A sleek floating Recent Copies picker for `Ctrl+V`

> **Fork Notice & Credits:** This repository is a fork of [Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel), originally created by **Yury Mikhno**. All original credit belongs to him — this fork turns the **Linux (X11)** version into a modern dark-glass **Recent Copies** palette with individual/batch deletion, reordering, instant number-key paste, native `.deb` packaging, and security hardening.

Hold `Ctrl+V` a moment longer (~300 ms) and a translucent dark-glass palette opens right by the cursor so you can paste, reorder, or delete any of your last 10 saved copies. A quick `Ctrl+V` still pastes as usual. Everything stays local on your machine and is never sent anywhere.

<p align="center">
  <img src="docs/screenshots/linux-recent.png" alt="CtrlWheel on Linux showing the modern dark-glass Recent Copies palette" width="440" />
</p>

Original Author: **Yury Mikhno** ([Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel))  
Linux Fork Maintainer: **mendozalz** ([mendozalz/ctrl_wheel](https://github.com/mendozalz/ctrl_wheel))

[![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)](https://kernel.org/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![GTK3](https://img.shields.io/badge/GTK3%20%2B%20Cairo-4A86CF?style=for-the-badge&logo=gnome&logoColor=white)](https://www.gtk.org/)
[![C#](https://img.shields.io/badge/C%23-239120?style=for-the-badge&logo=csharp&logoColor=white)](https://learn.microsoft.com/dotnet/csharp/)
[![Windows](https://img.shields.io/badge/Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![macOS](https://img.shields.io/badge/macOS-000000?style=for-the-badge&logo=apple&logoColor=white)](https://www.apple.com/macos/)

---

## Why These Changes Were Made

Three practical reasons drove the redesign in this fork:

1. **Focused exclusively on `Recent Copies` (*As a table*, *Plain text*, and *As a list* removed on Linux):**
   - In everyday usage, the extra formatting sections (*As a table*, *Plain text*, *As a list*) added little practical value while forcing an extra radial-wheel step before reaching recent clipboard history.
   - Keeping only **Recent Copies** lets holding `Ctrl+V` jump straight into your saved copies ready to paste with a single click or number key (`1`–`9` / `0`).
2. **Full clipboard history management (individual delete, batch delete, and reordering):**
   - Upstream only offered a read-only list of the last 10 copies, with no way to remove unwanted/sensitive entries or move frequently pasted snippets to the top.
   - You can now delete (`×` / `Del`) and reorder (`↑` / `↓` or `Alt+↑`/`Alt+↓`) directly in the floating palette, or open the full **Manage Recent Copies…** dialog with multi-select checkboxes, *Select all*, **Delete selected**, **Clear all**, individual delete, and drag-and-drop (`⋮⋮`) or button reordering.
3. **Modern dark-glass visual overhaul:**
   - Rebuilt the Linux UI using **GTK3 + Cairo + PangoCairo** with dark smoked glass, multi-layered drop shadows, dynamic accent-tinted ambient glow, luminous rim highlights, full Unicode/emoji rendering, and matching styled dialogs for managing copies and glass transparency.

---

## Supported Operating System & Why

| Platform | Status in this fork | Reason |
| --- | --- | --- |
| **Linux (X11 / XWayland)** | **Active flagship version** (`Recent Copies` only, individual & batch delete, reordering, dark-glass UI, and `.deb` packaging). | This is the active development and daily-use environment for this fork (`Python` + `GTK3` + `Cairo` + `PangoCairo` + `AyatanaAppIndicator3` + `python3-xlib` + `xclip`). It requires **X11** (or XWayland) because **pure Wayland** blocks global `Ctrl+V` key grabs and cross-window paste injection by design. |
| **Windows 10 & 11** (`src/CtrlWheel/`) | **Unchanged upstream version** (full 4-section wheel, without history manager or dark-glass redesign). | Built with **C# / .NET / WPF**, requiring a Windows environment and the desktop .NET SDK to build and verify native hooks and UI. |
| **macOS** (`desktop/`) | **Unchanged upstream version** (full 4-section wheel). | Built with **Electron + Objective-C (`WheelGlass.dylib`)**, requiring macOS and Xcode to build, sign, and test Accessibility / Input Monitoring permissions. |

---

## What's Inside on Linux (X11)

| Feature | Description |
| --- | --- |
| **Recent Copies** (Dark-glass palette) | Keeps the last 10 copies in memory while CtrlWheel runs and opens immediately when holding `Ctrl+V`. |
| **Instant paste** | Click any row, navigate with `↑`/`↓` + `Enter`, or press **`1`–`9`** (and **`0`** for item #10) to paste immediately. |
| **Inline palette controls** | Hovering/selecting a row reveals vector **`↑`**, **`↓`**, and **`×`** buttons right in the card; keyboard shortcuts `Alt+↑`/`Alt+↓` (or `Shift+↑`/`Shift+↓`) and `Delete`/`BackSpace` also work live. |
| **Manage Recent Copies…** | Dedicated dark-glass GTK dialog (via the palette's **Manage** button or the tray menu) with multi-select checkboxes, *Select all*, **Delete selected**, **Clear all**, per-row delete, and drag-and-drop (`⋮⋮`) or `↑`/`↓` reordering. |
| **Accent color…** | Pick any highlight color; ambient glows, pills, borders, and text contrast adapt automatically. |
| **Glass Transparency…** | Slider from 10% (sleek smoked glass) to 100% (solid obsidian). |
| **Start with system** | Toggle in the tray menu to launch CtrlWheel automatically at login (manages `~/.config/autostart/ctrlwheel.desktop` via XDG Autostart). |

A quick `Ctrl+V`, password fields, and shortcuts combining `Shift`, `Alt`, or `Win` leave the palette alone.

---

## Installation & Usage

### Linux (X11) — Recommended version with all fork features

Requires an **X11** (or XWayland) session.

#### Build & Install `.deb` (Debian / Ubuntu)

```bash
git clone https://github.com/mendozalz/ctrl_wheel.git
cd ctrl_wheel
bash linux/build-deb.sh
sudo apt install --reinstall ./dist/ctrlwheel_1.3.0_all.deb
ctrlwheel &
```

#### Run from source

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 xclip python3-venv
bash linux/run.sh
```

The icon appears in the system tray.

---

### Windows 10 and 11 (upstream implementation)

> **Note:** Keeps the original 4-section wheel (*As a table*, *Plain text*, *As a list*, and *Recent copies*).

The same `CtrlWheel.exe` runs on Windows 10 and Windows 11. Build from `src/CtrlWheel` with the [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0) (`dotnet publish src/CtrlWheel/CtrlWheel.csproj -c Release -o publish`) or download official builds from [upstream releases](https://github.com/Duneholy/ctrl_wheel/releases).

### macOS (upstream implementation)

> **Note:** Keeps the original 4-section wheel (*As a table*, *Plain text*, *As a list*, and *Recent copies*).

Download **`CtrlWheel-1.3.0.dmg`** from [upstream releases](https://github.com/Duneholy/ctrl_wheel/releases/latest), run `Install CtrlWheel.command`, and grant Accessibility + Input Monitoring permissions.

<p align="center">
  <img src="docs/screenshots/ctrlwheel_gif.gif" alt="Original upstream CtrlWheel demo" width="480" />
</p>

---

## Project Structure

```text
linux/               # Linux X11 (Python / GTK3 / AyatanaAppIndicator3 / build-deb.sh) — active fork target
shared/              # History operations (single/batch delete, reorder) & dark-glass GTK3+Cairo+PangoCairo UI
src/CtrlWheel/       # Windows 10 and 11 (C# / .NET / WPF — upstream)
desktop/             # macOS (Electron — upstream)
```

Settings live locally in:
- **Linux:** `~/.config/CtrlWheel`
- **Windows:** `%APPDATA%\CtrlWheel`
- **macOS:** `~/Library/Application Support/CtrlWheel`

Recent copies stay in memory only while the program is running.

---

## Credits & License

Originally created by **Yury Mikhno** at [Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel).

[MIT](LICENSE) © Yury Mikhno, 2026
