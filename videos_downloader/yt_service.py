"""Background analysis and download workers built on yt-dlp."""

from __future__ import annotations

import os
import shutil
import threading
from dataclasses import dataclass, field
from pathlib import Path

import yt_dlp
from PySide6.QtCore import QThread, Signal

from .utils import (
    format_bytes,
    format_duration,
    format_selector,
    format_speed,
    friendly_error,
    sanitize_filename,
    strip_ansi,
)


@dataclass
class PlaylistEntry:
    index: int
    title: str
    url: str = ""
    duration: float | None = None
    uploader: str = ""


@dataclass
class Analysis:
    kind: str
    url: str
    title: str
    media_id: str = ""
    uploader: str = ""
    duration: float | None = None
    thumbnail: str = ""
    heights: list[int] = field(default_factory=list)
    entries: list[PlaylistEntry] = field(default_factory=list)


@dataclass
class DownloadSummary:
    saved: int
    failed: list[str]
    folder: str
    cancelled: bool
    total: int


class DownloadCancelled(Exception):
    """Raised inside a yt-dlp hook when the user cancels."""


def find_ffmpeg() -> str | None:
    """Locate ffmpeg from an env var, a bundled Python package, or PATH."""
    configured = os.environ.get("FFMPEG_LOCATION", "").strip()
    if configured and Path(configured).exists():
        return configured
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    return shutil.which("ffmpeg")


class AnalyzeWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, url: str, parent=None) -> None:
        super().__init__(parent)
        self.url = url

    def run(self) -> None:
        options = {
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "skip_download": True,
            "extract_flat": "in_playlist",
            "ignoreerrors": True,
            "socket_timeout": 30,
            "retries": 3,
            "cachedir": False,
        }
        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(self.url, download=False)
            if not info:
                raise RuntimeError("No media was found at that link.")
            self.succeeded.emit(self._normalize(info))
        except Exception as exc:  # noqa: BLE001 - report any yt-dlp failure to the UI
            self.failed.emit(friendly_error(exc))

    def _normalize(self, info: dict) -> Analysis:
        entries_raw = info.get("entries")
        is_playlist = info.get("_type") in {"playlist", "multi_video"} or entries_raw is not None

        if is_playlist:
            raw_entries = list(entries_raw or [])
            entries: list[PlaylistEntry] = []
            for position, entry in enumerate(raw_entries, start=1):
                if not entry:
                    continue
                entry_url = entry.get("webpage_url") or entry.get("url") or ""
                if entry_url and not entry_url.startswith(("http://", "https://")):
                    entry_url = ""
                index = entry.get("playlist_index") or position
                try:
                    index = int(index)
                except (TypeError, ValueError):
                    index = position
                entries.append(
                    PlaylistEntry(
                        index=index,
                        title=(entry.get("title") or f"Video {index}").strip(),
                        url=entry_url,
                        duration=entry.get("duration"),
                        uploader=entry.get("uploader") or entry.get("channel") or "",
                    )
                )
            thumbnail = info.get("thumbnail") or next(
                (
                    entry.get("thumbnail")
                    for entry in raw_entries
                    if entry and entry.get("thumbnail")
                ),
                "",
            )
            return Analysis(
                kind="playlist",
                url=info.get("webpage_url") or self.url,
                title=(info.get("title") or "Playlist").strip(),
                media_id=str(info.get("id") or ""),
                uploader=info.get("uploader") or info.get("channel") or "",
                thumbnail=thumbnail or "",
                entries=entries,
            )

        heights: set[int] = set()
        for fmt in info.get("formats") or []:
            if fmt.get("vcodec") == "none":
                continue
            height = fmt.get("height")
            if height:
                try:
                    heights.add(int(height))
                except (TypeError, ValueError):
                    pass
        if info.get("height"):
            try:
                heights.add(int(info["height"]))
            except (TypeError, ValueError):
                pass

        return Analysis(
            kind="single",
            url=info.get("webpage_url") or self.url,
            title=(info.get("title") or "Video").strip(),
            media_id=str(info.get("id") or ""),
            uploader=info.get("uploader") or info.get("channel") or info.get("creator") or "",
            duration=info.get("duration"),
            thumbnail=info.get("thumbnail") or "",
            heights=sorted(heights, reverse=True),
        )


class _YdlLogger:
    def __init__(self) -> None:
        self.errors: list[str] = []

    def debug(self, message: str) -> None:  # noqa: D401 - yt-dlp interface
        pass

    def warning(self, message: str) -> None:
        pass

    def error(self, message: str) -> None:
        clean = strip_ansi(message).strip()
        if clean:
            self.errors.append(clean)


class DownloadWorker(QThread):
    progress = Signal(int, str, str)
    item_started = Signal(int, int, str)
    summary_ready = Signal(object)
    fatal = Signal(str)

    def __init__(
        self,
        targets: list[PlaylistEntry],
        quality: str,
        save_dir: str,
        playlist_title: str = "",
        playlist_url: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.targets = targets
        self.quality = quality
        self.save_dir = save_dir
        self.playlist_title = playlist_title
        self.playlist_url = playlist_url
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    @property
    def cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def run(self) -> None:
        folder = Path(self.save_dir)
        if self.playlist_title:
            folder = folder / sanitize_filename(self.playlist_title, fallback="Playlist")
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.fatal.emit(f"Cannot create the download folder: {friendly_error(exc)}")
            return

        total = len(self.targets)
        saved = 0
        failed: list[str] = []
        cancelled = False

        for position, target in enumerate(self.targets):
            if self.cancelled:
                cancelled = True
                break
            title = (target.title or f"Video {target.index or position + 1}").strip()
            self.item_started.emit(position + 1, total, title)
            try:
                self._download_one(target, position, total, title, folder)
                saved += 1
                self.progress.emit(
                    int(((position + 1) / max(1, total)) * 100),
                    title,
                    "Saved",
                )
            except DownloadCancelled:
                cancelled = True
                break
            except Exception as exc:  # noqa: BLE001 - keep going with the next item
                failed.append(f"{title}: {friendly_error(exc)}")
                self.progress.emit(
                    int(((position + 1) / max(1, total)) * 100),
                    title,
                    "Failed",
                )

        if self.cancelled:
            cancelled = True
        self.summary_ready.emit(
            DownloadSummary(
                saved=saved,
                failed=failed,
                folder=str(folder),
                cancelled=cancelled,
                total=total,
            )
        )

    def _download_one(
        self,
        target: PlaylistEntry,
        position: int,
        total: int,
        title: str,
        folder: Path,
    ) -> None:
        prefix = f"{target.index:02d} - " if self.playlist_title and target.index else ""
        template = f"{prefix}%(title).150B [%(id)s].%(ext)s"

        attempts: list[tuple[str, dict]] = []
        if target.url:
            attempts.append((target.url, {"noplaylist": True}))
        if self.playlist_url and target.index:
            attempts.append(
                (
                    self.playlist_url,
                    {"playlist_items": str(target.index), "noplaylist": False},
                )
            )
        if not attempts:
            raise RuntimeError("This playlist item has no downloadable link.")

        last_error: Exception | None = None
        for url, extra in attempts:
            if self.cancelled:
                raise DownloadCancelled()
            try:
                self._run_download(url, extra, template, folder, position, total, title)
                return
            except DownloadCancelled:
                raise
            except Exception as exc:  # noqa: BLE001 - try the playlist fallback
                last_error = exc
                if self.cancelled:
                    raise DownloadCancelled() from exc
        if last_error:
            raise last_error
        raise RuntimeError("Download failed.")

    def _run_download(
        self,
        url: str,
        extra: dict,
        template: str,
        folder: Path,
        position: int,
        total: int,
        title: str,
    ) -> None:
        logger = _YdlLogger()

        def progress_hook(data: dict) -> None:
            if self.cancelled:
                raise DownloadCancelled()
            status = data.get("status")
            if status == "downloading":
                downloaded = data.get("downloaded_bytes") or 0
                expected = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
                fraction = (downloaded / expected) if expected else 0
                overall = int(((position + fraction) / max(1, total)) * 100)
                details: list[str] = []
                if expected:
                    details.append(f"{format_bytes(downloaded)} / {format_bytes(expected)}")
                elif downloaded:
                    details.append(format_bytes(downloaded))
                speed = format_speed(data.get("speed"))
                if speed:
                    details.append(speed)
                eta = format_duration(data.get("eta"))
                if eta:
                    details.append(f"{eta} left")
                self.progress.emit(min(99, max(0, overall)), title, " · ".join(details))
            elif status == "finished":
                self.progress.emit(
                    min(99, int(((position + 1) / max(1, total)) * 100)),
                    title,
                    "Processing…",
                )

        def postprocessor_hook(data: dict) -> None:
            if self.cancelled:
                raise DownloadCancelled()
            if data.get("status") != "started":
                return
            name = str(data.get("postprocessor") or "")
            if "Merger" in name:
                message = "Merging video and audio…"
            elif "ExtractAudio" in name:
                message = "Converting audio…"
            else:
                message = "Processing…"
            self.progress.emit(
                min(99, int(((position + 0.95) / max(1, total)) * 100)),
                title,
                message,
            )

        options: dict = {
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "outtmpl": {"default": str(folder / template)},
            "format": format_selector(self.quality),
            "progress_hooks": [progress_hook],
            "postprocessor_hooks": [postprocessor_hook],
            "logger": logger,
            "retries": 5,
            "fragment_retries": 5,
            "concurrent_fragment_downloads": 4,
            "socket_timeout": 30,
            "continuedl": True,
            "overwrites": False,
            "windowsfilenames": os.name == "nt",
            "trim_file_name": 180,
        }
        options.update(extra)

        ffmpeg = find_ffmpeg()
        if ffmpeg:
            options["ffmpeg_location"] = ffmpeg

        if self.quality == "audio":
            options["format"] = "bestaudio/best"
            options["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ]
        else:
            options["merge_output_format"] = "mp4/mkv"

        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.download([url])

        if self.cancelled:
            raise DownloadCancelled()
        if result:
            message = logger.errors[-1] if logger.errors else "Download failed."
            raise RuntimeError(message)
