"""GTK3 + Cairo transparent glass wheel, preview cards, and settings dialogs for Linux."""

from __future__ import annotations

import math

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

from logic import hex_rgb, hsv_to_rgb, rgb_to_hsv, section_at

WIDTH = 420
HEIGHT = 640
CX = 210.0
CY = 180.0
ORBIT = 92.0
ORB = 46.0


def _round_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def _clip_text(ctx: cairo.Context, text: str, max_width: float) -> str:
    if ctx.text_extents(text).width <= max_width:
        return text
    s = text
    while s and ctx.text_extents(s + "…").width > max_width:
        s = s[:-1]
    return s + "…"


def _card_for(section: tuple[str, str, str]) -> dict | None:
    sid, _label, text = section
    if sid == "plain":
        return {
            "title": "Plain text",
            "meta": f"{len(text)} characters, no formatting",
            "body": text[:500],
        }
    if sid == "list":
        items = [line for line in text.split("\n") if line]
        noun = "item" if len(items) == 1 else "items"
        return {
            "title": "As a list",
            "meta": f"{len(items)} {noun} · one bullet per line",
            "body": "\n".join(items[:8]),
        }
    if sid == "table":
        rows = [row for row in text.split("\n") if row]
        cols = len(rows[0].split("\t")) if rows else 0
        body = "\n".join("  ".join(row.split("\t")) for row in rows[:6])
        return {
            "title": "As a table",
            "meta": f"{len(rows)} rows × {cols} columns",
            "body": body,
        }
    return None


def _draw_icon(ctx: cairo.Context, sid: str, x: float, y: float, ink: tuple[float, float, float]) -> None:
    ctx.save()
    ctx.translate(x, y)
    ctx.set_source_rgb(*ink)
    ctx.set_line_width(1.4)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if sid == "table":
        ctx.rectangle(-8, -8, 16, 16)
        ctx.move_to(-8, -2.6); ctx.line_to(8, -2.6)
        ctx.move_to(-8, 2.6); ctx.line_to(8, 2.6)
        ctx.move_to(-2.6, -8); ctx.line_to(-2.6, 8)
        ctx.move_to(2.6, -8); ctx.line_to(2.6, 8)
        ctx.stroke()
    elif sid == "plain":
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(15)
        ext = ctx.text_extents("A")
        ctx.move_to(-2 - ext.width / 2 - ext.x_bearing, -ext.y_bearing / 2)
        ctx.show_text("A")
        ctx.set_font_size(9.5)
        ext2 = ctx.text_extents("A")
        ctx.move_to(7 - ext2.width / 2 - ext2.x_bearing, 3 - ext2.y_bearing / 2)
        ctx.show_text("A")
    elif sid == "list":
        for row in (-6, 0, 6):
            ctx.new_sub_path()
            ctx.arc(-7, row, 1.3, 0, math.pi * 2)
            ctx.fill()
            ctx.move_to(-3.5, row)
            ctx.line_to(8, row)
            ctx.stroke()
    else:
        ctx.new_sub_path()
        ctx.arc(0, 1, 7.2, 0.5, math.pi * 1.75)
        ctx.stroke()
        ctx.move_to(5.2, -5.2)
        ctx.line_to(8.2, -1.2)
        ctx.line_to(3.4, -1.6)
        ctx.stroke()
    ctx.restore()


class Wheel:
    """Transparent RGBA GTK3+Cairo glass wheel matching the macOS design."""

    def __init__(self) -> None:
        self.win = Gtk.Window(type=Gtk.WindowType.POPUP)
        self.win.set_decorated(False)
        self.win.set_skip_taskbar_hint(True)
        self.win.set_skip_pager_hint(True)
        self.win.set_keep_above(True)
        self.win.set_app_paintable(True)
        self.win.set_default_size(WIDTH, HEIGHT)
        screen = self.win.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.win.set_visual(visual)

        self.area = Gtk.DrawingArea()
        self.area.set_size_request(WIDTH, HEIGHT)
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.area.connect("draw", self._on_draw)
        self.area.connect("button-press-event", self._on_button_press)
        self.win.add(self.area)

        self.on_click = None
        self.sections: list[tuple[str, str, str]] = []
        self.history: list[str] = []
        self.aim_index = -1
        self.row = 0
        self.accent = "314B8E"
        self.opacity = 10
        self.center_y = CY
        self.panel_gap = 154.0
        self.panels_above = False
        self._win_x = 0
        self._win_y = 0

    def show(
        self,
        x: int,
        y: int,
        sections: list[tuple[str, str, str]],
        history: list[str],
        accent: str,
        opacity: int = 10,
    ) -> None:
        self.sections = sections
        self.history = history
        self.aim_index = -1
        self.row = 0
        self.accent = accent
        self.opacity = opacity
        self._place(x, y)
        self.win.show_all()
        self.win.move(self._win_x, self._win_y)
        self.area.queue_draw()

    def _place(self, x: int, y: int) -> None:
        display = Gdk.Display.get_default()
        monitor = display.get_monitor_at_point(x, y) if display else None
        geom = monitor.get_workarea() if monitor else Gdk.Rectangle()
        if not monitor:
            geom.x, geom.y, geom.width, geom.height = 0, 0, 1920, 1080
        self.panels_above = (geom.y + geom.height - y) < 380 and (y - geom.y) > (geom.y + geom.height - y)
        self.center_y = (HEIGHT - CY) if self.panels_above else CY
        wx = max(geom.x, min(int(x - CX), geom.x + geom.width - WIDTH))
        wy = max(geom.y, min(int(y - self.center_y), geom.y + geom.height - HEIGHT))
        self._win_x = wx
        self._win_y = wy
        self.win.move(wx, wy)

    def hide(self) -> None:
        self.win.hide()

    def draw(self, sections: list[tuple[str, str, str]], aim: int, accent: str) -> None:
        self.sections = sections
        self.aim_index = aim
        self.accent = accent
        self.area.queue_draw()

    def _panel_top(self, height: float) -> float:
        if self.panels_above:
            return self.center_y - self.panel_gap - height
        return self.center_y + self.panel_gap

    def _on_draw(self, _widget: Gtk.Widget, ctx: cairo.Context) -> bool:
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_SOURCE)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.restore()

        count = len(self.sections)
        if count == 0:
            return True

        alpha = max(1, min(100, int(self.opacity))) / 100.0
        ar, ag, ab = hex_rgb(self.accent)
        accent_rgb = (ar / 255.0, ag / 255.0, ab / 255.0)
        ink = (0.09, 0.09, 0.11)
        tone = (0.96, 0.97, 0.99)

        span = (math.pi * 2) / count
        for i, (sid, label, _text) in enumerate(self.sections):
            mid = -math.pi / 2 + i * span
            lx = CX + math.cos(mid) * ORBIT
            ly = self.center_y + math.sin(mid) * ORBIT
            aimed = i == self.aim_index

            # Soft drop shadow
            ctx.save()
            ctx.new_sub_path()
            ctx.arc(lx, ly + 3, ORB + 1, 0, math.pi * 2)
            ctx.set_source_rgba(0, 0, 0, 0.14)
            ctx.fill()
            ctx.restore()

            # Glass orb body
            frost = max(0.0, (alpha - 0.01) / 0.99)
            density = 0.25 + 0.65 * frost
            grad = cairo.RadialGradient(lx, ly, ORB * 0.65, lx, ly, ORB)
            grad.add_color_stop_rgba(0, *tone, density)
            grad.add_color_stop_rgba(0.85, *tone, min(1.0, density + 0.06))
            grad.add_color_stop_rgba(1, *tone, min(1.0, density + 0.18))
            ctx.new_sub_path()
            ctx.arc(lx, ly, ORB - 0.5, 0, math.pi * 2)
            ctx.set_source(grad)
            ctx.fill_preserve()

            if aimed:
                ctx.set_source_rgba(*accent_rgb, 0.16)
                ctx.fill_preserve()

            if aimed:
                ctx.set_source_rgb(*accent_rgb)
                ctx.set_line_width(2.2)
            else:
                rim = cairo.LinearGradient(lx - ORB, ly - ORB, lx + ORB, ly + ORB)
                rim.add_color_stop_rgba(0, 1, 1, 1, 0.92)
                rim.add_color_stop_rgba(0.5, 0.45, 0.47, 0.5, 0.35)
                rim.add_color_stop_rgba(1, 1, 1, 1, 0.78)
                ctx.set_source(rim)
                ctx.set_line_width(1.1)
            ctx.stroke()

            _draw_icon(ctx, sid, lx, ly - 11, ink)

            ctx.save()
            ctx.set_source_rgb(*ink)
            ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(11.5)
            ext = ctx.text_extents(label)
            ctx.move_to(lx - ext.width / 2 - ext.x_bearing, ly + 15)
            ctx.show_text(label)
            ctx.restore()

        # Center pill
        aimed_sec = self.sections[self.aim_index] if 0 <= self.aim_index < count else None
        if aimed_sec and aimed_sec[0] == "history" and self.history:
            pill_text = f"{self.row + 1} / {len(self.history)}"
        elif aimed_sec:
            pill_text = aimed_sec[1]
        else:
            pill_text = "Paste"

        pw, ph = 90.0, 28.0
        _round_rect(ctx, CX - pw / 2, self.center_y - ph / 2, pw, ph, 14)
        ctx.set_source_rgba(*tone, max(0.75, alpha))
        ctx.fill_preserve()
        if self.aim_index < 0:
            ctx.set_source_rgb(*accent_rgb)
            ctx.set_line_width(1.4)
        else:
            ctx.set_source_rgba(0.5, 0.5, 0.52, 0.4)
            ctx.set_line_width(1.0)
        ctx.stroke()

        ctx.save()
        ctx.set_source_rgb(*ink)
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(12.0)
        ext = ctx.text_extents(pill_text)
        ctx.move_to(CX - ext.width / 2 - ext.x_bearing, self.center_y + ext.height / 2)
        ctx.show_text(pill_text)
        ctx.restore()

        # Bottom/Top panel: hint, preview card, or recent copies
        if self.aim_index < 0:
            hint_text = "click an option · Esc cancels"
            ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(11.5)
            hw = ctx.text_extents(hint_text).width + 28
            top = self._panel_top(28)
            _round_rect(ctx, CX - hw / 2, top, hw, 28, 10)
            ctx.set_source_rgba(*tone, 0.90)
            ctx.fill_preserve()
            ctx.set_source_rgba(0.5, 0.5, 0.52, 0.35)
            ctx.set_line_width(1.0)
            ctx.stroke()
            ctx.set_source_rgb(*ink)
            ext = ctx.text_extents(hint_text)
            ctx.move_to(CX - ext.width / 2 - ext.x_bearing, top + 14 + ext.height / 2)
            ctx.show_text(hint_text)
        elif aimed_sec and aimed_sec[0] == "history" and self.history:
            self._draw_history(ctx, tone, ink, accent_rgb)
        elif aimed_sec:
            card = _card_for(aimed_sec)
            if card:
                self._draw_card(ctx, card, tone, ink)

        return True

    def _draw_card(
        self,
        ctx: cairo.Context,
        card: dict,
        tone: tuple[float, float, float],
        ink: tuple[float, float, float],
    ) -> None:
        lines = card["body"].split("\n")[:8]
        height = 52 + len(lines) * 18
        top = self._panel_top(height)
        _round_rect(ctx, 40, top, 340, height, 18)
        ctx.set_source_rgba(*tone, 0.94)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.5, 0.5, 0.52, 0.36)
        ctx.set_line_width(1.0)
        ctx.stroke()

        ctx.set_source_rgb(*ink)
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(12.5)
        ctx.move_to(58, top + 24)
        ctx.show_text(card["title"])

        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(11.0)
        ctx.set_source_rgba(*ink, 0.72)
        meta_w = ctx.text_extents(card["meta"]).width
        ctx.move_to(362 - meta_w, top + 24)
        ctx.show_text(card["meta"])

        ctx.set_source_rgb(*ink)
        ctx.set_font_size(13.0)
        for i, line in enumerate(lines):
            ctx.move_to(58, top + 48 + i * 18)
            ctx.show_text(_clip_text(ctx, line, 300))

    def _draw_history(
        self,
        ctx: cairo.Context,
        tone: tuple[float, float, float],
        ink: tuple[float, float, float],
        accent_rgb: tuple[float, float, float],
    ) -> None:
        height = 36 + 22 * len(self.history)
        top = self._panel_top(height)
        _round_rect(ctx, 40, top, 340, height, 16)
        ctx.set_source_rgba(*tone, 0.94)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.5, 0.5, 0.52, 0.36)
        ctx.set_line_width(1.0)
        ctx.stroke()

        ctx.set_source_rgb(*ink)
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(12.0)
        header = "Recent copy" if len(self.history) == 1 else f"{len(self.history)} recent copies"
        ctx.move_to(56, top + 20)
        ctx.show_text(header)

        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(12.0)
        for i, text in enumerate(self.history):
            y = top + 38 + i * 22
            if i == self.row:
                _round_rect(ctx, 48, y - 13, 324, 20, 6)
                ctx.set_source_rgba(*accent_rgb, 0.20)
                ctx.fill()
            ctx.set_source_rgb(*ink)
            preview = " ".join(text.split())
            ctx.move_to(58, y)
            ctx.show_text(_clip_text(ctx, f"{i + 1}   {preview}", 304))

    def aim(self, pointer: tuple[int, int], count: int) -> int:
        dx = pointer[0] - (self._win_x + CX)
        dy = pointer[1] - (self._win_y + self.center_y)
        return section_at(dx, dy, count)

    def history_row_at(self, pointer: tuple[int, int]) -> int | None:
        if not self.history:
            return None
        height = 36 + 22 * len(self.history)
        top = self._panel_top(height)
        x = pointer[0] - self._win_x
        y = pointer[1] - (self._win_y + top + 25)
        if 48 <= x <= 372 and 0 <= y <= 22 * len(self.history):
            return min(len(self.history) - 1, int(y // 22))
        return None

    def orb_at(self, pointer: tuple[int, int]) -> int | None:
        count = len(self.sections)
        if count <= 0:
            return None
        px = pointer[0] - self._win_x
        py = pointer[1] - self._win_y
        span = (math.pi * 2) / count
        for i in range(count):
            mid = -math.pi / 2 + i * span
            lx = CX + math.cos(mid) * ORBIT
            ly = self.center_y + math.sin(mid) * ORBIT
            if math.hypot(px - lx, py - ly) <= ORB + 6:
                return i
        return None

    def _on_button_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if self.on_click is not None:
            self.on_click(int(event.x_root), int(event.y_root), int(event.button))
        return True


def color_dialog(current: str) -> str | None:
    """GTK color chooser dialog returning RRGGBB or None."""
    r, g, b = hex_rgb(current)
    dlg = Gtk.ColorChooserDialog(title="Section color")
    dlg.set_keep_above(True)
    dlg.set_use_alpha(False)
    dlg.set_rgba(Gdk.RGBA(r / 255.0, g / 255.0, b / 255.0, 1.0))
    dlg.present()
    res = dlg.run()
    chosen = None
    if res == Gtk.ResponseType.OK:
        rgba = dlg.get_rgba()
        chosen = f"{round(rgba.red * 255):02X}{round(rgba.green * 255):02X}{round(rgba.blue * 255):02X}"
    dlg.destroy()
    return chosen


def transparency_dialog(current: int) -> int | None:
    """GTK slider dialog from 10% to 100%."""
    dlg = Gtk.Dialog(title="Section Transparency")
    dlg.set_keep_above(True)
    dlg.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OK, Gtk.ResponseType.OK)
    dlg.set_default_size(340, 140)
    box = dlg.get_content_area()
    box.set_spacing(10)
    box.set_border_width(16)
    label = Gtk.Label(label="10% clear glass · 100% opaque frost")
    label.set_xalign(0)
    scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 1)
    scale.set_value(max(10, min(100, int(current))))
    scale.set_value_pos(Gtk.PositionType.RIGHT)
    box.add(label)
    box.add(scale)
    dlg.show_all()
    dlg.present()
    res = dlg.run()
    chosen = int(round(scale.get_value())) if res == Gtk.ResponseType.OK else None
    dlg.destroy()
    return chosen
