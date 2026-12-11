"""Modern GTK3 + Cairo dark-glass Recent Copies palette and styled dialogs for Linux."""

from __future__ import annotations

import math

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gtk, Pango, PangoCairo

from logic import CAP, hex_rgb

PAD = 22.0
CARD_W = 408.0
WIDTH = int(CARD_W + 2 * PAD)
HEADER_H = 54.0
LIST_PAD_TOP = 8.0
ROW_H = 38.0
ROW_GAP = 5.0
ROW_PITCH = ROW_H + ROW_GAP
LIST_PAD_BOT = 8.0
FOOTER_H = 34.0
CARD_RADIUS = 20.0


def _rgb(accent_hex: str) -> tuple[float, float, float]:
    r, g, b = hex_rgb(accent_hex)
    return r / 255.0, g / 255.0, b / 255.0


def _mix(
    c1: tuple[float, float, float],
    c2: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
    )


def _contrast_ink(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return (0.06, 0.08, 0.14) if lum > 0.62 else (0.98, 0.99, 1.0)


def _contrast_hex(accent_hex: str) -> str:
    ink = _contrast_ink(_rgb(accent_hex))
    return "#0F172A" if ink[0] < 0.5 else "#FFFFFF"


def _round_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def _meta_tag(text: str) -> str:
    lines = text.count("\n") + 1
    if lines > 1:
        return f"{lines} lines"
    n = len(text)
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return f"{n}c"


def _draw_text(
    ctx: cairo.Context,
    text: str,
    x: float,
    y: float,
    font: str,
    rgba: tuple[float, float, float, float],
    max_width: float | None = None,
    align: str = "left",
    valign: str = "top",
) -> tuple[float, float]:
    layout = PangoCairo.create_layout(ctx)
    layout.set_font_description(Pango.FontDescription.from_string(font))
    layout.set_text(text, -1)
    if max_width is not None:
        layout.set_width(int(max(1.0, max_width) * Pango.SCALE))
        layout.set_ellipsize(Pango.EllipsizeMode.END)
        layout.set_single_paragraph_mode(True)
    w, h = layout.get_pixel_size()
    dx = x
    if align == "center":
        dx = x - w / 2.0
    elif align == "right":
        dx = x - w
    dy = y
    if valign == "center":
        dy = y - h / 2.0
    elif valign == "bottom":
        dy = y - h
    ctx.save()
    ctx.set_source_rgba(*rgba)
    ctx.move_to(dx, dy)
    PangoCairo.show_layout(ctx, layout)
    ctx.restore()
    return float(w), float(h)


def _draw_history_icon(ctx: cairo.Context, cx: float, cy: float, color: tuple[float, float, float]) -> None:
    ctx.save()
    ctx.translate(cx, cy)
    ctx.set_source_rgb(*color)
    ctx.set_line_width(1.85)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # Circular history arc
    ctx.new_sub_path()
    ctx.arc(0, 0.5, 6.8, -math.pi * 0.82, math.pi * 0.78)
    ctx.stroke()
    # Arrowhead at top-left
    ctx.move_to(-6.8, -2.5)
    ctx.line_to(-5.5, -6.2)
    ctx.line_to(-1.8, -4.6)
    ctx.stroke()
    # Clock hands
    ctx.move_to(0, -3.2)
    ctx.line_to(0, 0.8)
    ctx.line_to(2.8, 2.2)
    ctx.stroke()
    ctx.restore()


def _draw_sliders_icon(ctx: cairo.Context, cx: float, cy: float, rgba: tuple[float, float, float, float]) -> None:
    ctx.save()
    ctx.translate(cx, cy)
    ctx.set_source_rgba(*rgba)
    ctx.set_line_width(1.35)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for row_y, knob_x in ((-3.5, -1.5), (0.0, 2.2), (3.5, -0.5)):
        ctx.move_to(-5.0, row_y)
        ctx.line_to(5.0, row_y)
        ctx.stroke()
        ctx.new_sub_path()
        ctx.arc(knob_x, row_y, 1.5, 0, math.pi * 2)
        ctx.fill()
    ctx.restore()


def _draw_action_glyph(
    ctx: cairo.Context,
    kind: str,
    cx: float,
    cy: float,
    rgba: tuple[float, float, float, float],
) -> None:
    ctx.save()
    ctx.translate(cx, cy)
    ctx.set_source_rgba(*rgba)
    ctx.set_line_width(1.7)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if kind == "up":
        ctx.move_to(-3.8, 1.8)
        ctx.line_to(0.0, -2.2)
        ctx.line_to(3.8, 1.8)
        ctx.stroke()
    elif kind == "down":
        ctx.move_to(-3.8, -1.8)
        ctx.line_to(0.0, 2.2)
        ctx.line_to(3.8, -1.8)
        ctx.stroke()
    elif kind == "delete":
        ctx.move_to(-3.2, -3.2)
        ctx.line_to(3.2, 3.2)
        ctx.move_to(3.2, -3.2)
        ctx.line_to(-3.2, 3.2)
        ctx.stroke()
    ctx.restore()


class Wheel:
    """Modern dark-glass floating Recent Copies palette rendered with GTK3 + Cairo."""

    def __init__(self) -> None:
        self.win = Gtk.Window(type=Gtk.WindowType.POPUP)
        self.win.set_decorated(False)
        self.win.set_skip_taskbar_hint(True)
        self.win.set_skip_pager_hint(True)
        self.win.set_keep_above(True)
        self.win.set_app_paintable(True)
        screen = self.win.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.win.set_visual(visual)

        self.area = Gtk.DrawingArea()
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.area.connect("draw", self._on_draw)
        self.area.connect("button-press-event", self._on_button_press)
        self.win.add(self.area)

        self.on_click = None
        self.history: list[str] = []
        self.row = 0
        self.accent = "4F7CFF"
        self.opacity = 10
        self.hover_target: tuple[str, int] | None = None
        self.anchor_bottom = False
        self._win_x = 0
        self._win_y = 0
        self._win_h = 260

    def _card_height(self, count: int | None = None) -> float:
        n = max(1, len(self.history) if count is None else count)
        return HEADER_H + LIST_PAD_TOP + n * ROW_H + max(0, n - 1) * ROW_GAP + LIST_PAD_BOT + FOOTER_H

    def _card_top(self) -> float:
        ch = self._card_height()
        if self.anchor_bottom:
            return max(PAD, self._win_h - PAD - ch)
        return PAD

    def show(
        self,
        x: int,
        y: int,
        history: list[str],
        accent: str,
        opacity: int = 10,
    ) -> None:
        self.history = history
        self.row = 0
        self.accent = accent
        self.opacity = opacity
        self.hover_target = None

        ch = self._card_height()
        self._win_h = int(math.ceil(ch + 2 * PAD))
        self.area.set_size_request(WIDTH, self._win_h)
        self.win.resize(WIDTH, self._win_h)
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

        space_below = (geom.y + geom.height) - y
        space_above = y - geom.y
        self.anchor_bottom = space_below < self._win_h + 12 and space_above > space_below

        wx = int(x - WIDTH / 2)
        if self.anchor_bottom:
            wy = int(y - self._win_h + 10)
        else:
            wy = int(y - 14)

        wx = max(geom.x, min(wx, geom.x + geom.width - WIDTH))
        wy = max(geom.y, min(wy, geom.y + geom.height - self._win_h))
        self._win_x = wx
        self._win_y = wy
        self.win.move(wx, wy)

    def hide(self) -> None:
        self.hover_target = None
        self.win.hide()

    def redraw(self) -> None:
        self.area.queue_draw()

    def _manage_rect(self) -> tuple[float, float, float, float]:
        top = self._card_top()
        return (PAD + CARD_W - 96.0, top + 13.0, 82.0, 28.0)

    def _row_rect(self, index: int) -> tuple[float, float, float, float]:
        top = self._card_top()
        rx = PAD + 10.0
        ry = top + HEADER_H + LIST_PAD_TOP + index * ROW_PITCH
        return (rx, ry, CARD_W - 20.0, ROW_H)

    def _action_rects(self, index: int) -> tuple[tuple[str, float, float, float, float], ...]:
        rx, ry, rw, rh = self._row_rect(index)
        by = ry + (rh - 24.0) / 2.0
        return (
            ("up", rx + rw - 92.0, by, 24.0, 24.0),
            ("down", rx + rw - 63.0, by, 24.0, 24.0),
            ("delete", rx + rw - 34.0, by, 24.0, 24.0),
        )

    def _on_draw(self, _widget: Gtk.Widget, ctx: cairo.Context) -> bool:
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_SOURCE)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.restore()

        if not self.history:
            return True

        accent = _rgb(self.accent)
        accent_light = _mix(accent, (1.0, 1.0, 1.0), 0.34)
        accent_deep = _mix(accent, (0.04, 0.05, 0.09), 0.28)
        accent_ink = _contrast_ink(accent)

        opacity = max(10, min(100, int(self.opacity)))
        frost = (opacity - 10) / 90.0
        glass_alpha = 0.78 + 0.19 * frost

        cx = PAD
        cy = self._card_top()
        cw = CARD_W
        ch = self._card_height()

        # Multi-layered elevation shadow + soft accent ambient halo
        for spread, dy, alpha in ((11.0, 7.0, 0.09), (6.0, 5.0, 0.16), (2.5, 3.0, 0.24)):
            _round_rect(ctx, cx - spread, cy - spread + dy, cw + spread * 2, ch + spread * 2, CARD_RADIUS + spread * 0.6)
            ctx.set_source_rgba(0.01, 0.02, 0.05, alpha)
            ctx.fill()

        # Main dark-glass surface
        _round_rect(ctx, cx, cy, cw, ch, CARD_RADIUS)
        bg = cairo.LinearGradient(cx, cy, cx, cy + ch)
        bg.add_color_stop_rgba(0.0, 0.10, 0.115, 0.165, glass_alpha)
        bg.add_color_stop_rgba(1.0, 0.055, 0.065, 0.10, min(0.98, glass_alpha + 0.04))
        ctx.set_source(bg)
        ctx.fill()

        # Clipped ambient aurora glows + footer tint inside card
        ctx.save()
        _round_rect(ctx, cx, cy, cw, ch, CARD_RADIUS)
        ctx.clip()

        # Top-left accent bloom
        glow1 = cairo.RadialGradient(cx + 42, cy + 24, 4, cx + 42, cy + 24, 210)
        glow1.add_color_stop_rgba(0.0, *accent_light, 0.25)
        glow1.add_color_stop_rgba(0.45, *accent, 0.10)
        glow1.add_color_stop_rgba(1.0, *accent, 0.0)
        ctx.set_source(glow1)
        ctx.paint()

        # Top-right subtle secondary bloom
        glow2 = cairo.RadialGradient(cx + cw - 36, cy + 16, 4, cx + cw - 36, cy + 16, 150)
        glow2.add_color_stop_rgba(0.0, *accent_light, 0.11)
        glow2.add_color_stop_rgba(1.0, *accent, 0.0)
        ctx.set_source(glow2)
        ctx.paint()

        # Footer darker glass strip
        fy = cy + ch - FOOTER_H
        ctx.rectangle(cx, fy, cw, FOOTER_H)
        ctx.set_source_rgba(0.02, 0.025, 0.045, 0.34)
        ctx.fill()

        # Top specular inner highlight
        spec = cairo.LinearGradient(cx + 24, cy, cx + cw - 24, cy)
        spec.add_color_stop_rgba(0.0, 1, 1, 1, 0.0)
        spec.add_color_stop_rgba(0.25, 1, 1, 1, 0.20)
        spec.add_color_stop_rgba(0.75, *accent_light, 0.18)
        spec.add_color_stop_rgba(1.0, 1, 1, 1, 0.0)
        ctx.set_source(spec)
        ctx.set_line_width(1.0)
        ctx.move_to(cx + 16, cy + 1.0)
        ctx.line_to(cx + cw - 16, cy + 1.0)
        ctx.stroke()

        ctx.restore()

        # Luminous diagonal glass rim border
        _round_rect(ctx, cx + 0.5, cy + 0.5, cw - 1.0, ch - 1.0, CARD_RADIUS - 0.5)
        rim = cairo.LinearGradient(cx, cy, cx + cw, cy + ch)
        rim.add_color_stop_rgba(0.0, *_mix((1.0, 1.0, 1.0), accent_light, 0.35), 0.42)
        rim.add_color_stop_rgba(0.45, *accent_light, 0.18)
        rim.add_color_stop_rgba(1.0, 1.0, 1.0, 1.0, 0.12)
        ctx.set_source(rim)
        ctx.set_line_width(1.15)
        ctx.stroke()

        # Header icon badge
        bx, by, bs = cx + 16.0, cy + 12.0, 30.0
        _round_rect(ctx, bx, by, bs, bs, 9.0)
        badge_grad = cairo.LinearGradient(bx, by, bx + bs, by + bs)
        badge_grad.add_color_stop_rgb(0.0, *accent_light)
        badge_grad.add_color_stop_rgb(1.0, *accent_deep)
        ctx.set_source(badge_grad)
        ctx.fill_preserve()
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.24)
        ctx.set_line_width(0.8)
        ctx.stroke()
        _draw_history_icon(ctx, bx + bs / 2.0, by + bs / 2.0, accent_ink)

        # Header title + count pill
        title_w, _ = _draw_text(
            ctx,
            "Recent Copies",
            cx + 56.0,
            cy + HEADER_H / 2.0,
            "Sans Bold 11.5",
            (0.97, 0.98, 1.0, 0.98),
            valign="center",
        )
        pill_text = f"{len(self.history)} / {CAP}"
        pill_x = cx + 56.0 + title_w + 10.0
        pill_w = 52.0
        pill_h = 20.0
        pill_y = cy + (HEADER_H - pill_h) / 2.0
        _round_rect(ctx, pill_x, pill_y, pill_w, pill_h, 10.0)
        ctx.set_source_rgba(*accent, 0.24)
        ctx.fill_preserve()
        ctx.set_source_rgba(*accent_light, 0.45)
        ctx.set_line_width(0.9)
        ctx.stroke()
        _draw_text(
            ctx,
            pill_text,
            pill_x + pill_w / 2.0,
            pill_y + pill_h / 2.0,
            "Sans Bold 8.5",
            (*accent_light, 0.98),
            align="center",
            valign="center",
        )

        # Header "Manage" button
        mx, my, mw, mh = self._manage_rect()
        manage_hovered = self.hover_target == ("manage", -1)
        _round_rect(ctx, mx, my, mw, mh, 9.0)
        if manage_hovered:
            ctx.set_source_rgba(*accent, 0.36)
            ctx.fill_preserve()
            ctx.set_source_rgba(*accent_light, 0.85)
            ctx.set_line_width(1.1)
            ctx.stroke()
            m_ink = (1.0, 1.0, 1.0, 0.98)
        else:
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.075)
            ctx.fill_preserve()
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.16)
            ctx.set_line_width(0.9)
            ctx.stroke()
            m_ink = (0.88, 0.91, 0.96, 0.92)
        _draw_sliders_icon(ctx, mx + 14.0, my + mh / 2.0, m_ink)
        _draw_text(
            ctx,
            "Manage",
            mx + 25.0,
            my + mh / 2.0,
            "Sans Bold 9",
            m_ink,
            valign="center",
        )

        # Header hairline separator
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.08)
        ctx.set_line_width(1.0)
        ctx.move_to(cx + 14.0, cy + HEADER_H)
        ctx.line_to(cx + cw - 14.0, cy + HEADER_H)
        ctx.stroke()

        # Copy rows
        total = len(self.history)
        for i, text in enumerate(self.history):
            rx, ry, rw, rh = self._row_rect(i)
            active = i == self.row

            _round_rect(ctx, rx, ry, rw, rh, 11.0)
            if active:
                rgrad = cairo.LinearGradient(rx, ry, rx + rw, ry)
                rgrad.add_color_stop_rgba(0.0, *accent, 0.30)
                rgrad.add_color_stop_rgba(0.6, *accent, 0.16)
                rgrad.add_color_stop_rgba(1.0, *accent, 0.10)
                ctx.set_source(rgrad)
                ctx.fill_preserve()
                ctx.set_source_rgba(*accent_light, 0.62)
                ctx.set_line_width(1.05)
                ctx.stroke()

                # Glowing left indicator bar
                _round_rect(ctx, rx + 2.0, ry + 8.0, 3.2, rh - 16.0, 1.6)
                ctx.set_source_rgba(*accent_light, 0.98)
                ctx.fill()
            else:
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.032)
                ctx.fill_preserve()
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.045)
                ctx.set_line_width(0.8)
                ctx.stroke()

            # Number shortcut badge (1..9, 0 for 10th)
            key_label = str(i + 1) if i < 9 else "0"
            kx, ky, ks = rx + 11.0, ry + (rh - 22.0) / 2.0, 22.0
            _round_rect(ctx, kx, ky, ks, ks, 6.5)
            if active:
                kgrad = cairo.LinearGradient(kx, ky, kx + ks, ky + ks)
                kgrad.add_color_stop_rgb(0.0, *accent_light)
                kgrad.add_color_stop_rgb(1.0, *accent)
                ctx.set_source(kgrad)
                ctx.fill()
                k_rgba = (*accent_ink, 0.98)
            else:
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.075)
                ctx.fill_preserve()
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.12)
                ctx.set_line_width(0.8)
                ctx.stroke()
                k_rgba = (0.64, 0.70, 0.80, 0.92)
            _draw_text(
                ctx,
                key_label,
                kx + ks / 2.0,
                ky + ks / 2.0,
                "Sans Bold 8.8",
                k_rgba,
                align="center",
                valign="center",
            )

            # Copy preview text
            preview = " ".join(text.split())
            text_x = rx + 42.0
            max_w = (rw - 144.0) if active else (rw - 102.0)
            _draw_text(
                ctx,
                preview,
                text_x,
                ry + rh / 2.0,
                "Sans Medium 10" if active else "Sans 10",
                (0.98, 0.99, 1.0, 0.98) if active else (0.81, 0.85, 0.92, 0.88),
                max_width=max_w,
                valign="center",
            )

            if active:
                self._draw_row_actions(ctx, i, total, accent, accent_light)
            else:
                _draw_text(
                    ctx,
                    _meta_tag(text),
                    rx + rw - 12.0,
                    ry + rh / 2.0,
                    "Sans 8",
                    (0.58, 0.64, 0.74, 0.68),
                    align="right",
                    valign="center",
                )

        # Footer hairline + shortcut legend
        fy = cy + ch - FOOTER_H
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.06)
        ctx.set_line_width(1.0)
        ctx.move_to(cx + 14.0, fy)
        ctx.line_to(cx + cw - 14.0, fy)
        ctx.stroke()

        _draw_text(
            ctx,
            "Click / 1-9 paste  ·  Alt+↑↓ reorder  ·  Del delete  ·  Esc close",
            cx + cw / 2.0,
            fy + FOOTER_H / 2.0,
            "Sans 8.2",
            (0.62, 0.68, 0.78, 0.82),
            align="center",
            valign="center",
        )

        return True

    def _draw_row_actions(
        self,
        ctx: cairo.Context,
        index: int,
        total: int,
        accent: tuple[float, float, float],
        accent_light: tuple[float, float, float],
    ) -> None:
        for kind, bx, by, bw, bh in self._action_rects(index):
            enabled = (kind == "up" and index > 0) or (kind == "down" and index < total - 1) or kind == "delete"
            hovered = enabled and self.hover_target == (kind, index)

            _round_rect(ctx, bx, by, bw, bh, 7.0)
            if kind == "delete":
                if hovered:
                    ctx.set_source_rgba(0.94, 0.27, 0.30, 0.48)
                    ctx.fill_preserve()
                    ctx.set_source_rgba(0.99, 0.56, 0.56, 0.90)
                    ctx.set_line_width(1.0)
                    ctx.stroke()
                    glyph_rgba = (1.0, 0.96, 0.96, 1.0)
                else:
                    ctx.set_source_rgba(0.94, 0.27, 0.30, 0.18)
                    ctx.fill_preserve()
                    ctx.set_source_rgba(0.98, 0.45, 0.45, 0.35)
                    ctx.set_line_width(0.85)
                    ctx.stroke()
                    glyph_rgba = (0.99, 0.62, 0.62, 0.95)
            elif not enabled:
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.04)
                ctx.fill()
                glyph_rgba = (0.75, 0.80, 0.88, 0.24)
            elif hovered:
                ctx.set_source_rgba(*accent, 0.45)
                ctx.fill_preserve()
                ctx.set_source_rgba(*accent_light, 0.90)
                ctx.set_line_width(1.0)
                ctx.stroke()
                glyph_rgba = (1.0, 1.0, 1.0, 1.0)
            else:
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.09)
                ctx.fill_preserve()
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.16)
                ctx.set_line_width(0.85)
                ctx.stroke()
                glyph_rgba = (0.92, 0.95, 1.0, 0.92)

            _draw_action_glyph(ctx, kind, bx + bw / 2.0, by + bh / 2.0, glyph_rgba)

    def panel_contains(self, pointer: tuple[int, int]) -> bool:
        if not self.history:
            return False
        x = pointer[0] - self._win_x
        y = pointer[1] - self._win_y
        top = self._card_top()
        return PAD <= x <= PAD + CARD_W and top <= y <= top + self._card_height()

    def history_manage_at(self, pointer: tuple[int, int]) -> bool:
        if not self.history:
            return False
        x = pointer[0] - self._win_x
        y = pointer[1] - self._win_y
        mx, my, mw, mh = self._manage_rect()
        return mx <= x <= mx + mw and my <= y <= my + mh

    def history_row_at(self, pointer: tuple[int, int]) -> int | None:
        if not self.history:
            return None
        x = pointer[0] - self._win_x
        y = pointer[1] - self._win_y
        for i in range(len(self.history)):
            rx, ry, rw, rh = self._row_rect(i)
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                return i
        return None

    def history_action_at(self, pointer: tuple[int, int]) -> tuple[str, int] | None:
        row = self.history_row_at(pointer)
        if row is None or row != self.row:
            return None
        x = pointer[0] - self._win_x
        y = pointer[1] - self._win_y
        for kind, bx, by, bw, bh in self._action_rects(row):
            if bx <= x <= bx + bw and by <= y <= by + bh:
                return (kind, row)
        return None

    def hover_at(self, pointer: tuple[int, int]) -> tuple[str, int] | None:
        if self.history_manage_at(pointer):
            return ("manage", -1)
        return self.history_action_at(pointer)

    def _on_button_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if self.on_click is not None:
            self.on_click(int(event.x_root), int(event.y_root), int(event.button))
        return True


_ACTIVE_CSS_PROVIDER: Gtk.CssProvider | None = None


def _apply_dialog_css(widget: Gtk.Widget, accent: str) -> None:
    global _ACTIVE_CSS_PROVIDER
    ar, ag, ab = hex_rgb(accent)
    ink_hex = _contrast_hex(accent)
    css = f"""
    .cw-dialog {{
        background-color: #11141E;
        color: #F1F5F9;
    }}
    .cw-dialog .dialog-action-box {{
        background-color: #0D1018;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        padding: 10px 14px;
    }}
    .cw-title {{
        font-size: 16px;
        font-weight: 700;
        color: #F8FAFC;
    }}
    .cw-subtitle {{
        font-size: 12px;
        color: #94A3B8;
    }}
    .cw-count-pill {{
        background-color: rgba({ar}, {ag}, {ab}, 0.22);
        border: 1px solid rgba({ar}, {ag}, {ab}, 0.50);
        border-radius: 12px;
        padding: 3px 10px;
        font-size: 11px;
        font-weight: 700;
        color: #E2E8F0;
    }}
    .cw-toolbar {{
        background-color: #171B29;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 8px 12px;
    }}
    .cw-scroll {{
        background-color: #0D1018;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
    }}
    .cw-list {{
        background-color: transparent;
        padding: 6px;
    }}
    .cw-row {{
        background-color: #171B29;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 10px;
        margin: 3px 2px;
        padding: 2px;
    }}
    .cw-row:hover {{
        background-color: #1E2436;
        border-color: rgba({ar}, {ag}, {ab}, 0.45);
    }}
    .cw-row-selected {{
        background-color: rgba({ar}, {ag}, {ab}, 0.16);
        border-color: rgba({ar}, {ag}, {ab}, 0.72);
    }}
    .cw-handle {{
        color: #64748B;
        font-weight: 700;
        padding: 0 4px;
    }}
    .cw-index {{
        background-color: rgba({ar}, {ag}, {ab}, 0.22);
        border: 1px solid rgba({ar}, {ag}, {ab}, 0.45);
        border-radius: 7px;
        color: #F8FAFC;
        font-size: 11px;
        font-weight: 700;
        min-width: 24px;
        min-height: 22px;
        padding: 2px 6px;
    }}
    .cw-preview {{
        color: #F1F5F9;
        font-size: 13px;
    }}
    .cw-meta {{
        color: #64748B;
        font-size: 11px;
    }}
    .cw-btn {{
        background-image: none;
        background-color: #202638;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 8px;
        color: #E2E8F0;
        font-weight: 600;
        padding: 5px 12px;
        box-shadow: none;
    }}
    .cw-btn:hover {{
        background-color: #2B334A;
        border-color: rgba(255, 255, 255, 0.24);
    }}
    .cw-btn:disabled {{
        opacity: 0.35;
    }}
    .cw-icon-btn {{
        background-image: none;
        background-color: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 7px;
        color: #E2E8F0;
        font-weight: 700;
        min-width: 28px;
        min-height: 28px;
        padding: 0 6px;
        box-shadow: none;
    }}
    .cw-icon-btn:hover {{
        background-color: rgba({ar}, {ag}, {ab}, 0.32);
        border-color: rgba({ar}, {ag}, {ab}, 0.78);
        color: #FFFFFF;
    }}
    .cw-icon-btn:disabled {{
        opacity: 0.26;
    }}
    .cw-btn-danger {{
        background-image: none;
        background-color: rgba(239, 68, 68, 0.18);
        border: 1px solid rgba(248, 113, 113, 0.45);
        border-radius: 8px;
        color: #FCA5A5;
        font-weight: 600;
        padding: 5px 12px;
        box-shadow: none;
    }}
    .cw-btn-danger:hover {{
        background-color: rgba(239, 68, 68, 0.42);
        border-color: rgba(252, 165, 165, 0.85);
        color: #FFFFFF;
    }}
    .cw-btn-danger:disabled {{
        opacity: 0.32;
    }}
    .cw-btn-primary {{
        background-image: none;
        background-color: #{accent};
        border: 1px solid rgba(255, 255, 255, 0.20);
        border-radius: 8px;
        color: {ink_hex};
        font-weight: 700;
        padding: 6px 16px;
        box-shadow: none;
    }}
    .cw-btn-primary:hover {{
        background-color: rgba({ar}, {ag}, {ab}, 0.85);
    }}
    .cw-check {{
        color: #E2E8F0;
        font-weight: 600;
    }}
    .cw-empty {{
        color: #64748B;
        font-size: 13px;
    }}
    .cw-scale trough {{
        background-color: #1F2536;
        border-radius: 6px;
        min-height: 8px;
    }}
    .cw-scale highlight {{
        background-color: #{accent};
        border-radius: 6px;
    }}
    .cw-scale slider {{
        background-color: #F8FAFC;
        border: 2px solid #{accent};
        border-radius: 10px;
        min-width: 18px;
        min-height: 18px;
    }}
    """
    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode("utf-8"))
    screen = widget.get_screen()
    if screen is not None:
        if _ACTIVE_CSS_PROVIDER is not None:
            Gtk.StyleContext.remove_provider_for_screen(screen, _ACTIVE_CSS_PROVIDER)
        Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        _ACTIVE_CSS_PROVIDER = provider


def color_dialog(current: str) -> str | None:
    """GTK color chooser dialog returning RRGGBB or None."""
    r, g, b = hex_rgb(current)
    dlg = Gtk.ColorChooserDialog(title="Accent color")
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


def transparency_dialog(current: int, accent: str = "4F7CFF") -> int | None:
    """Modern styled GTK slider dialog from 10% to 100%."""
    dlg = Gtk.Dialog(title="Glass Transparency")
    dlg.set_keep_above(True)
    dlg.get_style_context().add_class("cw-dialog")
    _apply_dialog_css(dlg, accent)

    cancel_btn = dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
    cancel_btn.get_style_context().add_class("cw-btn")
    save_btn = dlg.add_button("Apply", Gtk.ResponseType.OK)
    save_btn.get_style_context().add_class("cw-btn-primary")
    dlg.set_default_size(380, 175)

    box = dlg.get_content_area()
    box.set_spacing(12)
    box.set_border_width(18)

    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    title = Gtk.Label(label="Glass Opacity")
    title.set_xalign(0)
    title.get_style_context().add_class("cw-title")
    val_pill = Gtk.Label(label=f"{max(10, min(100, int(current)))}%")
    val_pill.get_style_context().add_class("cw-count-pill")
    header.pack_start(title, True, True, 0)
    header.pack_end(val_pill, False, False, 0)

    sub = Gtk.Label(label="10% sleek smoked glass  ·  100% solid obsidian")
    sub.set_xalign(0)
    sub.get_style_context().add_class("cw-subtitle")

    scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 1)
    scale.set_draw_value(False)
    scale.set_value(max(10, min(100, int(current))))
    scale.get_style_context().add_class("cw-scale")
    scale.connect("value-changed", lambda s: val_pill.set_text(f"{int(round(s.get_value()))}%"))

    box.pack_start(header, False, False, 0)
    box.pack_start(sub, False, False, 0)
    box.pack_start(scale, False, False, 0)

    dlg.show_all()
    dlg.present()
    res = dlg.run()
    chosen = int(round(scale.get_value())) if res == Gtk.ResponseType.OK else None
    dlg.destroy()
    return chosen


def history_dialog(items: list[str], accent: str = "4F7CFF") -> list[str] | None:
    """Modern dark-glass GTK dialog to reorder, individually delete, or batch-delete saved copies."""
    dlg = Gtk.Dialog(title="Manage Recent Copies")
    dlg.set_keep_above(True)
    dlg.get_style_context().add_class("cw-dialog")
    _apply_dialog_css(dlg, accent)

    cancel_btn = dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
    cancel_btn.get_style_context().add_class("cw-btn")
    save_btn = dlg.add_button("Save changes", Gtk.ResponseType.OK)
    save_btn.get_style_context().add_class("cw-btn-primary")
    dlg.set_default_size(580, 470)

    box = dlg.get_content_area()
    box.set_spacing(12)
    box.set_border_width(16)

    entries: list[tuple[int, str]] = [(idx, text) for idx, text in enumerate(items)]
    selected_uids: set[int] = set()
    syncing_select_all = False

    # Header
    header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    title_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    title_lbl = Gtk.Label(label="Recent Copies")
    title_lbl.set_xalign(0)
    title_lbl.get_style_context().add_class("cw-title")
    subtitle_lbl = Gtk.Label(label="Drag rows or use ↑ / ↓ to reorder. Check multiple rows for batch delete.")
    subtitle_lbl.set_xalign(0)
    subtitle_lbl.get_style_context().add_class("cw-subtitle")
    title_col.pack_start(title_lbl, False, False, 0)
    title_col.pack_start(subtitle_lbl, False, False, 0)

    count_pill = Gtk.Label()
    count_pill.set_valign(Gtk.Align.CENTER)
    count_pill.get_style_context().add_class("cw-count-pill")
    header_box.pack_start(title_col, True, True, 0)
    header_box.pack_end(count_pill, False, False, 0)
    box.pack_start(header_box, False, False, 0)

    # Toolbar
    toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    toolbar.get_style_context().add_class("cw-toolbar")
    select_all_cb = Gtk.CheckButton(label="Select all")
    select_all_cb.get_style_context().add_class("cw-check")

    delete_sel_btn = Gtk.Button(label="Delete selected")
    delete_sel_btn.get_style_context().add_class("cw-btn-danger")

    clear_all_btn = Gtk.Button(label="Clear all")
    clear_all_btn.get_style_context().add_class("cw-btn-danger")

    toolbar.pack_start(select_all_cb, False, False, 0)
    toolbar.pack_end(clear_all_btn, False, False, 0)
    toolbar.pack_end(delete_sel_btn, False, False, 0)
    box.pack_start(toolbar, False, False, 0)

    # Scrolled List
    scrolled = Gtk.ScrolledWindow()
    scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scrolled.set_shadow_type(Gtk.ShadowType.NONE)
    scrolled.set_vexpand(True)
    scrolled.get_style_context().add_class("cw-scroll")

    listbox = Gtk.ListBox()
    listbox.set_selection_mode(Gtk.SelectionMode.NONE)
    listbox.get_style_context().add_class("cw-list")
    placeholder = Gtk.Label(label="No saved copies in history.")
    placeholder.set_margin_top(48)
    placeholder.set_margin_bottom(48)
    placeholder.get_style_context().add_class("cw-empty")
    placeholder.show()
    listbox.set_placeholder(placeholder)
    scrolled.add(listbox)
    box.pack_start(scrolled, True, True, 0)

    drag_targets = [Gtk.TargetEntry.new("CTRLWHEEL_HISTORY_ROW", Gtk.TargetFlags.SAME_APP, 0)]

    def update_toolbar() -> None:
        nonlocal syncing_select_all
        total = len(entries)
        sel_count = len(selected_uids)
        count_pill.set_text(f"{total} / {CAP}")
        delete_sel_btn.set_label(f"Delete selected ({sel_count})" if sel_count else "Delete selected")
        delete_sel_btn.set_sensitive(sel_count > 0)
        clear_all_btn.set_sensitive(total > 0)
        select_all_cb.set_sensitive(total > 0)

        syncing_select_all = True
        try:
            if total == 0 or sel_count == 0:
                select_all_cb.set_inconsistent(False)
                select_all_cb.set_active(False)
            elif sel_count == total:
                select_all_cb.set_inconsistent(False)
                select_all_cb.set_active(True)
            else:
                select_all_cb.set_active(False)
                select_all_cb.set_inconsistent(True)
        finally:
            syncing_select_all = False

    def move_entry(from_idx: int, to_idx: int) -> None:
        n = len(entries)
        if not (0 <= from_idx < n and 0 <= to_idx < n) or from_idx == to_idx:
            return
        entry = entries.pop(from_idx)
        entries.insert(to_idx, entry)
        rebuild()

    def delete_entry(uid: int) -> None:
        entries[:] = [e for e in entries if e[0] != uid]
        selected_uids.discard(uid)
        rebuild()

    def rebuild() -> None:
        for child in listbox.get_children():
            listbox.remove(child)

        total = len(entries)
        for idx, (uid, text) in enumerate(entries):
            row = Gtk.ListBoxRow()
            row.set_activatable(False)
            row.get_style_context().add_class("cw-row")
            if uid in selected_uids:
                row.get_style_context().add_class("cw-row-selected")

            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            row_box.set_border_width(6)

            handle_box = Gtk.EventBox()
            handle_lbl = Gtk.Label(label="⋮⋮")
            handle_lbl.get_style_context().add_class("cw-handle")
            handle_lbl.set_tooltip_text("Drag to reorder")
            handle_box.add(handle_lbl)
            handle_box.drag_source_set(
                Gdk.ModifierType.BUTTON1_MASK,
                drag_targets,
                Gdk.DragAction.MOVE,
            )

            def _on_drag_data_get(_w, _ctx, data, _info, _time, src_idx=idx) -> None:
                data.set_text(str(src_idx), -1)

            handle_box.connect("drag-data-get", _on_drag_data_get)
            row.drag_dest_set(Gtk.DestDefaults.ALL, drag_targets, Gdk.DragAction.MOVE)

            def _on_drag_data_received(_w, _ctx, _x, _y, data, _info, _time, dst_idx=idx) -> None:
                raw = data.get_text()
                if raw is not None and raw.isdigit():
                    move_entry(int(raw), dst_idx)

            row.connect("drag-data-received", _on_drag_data_received)

            cb = Gtk.CheckButton()
            cb.set_active(uid in selected_uids)

            def _on_cb_toggled(btn: Gtk.CheckButton, item_uid=uid, item_row=row) -> None:
                if btn.get_active():
                    selected_uids.add(item_uid)
                    item_row.get_style_context().add_class("cw-row-selected")
                else:
                    selected_uids.discard(item_uid)
                    item_row.get_style_context().remove_class("cw-row-selected")
                update_toolbar()

            cb.connect("toggled", _on_cb_toggled)

            pos_lbl = Gtk.Label(label=str(idx + 1))
            pos_lbl.set_valign(Gtk.Align.CENTER)
            pos_lbl.get_style_context().add_class("cw-index")

            text_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            preview = " ".join(text.split())
            text_lbl = Gtk.Label(label=preview)
            text_lbl.set_xalign(0.0)
            text_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            text_lbl.set_hexpand(True)
            text_lbl.get_style_context().add_class("cw-preview")
            tooltip = text if len(text) <= 500 else text[:500] + "…"
            text_lbl.set_tooltip_text(tooltip)

            lines_n = text.count("\n") + 1
            meta_str = f"{len(text)} chars · {lines_n} {'line' if lines_n == 1 else 'lines'}"
            meta_lbl = Gtk.Label(label=meta_str)
            meta_lbl.set_xalign(0.0)
            meta_lbl.get_style_context().add_class("cw-meta")

            text_col.pack_start(text_lbl, False, False, 0)
            text_col.pack_start(meta_lbl, False, False, 0)

            up_btn = Gtk.Button(label="↑")
            up_btn.set_valign(Gtk.Align.CENTER)
            up_btn.set_tooltip_text("Move up")
            up_btn.set_sensitive(idx > 0)
            up_btn.get_style_context().add_class("cw-icon-btn")
            up_btn.connect("clicked", lambda _b, i=idx: move_entry(i, i - 1))

            down_btn = Gtk.Button(label="↓")
            down_btn.set_valign(Gtk.Align.CENTER)
            down_btn.set_tooltip_text("Move down")
            down_btn.set_sensitive(idx < total - 1)
            down_btn.get_style_context().add_class("cw-icon-btn")
            down_btn.connect("clicked", lambda _b, i=idx: move_entry(i, i + 1))

            del_btn = Gtk.Button(label="×")
            del_btn.set_valign(Gtk.Align.CENTER)
            del_btn.set_tooltip_text("Delete copy")
            del_btn.get_style_context().add_class("cw-icon-btn")
            del_btn.get_style_context().add_class("cw-btn-danger")
            del_btn.connect("clicked", lambda _b, item_uid=uid: delete_entry(item_uid))

            row_box.pack_start(handle_box, False, False, 0)
            row_box.pack_start(cb, False, False, 0)
            row_box.pack_start(pos_lbl, False, False, 0)
            row_box.pack_start(text_col, True, True, 0)
            row_box.pack_end(del_btn, False, False, 0)
            row_box.pack_end(down_btn, False, False, 0)
            row_box.pack_end(up_btn, False, False, 0)

            row.add(row_box)
            listbox.add(row)

        listbox.show_all()
        update_toolbar()

    def on_select_all_toggled(btn: Gtk.CheckButton) -> None:
        if syncing_select_all:
            return
        if btn.get_active():
            selected_uids.update(uid for uid, _ in entries)
        else:
            selected_uids.clear()
        rebuild()

    def on_delete_selected(_btn: Gtk.Button) -> None:
        if not selected_uids:
            return
        entries[:] = [e for e in entries if e[0] not in selected_uids]
        selected_uids.clear()
        rebuild()

    def on_clear_all(_btn: Gtk.Button) -> None:
        entries.clear()
        selected_uids.clear()
        rebuild()

    select_all_cb.connect("toggled", on_select_all_toggled)
    delete_sel_btn.connect("clicked", on_delete_selected)
    clear_all_btn.connect("clicked", on_clear_all)

    rebuild()
    dlg.show_all()
    dlg.present()
    res = dlg.run()
    result = [text for _uid, text in entries] if res == Gtk.ResponseType.OK else None
    dlg.destroy()
    return result
