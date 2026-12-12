"""Pure helper functions shared by the UI and the download service."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

_INVALID_FILENAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_MULTIPLE_SPACES = re.compile(r"\s+")
_ANSI = re.compile(r"\x1b\[[0-9;]*m")

_WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

PLAYLIST_HEIGHTS = [2160, 1440, 1080, 720, 480, 360]


@dataclass(frozen=True)
class QualityOption:
    label: str
    value: str


def normalize_url(raw: str) -> str | None:
    """Turn pasted text into a usable http(s) URL, or return None."""
    value = (raw or "").strip().strip("<>\"'")
    if not value:
        return None
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", value):
        value = f"https://{value}"
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    if "." not in parsed.netloc and parsed.hostname not in {"localhost"}:
        return None
    return value


def sanitize_filename(name: str, fallback: str = "Playlist", max_length: int = 120) -> str:
    """Make a cross-platform-safe file or folder name."""
    cleaned = _INVALID_FILENAME.sub("_", name or "")
    cleaned = _MULTIPLE_SPACES.sub(" ", cleaned).strip(" .")
    if not cleaned:
        cleaned = fallback
    if cleaned.split(".")[0].upper() in _WINDOWS_RESERVED:
        cleaned = f"_{cleaned}"
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rstrip(" .")
    return cleaned or fallback


def format_duration(seconds: float | int | None) -> str:
    if seconds is None:
        return ""
    try:
        total = max(0, int(seconds))
    except (TypeError, ValueError):
        return ""
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_bytes(size: float | int | None) -> str:
    if not size:
        return ""
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return ""


def format_speed(speed: float | int | None) -> str:
    text = format_bytes(speed)
    return f"{text}/s" if text else ""


def format_count(count: int | None) -> str:
    if not count:
        return ""
    value = float(count)
    for suffix in ("", "K", "M", "B"):
        if value < 1000 or suffix == "B":
            return f"{value:.1f}{suffix}".replace(".0", "")
        value /= 1000
    return ""


def single_quality_options(heights: list[int]) -> list[QualityOption]:
    options = [QualityOption("Best available", "best")]
    seen: set[int] = set()
    for height in sorted({int(h) for h in heights if h}, reverse=True):
        if height in seen:
            continue
        seen.add(height)
        options.append(QualityOption(f"{height}p", str(height)))
    options.append(QualityOption("Audio · MP3", "audio"))
    return options


def playlist_quality_options() -> list[QualityOption]:
    options = [QualityOption("Best", "best")]
    options.extend(QualityOption(f"{height}p", str(height)) for height in PLAYLIST_HEIGHTS)
    options.append(QualityOption("Audio · MP3", "audio"))
    return options


def format_selector(quality: str) -> str:
    """Build a yt-dlp format expression for a quality value."""
    if quality == "audio":
        return "bestaudio/best"
    if quality == "best" or not quality:
        return "bv*+ba/b"
    try:
        height = int(quality)
    except (TypeError, ValueError):
        return "bv*+ba/b"
    return f"bv*[height<={height}]+ba/b[height<={height}]"


def quality_from_options(options: list[QualityOption], value: str) -> str:
    values = {option.value for option in options}
    return value if value in values else options[0].value if options else "best"


def quality_name(value: str) -> str:
    if value == "audio":
        return "MP3"
    if not value or value == "best":
        return "Best"
    try:
        return f"{int(value)}p"
    except (TypeError, ValueError):
        return value


def strip_ansi(text: str) -> str:
    return _ANSI.sub("", text or "")


def friendly_error(error: object) -> str:
    """Turn library/OS errors into a readable one-liner."""
    text = strip_ansi(str(error or "")).strip()
    text = re.sub(r"^ERROR:\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)
    if len(text) > 260:
        text = text[:257].rstrip() + "…"
    return text or "Something went wrong."


def reveal_target(path: str | Path) -> Path:
    """Return the folder that should be opened for a finished download."""
    candidate = Path(path)
    return candidate if candidate.is_dir() else candidate.parent
