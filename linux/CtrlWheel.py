#!/usr/bin/env python3
"""CtrlWheel for Linux (X11). Hold Ctrl+V to open the wheel. A quick Ctrl+V pastes as usual."""

from __future__ import annotations

import fcntl
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if (APP_DIR / "shared").is_dir():
    SHARED_DIR = APP_DIR / "shared"
    ICON_CANDIDATES = [
        Path("/usr/share/icons/hicolor/256x256/apps/ctrlwheel.png"),
        APP_DIR / "CtrlWheel.png",
    ]
else:
    ROOT = APP_DIR.parent
    SHARED_DIR = ROOT / "shared"
    ICON_CANDIDATES = [
        ROOT / "src" / "CtrlWheel" / "CtrlWheel.png",
        Path("/usr/share/icons/hicolor/256x256/apps/ctrlwheel.png"),
    ]

if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator3
except (ImportError, ValueError):
    try:
        gi.require_version("AppIndicator3", "0.1")
        from gi.repository import AppIndicator3
    except (ImportError, ValueError):
        AppIndicator3 = None

from Xlib import X, XK, display
from Xlib.ext import xtest

from logic import (
    History,
    autostart_enabled,
    desktop_exec,
    load_settings,
    repair_autostart,
    save_settings,
    set_autostart,
)
from ui_gtk import Wheel, color_dialog, history_dialog, transparency_dialog

V_KEYSYM = XK.string_to_keysym("v")
SENSITIVE_TARGETS = {"x-kde-passwordmanagerhint", "application/x-kde-passwordmanagerhint"}


def _acquire_single_instance_lock():
    cache_dir = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "CtrlWheel"
    cache_dir.mkdir(parents=True, exist_ok=True)
    lock_path = cache_dir / "ctrlwheel.lock"
    fh = lock_path.open("w", encoding="utf-8")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    fh.write(str(os.getpid()))
    fh.flush()
    return fh


def _find_icon_path() -> str:
    for path in ICON_CANDIDATES:
        if path.exists():
            return str(path)
    return "edit-paste"


def _autostart_exec() -> str:
    script = Path(__file__).resolve()
    deb_bin = Path("/usr/bin/ctrlwheel")
    deb_script = Path("/usr/share/ctrlwheel/CtrlWheel.py")
    if deb_bin.is_file() and script == deb_script:
        return str(deb_bin)
    return desktop_exec([sys.executable, str(script)])


def _autostart_icon() -> str:
    if Path("/usr/share/icons/hicolor/256x256/apps/ctrlwheel.png").is_file():
        return "ctrlwheel"
    return _find_icon_path()


def clip_targets() -> set[str]:
    try:
        out = subprocess.run(
            ["xclip", "-selection", "clipboard", "-t", "TARGETS", "-o"],
            capture_output=True,
            timeout=1,
        )
        if out.returncode != 0:
            return set()
        return {line.strip().lower() for line in out.stdout.decode("utf-8", "replace").splitlines() if line.strip()}
    except (OSError, subprocess.TimeoutExpired):
        return set()


def clip_is_sensitive() -> bool:
    targets = clip_targets()
    return any(t in SENSITIVE_TARGETS or "passwordmanagerhint" in t for t in targets)


def clip_get() -> str:
    try:
        out = subprocess.run(
            ["xclip", "-selection", "clipboard", "-o"],
            capture_output=True,
            timeout=1,
        )
        if out.returncode != 0:
            return ""
        return out.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""


def clip_set(text: str) -> bool:
    try:
        res = subprocess.run(
            ["xclip", "-selection", "clipboard"],
            input=text.encode("utf-8"),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=1,
        )
        return res.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class App:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.history = History()
        self.display = display.Display()
        self.root_win = self.display.screen().root
        self.v_code = self.display.keysym_to_keycode(V_KEYSYM)
        self.ctrl_code = self.display.keysym_to_keycode(XK.XK_Control_L)
        self.ctrl_r = self.display.keysym_to_keycode(XK.XK_Control_R)
        self.esc = self.display.keysym_to_keycode(XK.XK_Escape)
        self.ret_code = self.display.keysym_to_keycode(XK.XK_Return)
        self.kp_ret_code = self.display.keysym_to_keycode(XK.XK_KP_Enter)
        self.up_code = self.display.keysym_to_keycode(XK.XK_Up)
        self.down_code = self.display.keysym_to_keycode(XK.XK_Down)
        self.del_code = self.display.keysym_to_keycode(XK.XK_Delete)
        self.bs_code = self.display.keysym_to_keycode(XK.XK_BackSpace)
        self._digit_map: dict[int, int] = {}
        for digit, idx in (
            ("1", 0), ("2", 1), ("3", 2), ("4", 3), ("5", 4),
            ("6", 5), ("7", 6), ("8", 7), ("9", 8), ("0", 9),
        ):
            for sym_name in (digit, f"KP_{digit}"):
                ks = XK.string_to_keysym(sym_name)
                if ks:
                    kc = self.display.keysym_to_keycode(ks)
                    if kc:
                        self._digit_map[kc] = idx
        self._grab_masks = (
            X.ControlMask,
            X.ControlMask | X.LockMask,
            X.ControlMask | X.Mod2Mask,
            X.ControlMask | X.LockMask | X.Mod2Mask,
        )
        self._grab_v()

        self.wheel = Wheel()
        self.wheel.on_click = self.on_wheel_click
        self.pending = False
        self.open = False
        self.down_at = 0.0
        self._last_clip = ""
        self._suspended = False
        self._cleaned_up = False
        self._indicator = None
        self._menu = None
        self._check_items: dict[str, Gtk.CheckMenuItem] = {}
        self._updating_menu = False
        self._last_draw_state = None
        self._last_ptr: tuple[int, int] | None = None

        repair_autostart(_autostart_exec(), _autostart_icon())
        self._setup_tray()
        GLib.timeout_add(20, self.pump)

    def _grab_v(self) -> None:
        for mask in self._grab_masks:
            self.root_win.grab_key(self.v_code, mask, False, X.GrabModeAsync, X.GrabModeSync)
        self.display.sync()

    def _ungrab_v(self) -> None:
        for mask in self._grab_masks:
            self.root_win.ungrab_key(self.v_code, mask)
        self.display.sync()

    def _key_down(self, keycode: int) -> bool:
        if not keycode:
            return False
        keymap = self.display.query_keymap()
        return bool(keymap[keycode // 8] & (1 << (keycode % 8)))

    def _ctrl_down(self) -> bool:
        return self._key_down(self.ctrl_code) or self._key_down(self.ctrl_r)

    def _setup_tray(self) -> None:
        if AppIndicator3 is None:
            return

        icon_name = _find_icon_path()
        self._indicator = AppIndicator3.Indicator.new(
            "ctrlwheel",
            icon_name,
            AppIndicator3.IndicatorCategory.APPLICATION_STATUS,
        )
        self._indicator.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        self._indicator.set_title("CtrlWheel")

        menu = Gtk.Menu()

        title_item = Gtk.MenuItem(label="CtrlWheel")
        title_item.set_sensitive(False)
        menu.append(title_item)

        menu.append(Gtk.SeparatorMenuItem())

        on_item = Gtk.CheckMenuItem(label="On")
        on_item.set_active(bool(self.settings.get("on", True)))
        on_item.connect("toggled", self._on_toggle_item, "on")
        self._check_items["on"] = on_item
        menu.append(on_item)

        autostart_item = Gtk.CheckMenuItem(label="Start with system")
        autostart_item.set_active(autostart_enabled())
        autostart_item.connect("toggled", self._on_toggle_autostart)
        self._check_items["autostart"] = autostart_item
        menu.append(autostart_item)

        menu.append(Gtk.SeparatorMenuItem())

        manage_item = Gtk.MenuItem(label="Manage Recent Copies…")
        manage_item.connect("activate", lambda _w: self.manage_history())
        menu.append(manage_item)

        color_item = Gtk.MenuItem(label="Accent color…")
        color_item.connect("activate", lambda _w: self.pick_color())
        menu.append(color_item)

        transp_item = Gtk.MenuItem(label="Glass Transparency…")
        transp_item.connect("activate", lambda _w: self.pick_transparency())
        menu.append(transp_item)

        menu.append(Gtk.SeparatorMenuItem())

        quit_item = Gtk.MenuItem(label="Quit CtrlWheel")
        quit_item.connect("activate", lambda _w: self.quit())
        menu.append(quit_item)

        menu.show_all()
        self._menu = menu
        self._indicator.set_menu(menu)

    def _on_toggle_item(self, item: Gtk.CheckMenuItem, key: str) -> None:
        if self._updating_menu:
            return
        self.settings[key] = item.get_active()
        save_settings(self.settings)

    def _on_toggle_autostart(self, item: Gtk.CheckMenuItem) -> None:
        if self._updating_menu:
            return
        want = item.get_active()
        if not set_autostart(want, _autostart_exec(), _autostart_icon()):
            print("CtrlWheel: failed to update autostart entry.", file=sys.stderr)
            self._updating_menu = True
            try:
                item.set_active(autostart_enabled())
            finally:
                self._updating_menu = False

    def pick_color(self) -> bool:
        picked = color_dialog(self.settings["accent"])
        if picked:
            self.settings["accent"] = picked
            save_settings(self.settings)
        return False

    def pick_transparency(self) -> bool:
        picked = transparency_dialog(self.settings.get("opacity", 10), accent=self.settings["accent"])
        if picked:
            self.settings["opacity"] = picked
            save_settings(self.settings)
        return False

    def manage_history(self) -> bool:
        if self.open:
            self.close_wheel(False)
        self.note_clip()
        updated = history_dialog(list(self.history.items), accent=self.settings["accent"])
        if updated is not None:
            self.history.replace(updated)
            current_clip = clip_get()
            if current_clip:
                self._last_clip = current_clip
        return False

    def note_clip(self) -> None:
        if self._suspended or clip_is_sensitive():
            return
        text = clip_get()
        if text and text != self._last_clip:
            self._last_clip = text
            self.history.note(text)

    def send_ctrl_v(self) -> None:
        ctrl_held = self._ctrl_down()
        self._ungrab_v()
        try:
            seq = []
            if not ctrl_held:
                seq.append((self.ctrl_code, X.KeyPress))
            seq.append((self.v_code, X.KeyPress))
            seq.append((self.v_code, X.KeyRelease))
            if not ctrl_held:
                seq.append((self.ctrl_code, X.KeyRelease))
            for code, kind in seq:
                xtest.fake_input(self.display, kind, code)
            self.display.sync()
            time.sleep(0.03)
        finally:
            self._grab_v()

    def deliver(self, text: str) -> None:
        self._suspended = True
        previous = clip_get()
        if not clip_set(text):
            self._suspended = False
            return
        time.sleep(0.02)
        self.send_ctrl_v()

        def restore() -> bool:
            try:
                if previous and clip_get() == text:
                    clip_set(previous)
                    self._last_clip = previous
            finally:
                self._suspended = False
            return False

        GLib.timeout_add(450, restore)

    def pointer(self) -> tuple[int, int]:
        p = self.root_win.query_pointer()
        return p.root_x, p.root_y

    def open_wheel(self) -> None:
        self.note_clip()
        if not self.history.items:
            self.pending = False
            self.send_ctrl_v()
            return
        self.open = True
        self.pending = False
        self._last_draw_state = None
        self._last_ptr = None
        x, y = self.pointer()
        self.wheel.show(x, y, self.history.items, self.settings["accent"], self.settings.get("opacity", 10))
        self.root_win.grab_keyboard(True, X.GrabModeAsync, X.GrabModeAsync, X.CurrentTime)
        self._allow(X.AsyncKeyboard, X.CurrentTime)

    def _sync_wheel_history(self) -> None:
        if not self.history.items:
            self.close_wheel(False)
            return
        self.wheel.row = max(0, min(self.wheel.row, len(self.history.items) - 1))
        self.wheel.history = self.history.items
        self._last_draw_state = None
        self.wheel.redraw()

    def on_wheel_click(self, x_root: int, y_root: int, button: int) -> None:
        if not self.open:
            return
        if button != 1:
            self.close_wheel(False)
            return
        ptr = (x_root, y_root)
        if self.wheel.history_manage_at(ptr):
            self.close_wheel(False)
            GLib.idle_add(self.manage_history)
            return
        action = self.wheel.history_action_at(ptr)
        if action is not None:
            kind, act_row = action
            if kind == "up" and act_row > 0:
                if self.history.move(act_row, act_row - 1):
                    self.wheel.row = act_row - 1
                    self._sync_wheel_history()
            elif kind == "down" and act_row < len(self.history.items) - 1:
                if self.history.move(act_row, act_row + 1):
                    self.wheel.row = act_row + 1
                    self._sync_wheel_history()
            elif kind == "delete":
                if self.history.remove_at(act_row):
                    current_clip = clip_get()
                    if current_clip:
                        self._last_clip = current_clip
                    self._sync_wheel_history()
            return
        row = self.wheel.history_row_at(ptr)
        if row is not None and 0 <= row < len(self.history.items):
            self.close_wheel(True, chosen_text=self.history.items[row])
            return
        if self.wheel.panel_contains(ptr):
            return
        self.close_wheel(False)

    def close_wheel(self, paste: bool, chosen_text: str | None = None) -> None:
        text: str | None = chosen_text
        try:
            if paste and text is None and 0 <= self.wheel.row < len(self.history.items):
                text = self.history.items[self.wheel.row]
        finally:
            self.wheel.hide()
            self.open = False
            self.pending = False
            self._last_draw_state = None
            try:
                self.display.ungrab_keyboard(X.CurrentTime)
            except Exception:
                pass
            self._allow(X.AsyncKeyboard, X.CurrentTime)
        if text:
            def _do_deliver() -> bool:
                self.deliver(text)
                return False

            GLib.timeout_add(60, _do_deliver)

    def on_key(self, ev, is_repeat_release: bool = False) -> None:
        code = ev.detail
        down = ev.type == X.KeyPress
        ctrl = bool(ev.state & X.ControlMask)

        # Ignore X11 auto-repeat KeyRelease/KeyPress pairs while V is physically held
        if not down and code == self.v_code and (is_repeat_release or self._key_down(self.v_code)):
            self._allow(X.AsyncKeyboard, ev.time)
            return

        if (self.pending or self.open) and down and code == self.v_code:
            self._allow(X.AsyncKeyboard, ev.time)
            return

        if not self.open and down and code == self.v_code and ctrl and self.settings.get("on", True):
            self.pending = True
            self.down_at = time.monotonic()
            self._allow(X.AsyncKeyboard, ev.time)
            return

        if self.pending and not down and code == self.v_code:
            self.pending = False
            self._allow(X.AsyncKeyboard, ev.time)
            self.send_ctrl_v()
            return

        if self.open and not down and code == self.v_code:
            self._allow(X.AsyncKeyboard, ev.time)
            return

        if self.open and down and code == self.esc:
            self.close_wheel(False)
            return

        if self.open and down and code in (self.ret_code, self.kp_ret_code):
            self.close_wheel(True)
            return

        if self.open and down and code in self._digit_map and not (ev.state & (X.ControlMask | X.Mod1Mask)):
            idx = self._digit_map[code]
            if 0 <= idx < len(self.history.items):
                self.close_wheel(True, chosen_text=self.history.items[idx])
                return

        if self.open and down and code == self.up_code and self.history.items:
            reorder_mod = bool(ev.state & (X.Mod1Mask | X.ShiftMask))
            if reorder_mod and self.wheel.row > 0:
                if self.history.move(self.wheel.row, self.wheel.row - 1):
                    self.wheel.row -= 1
                    self._sync_wheel_history()
            else:
                self.wheel.row = (self.wheel.row - 1) % len(self.history.items)
                self._last_draw_state = None
            self._allow(X.AsyncKeyboard, ev.time)
            return

        if self.open and down and code == self.down_code and self.history.items:
            reorder_mod = bool(ev.state & (X.Mod1Mask | X.ShiftMask))
            if reorder_mod and self.wheel.row < len(self.history.items) - 1:
                if self.history.move(self.wheel.row, self.wheel.row + 1):
                    self.wheel.row += 1
                    self._sync_wheel_history()
            else:
                self.wheel.row = (self.wheel.row + 1) % len(self.history.items)
                self._last_draw_state = None
            self._allow(X.AsyncKeyboard, ev.time)
            return

        if self.open and down and code in (self.del_code, self.bs_code) and self.history.items:
            if self.history.remove_at(self.wheel.row):
                current_clip = clip_get()
                if current_clip:
                    self._last_clip = current_clip
                self._sync_wheel_history()
            self._allow(X.AsyncKeyboard, ev.time)
            return

        if self.open:
            self._allow(X.AsyncKeyboard, ev.time)
            return

        self._allow(X.ReplayKeyboard, ev.time)

    def _allow(self, mode, when) -> None:
        try:
            self.display.allow_events(mode, when)
            self.display.sync()
        except Exception:
            pass

    def _drain_events(self) -> list:
        events = []
        while self.display.pending_events():
            events.append(self.display.next_event())
        return events

    def pump(self) -> bool:
        try:
            events = self._drain_events()
            i = 0
            while i < len(events):
                ev = events[i]
                if ev.type in (X.KeyPress, X.KeyRelease):
                    is_repeat_release = (
                        ev.type == X.KeyRelease
                        and i + 1 < len(events)
                        and events[i + 1].type == X.KeyPress
                        and events[i + 1].detail == ev.detail
                        and events[i + 1].time == ev.time
                    )
                    self.on_key(ev, is_repeat_release=is_repeat_release)
                    if is_repeat_release:
                        i += 2
                        continue
                else:
                    self._allow(X.ReplayKeyboard, X.CurrentTime)
                i += 1

            if self.pending and not self.open:
                if not self._key_down(self.v_code):
                    self.pending = False
                    self._allow(X.AsyncKeyboard, X.CurrentTime)
                    self.send_ctrl_v()
                elif (time.monotonic() - self.down_at) * 1000 >= self.settings["holdMs"]:
                    if self._ctrl_down():
                        self.open_wheel()
                    else:
                        self.pending = False
                        self._allow(X.AsyncKeyboard, X.CurrentTime)
                        self.send_ctrl_v()

            if self.open:
                ptr = self.pointer()
                row = self.wheel.history_row_at(ptr)
                if row is not None and ptr != self._last_ptr:
                    self.wheel.row = row
                self._last_ptr = ptr
                hover = self.wheel.hover_at(ptr)
                opacity = self.settings.get("opacity", 10)
                accent = self.settings["accent"]
                state = (self.wheel.row, hover, opacity, accent, len(self.history.items))
                if state != self._last_draw_state:
                    self._last_draw_state = state
                    self.wheel.hover_target = hover
                    self.wheel.opacity = opacity
                    self.wheel.accent = accent
                    self.wheel.redraw()

            if int(time.monotonic() * 2) != getattr(self, "_tick", None):
                self._tick = int(time.monotonic() * 2)
                if not self.open:
                    self.note_clip()
        except Exception as exc:
            print(f"CtrlWheel pump error: {exc}", file=sys.stderr)
            if self.open:
                self.close_wheel(False)
        return not self._cleaned_up

    def quit(self) -> bool:
        self.cleanup()
        Gtk.main_quit()
        return False

    def cleanup(self) -> None:
        if self._cleaned_up:
            return
        self._cleaned_up = True
        try:
            self.display.ungrab_keyboard(X.CurrentTime)
            self._ungrab_v()
            self._allow(X.AsyncKeyboard, X.CurrentTime)
        except Exception:
            pass

    def run(self) -> None:
        def _handle_signal(_signum, _frame) -> None:
            GLib.idle_add(self.quit)

        signal.signal(signal.SIGINT, _handle_signal)
        signal.signal(signal.SIGTERM, _handle_signal)
        try:
            Gtk.main()
        finally:
            self.cleanup()


def main() -> int:
    if not os.environ.get("DISPLAY"):
        print("CtrlWheel requires an X11 display (DISPLAY is not set).", file=sys.stderr)
        return 1
    lock_fh = _acquire_single_instance_lock()
    if lock_fh is None:
        print("CtrlWheel is already running.", file=sys.stderr)
        return 0
    try:
        App().run()
    finally:
        try:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
            lock_fh.close()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
