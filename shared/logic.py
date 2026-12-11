"""Sections, the last 10 copies, and the saved highlight color. No network."""

from __future__ import annotations

from collections.abc import Iterable
import json
import math
import os
import re
import sys
from pathlib import Path

CAP = 10
DISK_ALPHA = 26  # 90% transparent


def settings_dir() -> Path:
    if sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / "CtrlWheel"
    else:
        path = Path.home() / ".config" / "CtrlWheel"
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_settings() -> dict:
    path = settings_dir() / "settings.json"
    minimum_opacity = 1 if sys.platform == "darwin" else 10
    data = {
        "on": True,
        "holdMs": 300,
        "recent": True,
        "accent": "4F7CFF",
        "opacity": minimum_opacity,
    }
    try:
        if path.exists():
            stored = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                data.update(stored)
    except (OSError, json.JSONDecodeError):
        pass
    data["holdMs"] = min(1500, max(150, int(data.get("holdMs") or 300)))
    accent = str(data.get("accent") or "4F7CFF").strip().lstrip("#")
    data["accent"] = accent.upper() if re.fullmatch(r"[0-9A-Fa-f]{6}", accent) else "4F7CFF"
    try:
        opacity = int(data.get("opacity", minimum_opacity))
    except (TypeError, ValueError):
        opacity = minimum_opacity
    data["opacity"] = min(100, max(minimum_opacity, opacity))
    return data


def save_settings(data: dict) -> None:
    path = settings_dir() / "settings.json"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def autostart_path() -> Path:
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return config_home / "autostart" / "ctrlwheel.desktop"


def _desktop_quote(arg: str) -> str:
    if not arg or any(ch in arg for ch in ' \t\n"\'\\><~|&;$*?#()`'):
        escaped = (
            arg.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("`", "\\`")
            .replace("$", "\\$")
        )
        return f'"{escaped}"'
    return arg


def desktop_exec(args: Iterable[str]) -> str:
    return " ".join(_desktop_quote(str(a)) for a in args)


def autostart_enabled() -> bool:
    path = autostart_path()
    if not path.is_file():
        return False
    try:
        for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            k = key.strip().lower()
            v = val.strip().lower()
            if k == "hidden" and v == "true":
                return False
            if k == "x-gnome-autostart-enabled" and v == "false":
                return False
        return True
    except OSError:
        return False


def set_autostart(enabled: bool, exec_cmd: str, icon: str = "ctrlwheel") -> bool:
    path = autostart_path()
    if not enabled:
        try:
            path.unlink(missing_ok=True)
            return True
        except OSError:
            return False

    content = "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.0",
        "Name=CtrlWheel",
        "Comment=Floating dark-glass Recent Copies picker for Ctrl+V",
        f"Exec={exec_cmd}",
        f"Icon={icon}",
        "Terminal=false",
        "Categories=Utility;",
        "StartupNotify=false",
        "X-GNOME-Autostart-enabled=true",
        "X-GNOME-Autostart-Delay=2",
        "",
    ])
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return True
    except OSError:
        return False


def repair_autostart(exec_cmd: str, icon: str = "ctrlwheel") -> bool:
    """If autostart is already enabled, keep its Exec/Icon pointing at this copy."""
    if not autostart_enabled():
        return False
    path = autostart_path()
    try:
        current = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    if f"Exec={exec_cmd}\n" in current and f"Icon={icon}\n" in current:
        return False
    return set_autostart(True, exec_cmd, icon)


class History:
    def __init__(self) -> None:
        self.items: list[str] = []

    def note(self, text: str) -> None:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if not text.strip() or len(text) > 200_000:
            if len(text) > 200_000:
                text = text[:200_000]
            elif not text.strip():
                return
        if text in self.items:
            self.items.remove(text)
        self.items.insert(0, text)
        del self.items[CAP:]

    def remove_at(self, index: int) -> bool:
        if 0 <= index < len(self.items):
            del self.items[index]
            return True
        return False

    def remove_indices(self, indices: Iterable[int]) -> int:
        valid = sorted({i for i in indices if 0 <= i < len(self.items)}, reverse=True)
        for i in valid:
            del self.items[i]
        return len(valid)

    def clear(self) -> int:
        count = len(self.items)
        self.items.clear()
        return count

    def move(self, from_index: int, to_index: int) -> bool:
        n = len(self.items)
        if not (0 <= from_index < n and 0 <= to_index < n) or from_index == to_index:
            return False
        item = self.items.pop(from_index)
        self.items.insert(to_index, item)
        return True

    def replace(self, items: Iterable[str]) -> None:
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw in items:
            text = str(raw).replace("\r\n", "\n").replace("\r", "\n")
            if not text.strip():
                continue
            if len(text) > 200_000:
                text = text[:200_000]
            if text not in seen:
                seen.add(text)
                cleaned.append(text)
                if len(cleaned) >= CAP:
                    break
        self.items = cleaned


_BULLET = re.compile(r"^\s*(?:[-*•·–—▪◦○●]|\d{1,3}[.)]|[a-zA-Z][.)])\s+")


def list_items(text: str) -> list[str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return [item for item in (_BULLET.sub("", line).strip() for line in lines) if item]


def as_list(text: str) -> str:
    return "\n".join("• " + item for item in list_items(text))


def parse_table(text: str) -> list[list[str]] | None:
    lines = [line for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n") if line.strip()]
    if len(lines) < 2:
        return None
    if all("\t" in line for line in lines):
        rows = [line.split("\t") for line in lines]
    elif all(line.count(",") >= 1 for line in lines) and not any("\t" in line for line in lines):
        rows = [line.split(",") for line in lines]
    else:
        split = [re.split(r"\s{2,}", line.strip()) for line in lines]
        if any(len(row) < 2 for row in split):
            return None
        rows = split
    width = len(rows[0])
    if width < 2 or any(len(row) != width for row in rows):
        return None
    return rows


def as_table(rows: list[list[str]]) -> str:
    return "\n".join("\t".join(cell.strip() for cell in row) for row in rows)


def sections_for(text: str, settings: dict, history: History) -> list[tuple[str, str, str]]:
    """Only Recent copies section is active."""
    if history.items:
        return [("history", "Recent", history.items[0])]
    return []


def section_at(dx: float, dy: float, count: int, inner: float = 50) -> int:
    """dy is positive downward. -1 is the centre, which pastes nothing."""
    if count <= 0 or math.hypot(dx, dy) < inner * 0.6:
        return -1
    span = 360.0 / count
    angle = (math.degrees(math.atan2(dy, dx)) + 90) % 360
    return int((angle + span / 2) % 360 / span) % count


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.strip().lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def hsv_to_rgb(h: float, s: float, v: float) -> tuple[int, int, int]:
    h = h % 1
    s = min(1.0, max(0.0, s))
    v = min(1.0, max(0.0, v))
    c = v * s
    x = c * (1 - abs((h * 6) % 2 - 1))
    m = v - c
    i = int(h * 6) % 6
    r, g, b = ((c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x))[i]
    return round((r + m) * 255), round((g + m) * 255), round((b + m) * 255)


def rgb_to_hsv(r: int, g: int, b: int) -> tuple[float, float, float]:
    rf, gf, bf = r / 255, g / 255, b / 255
    hi = max(rf, gf, bf)
    lo = min(rf, gf, bf)
    d = hi - lo
    if d < 1e-6:
        h = 0.0
    elif hi == rf:
        h = ((gf - bf) / d) % 6
    elif hi == gf:
        h = (bf - rf) / d + 2
    else:
        h = (rf - gf) / d + 4
    h /= 6
    if h < 0:
        h += 1
    sat = 0 if hi <= 0 else d / hi
    return h, sat, hi
