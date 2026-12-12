"""Sequential download queue with per-item state and pause/resume support."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal

from .yt_service import DownloadWorker, PlaylistEntry

QUEUED = "queued"
DOWNLOADING = "downloading"
PAUSING = "pausing"
PAUSED = "paused"
CANCELLING = "cancelling"
COMPLETED = "completed"
FAILED = "failed"
CANCELLED = "cancelled"

UNFINISHED = {QUEUED, DOWNLOADING, PAUSING, PAUSED, CANCELLING}
FINISHED = {COMPLETED, FAILED, CANCELLED}
ACTIVE = {DOWNLOADING, PAUSING, CANCELLING}


@dataclass
class QueueItem:
    id: str
    target: PlaylistEntry
    quality: str
    save_dir: str
    playlist_title: str = ""
    playlist_url: str = ""
    status: str = QUEUED
    progress: int = 0
    detail: str = "Waiting in queue…"
    error: str = ""
    folder: str = ""
    request: str = ""

    @property
    def title(self) -> str:
        return self.target.title or f"Video {self.target.index}"

    @property
    def is_active(self) -> bool:
        return self.status in ACTIVE


class DownloadQueue(QObject):
    item_added = Signal(object)
    item_updated = Signal(object)
    item_removed = Signal(str)
    counts_changed = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._items: dict[str, QueueItem] = {}
        self._order: list[str] = []
        self._active_id: str | None = None
        self._worker: DownloadWorker | None = None
        self._global_paused = False
        self._shutting_down = False

    def items(self) -> list[QueueItem]:
        return [self._items[item_id] for item_id in self._order if item_id in self._items]

    def counts(self) -> dict[str, int]:
        counts = {
            QUEUED: 0,
            DOWNLOADING: 0,
            PAUSING: 0,
            PAUSED: 0,
            CANCELLING: 0,
            COMPLETED: 0,
            FAILED: 0,
            CANCELLED: 0,
        }
        for item in self._items.values():
            counts[item.status] = counts.get(item.status, 0) + 1
        counts["total"] = len(self._items)
        counts["unfinished"] = sum(
            1 for item in self._items.values() if item.status in UNFINISHED
        )
        counts["finished"] = sum(
            1 for item in self._items.values() if item.status in FINISHED
        )
        return counts

    def is_globally_paused(self) -> bool:
        return self._global_paused

    def has_unfinished(self) -> bool:
        return any(item.status in UNFINISHED for item in self._items.values())

    def enqueue(
        self,
        targets: list[PlaylistEntry],
        quality: str,
        save_dir: str,
        playlist_title: str = "",
        playlist_url: str = "",
    ) -> int:
        keys = {
            self._duplicate_key(item)
            for item in self._items.values()
            if item.status in UNFINISHED
        }
        added = 0
        for target in targets:
            key = self._key(target, quality, save_dir, playlist_title, playlist_url)
            if key in keys:
                continue
            keys.add(key)
            item = QueueItem(
                id=uuid.uuid4().hex,
                target=target,
                quality=quality,
                save_dir=save_dir,
                playlist_title=playlist_title,
                playlist_url=playlist_url,
                status=PAUSED if self._global_paused else QUEUED,
                detail="Queue paused" if self._global_paused else "Waiting in queue…",
            )
            self._items[item.id] = item
            self._order.append(item.id)
            self.item_added.emit(item)
            added += 1
        if added:
            self.counts_changed.emit()
            self._process_next()
        return added

    def _key(
        self,
        target: PlaylistEntry,
        quality: str,
        save_dir: str,
        playlist_title: str,
        playlist_url: str,
    ) -> tuple:
        source = target.url or f"{playlist_url}#{target.index}"
        return (source, quality, save_dir, playlist_title)

    def _duplicate_key(self, item: QueueItem) -> tuple:
        return self._key(
            item.target,
            item.quality,
            item.save_dir,
            item.playlist_title,
            item.playlist_url,
        )

    def _item(self, item_id: str | None) -> QueueItem | None:
        return self._items.get(item_id or "")

    def _process_next(self) -> None:
        if (
            self._worker is not None
            or self._global_paused
            or self._shutting_down
        ):
            return
        item = next(
            (candidate for candidate in self.items() if candidate.status == QUEUED),
            None,
        )
        if item is None:
            return
        self._active_id = item.id
        item.status = DOWNLOADING
        item.request = ""
        item.detail = "Starting download…"
        self.item_updated.emit(item)
        self.counts_changed.emit()

        worker = DownloadWorker(
            targets=[item.target],
            quality=item.quality,
            save_dir=item.save_dir,
            playlist_title=item.playlist_title,
            playlist_url=item.playlist_url,
            parent=self,
        )
        self._worker = worker
        worker.progress.connect(self._on_progress)
        worker.summary_ready.connect(self._on_summary)
        worker.fatal.connect(self._on_fatal)
        worker.finished.connect(self._on_worker_finished)
        worker.start()

    def _on_progress(self, value: int, _title: str, detail: str) -> None:
        item = self._item(self._active_id)
        if item is None:
            return
        item.progress = max(item.progress, max(0, min(100, value)))
        if detail:
            item.detail = detail
        self.item_updated.emit(item)

    def _on_summary(self, summary) -> None:
        item = self._item(self._active_id)
        if item is None:
            return
        if summary.saved:
            item.status = COMPLETED
            item.progress = 100
            item.detail = "Completed"
            item.folder = summary.folder
        elif item.request == "cancel":
            item.status = CANCELLED
            item.detail = "Cancelled"
        elif item.request == "pause" and summary.cancelled:
            item.status = PAUSED
            item.detail = "Paused"
        elif item.request == "resume":
            item.status = QUEUED
            item.detail = "Waiting in queue…"
        elif summary.cancelled:
            item.status = PAUSED
            item.detail = "Paused"
        else:
            item.status = FAILED
            item.detail = "Download failed"
            item.error = summary.failed[0] if summary.failed else "Download failed."
        item.request = ""
        self.item_updated.emit(item)
        self.counts_changed.emit()

    def _on_fatal(self, message: str) -> None:
        item = self._item(self._active_id)
        if item is None:
            return
        item.status = FAILED
        item.detail = "Download failed"
        item.error = message
        self.item_updated.emit(item)
        self.counts_changed.emit()

    def _on_worker_finished(self) -> None:
        worker = self._worker
        self._worker = None
        active_id = self._active_id
        self._active_id = None
        if worker is not None:
            worker.deleteLater()

        item = self._item(active_id)
        if item is not None and item.status in ACTIVE:
            if item.request == "pause":
                item.status = PAUSED
                item.detail = "Paused"
            elif item.request == "resume":
                item.status = QUEUED
                item.detail = "Waiting in queue…"
            elif item.request == "cancel":
                item.status = CANCELLED
                item.detail = "Cancelled"
            else:
                item.status = FAILED
                item.detail = "Download stopped"
                item.error = "The download stopped unexpectedly."
            item.request = ""
            self.item_updated.emit(item)
        self.counts_changed.emit()
        self._process_next()

    def pause_item(self, item_id: str) -> None:
        item = self._items.get(item_id)
        if item is None:
            return
        if item.status == QUEUED:
            item.status = PAUSED
            item.detail = "Paused"
            self.item_updated.emit(item)
            self.counts_changed.emit()
        elif item.status == DOWNLOADING and item.id == self._active_id:
            item.request = "pause"
            item.status = PAUSING
            item.detail = "Pausing…"
            self.item_updated.emit(item)
            self.counts_changed.emit()
            if self._worker is not None:
                self._worker.cancel()

    def resume_item(self, item_id: str) -> None:
        item = self._items.get(item_id)
        if item is None or item.status != PAUSED:
            return
        self._global_paused = False
        item.status = QUEUED
        item.detail = "Waiting in queue…"
        self.item_updated.emit(item)
        self.counts_changed.emit()
        self._process_next()

    def cancel_item(self, item_id: str) -> None:
        item = self._items.get(item_id)
        if item is None:
            return
        if item.status in {QUEUED, PAUSED}:
            item.status = CANCELLED
            item.detail = "Cancelled"
            self.item_updated.emit(item)
            self.counts_changed.emit()
        elif item.status in {DOWNLOADING, PAUSING} and item.id == self._active_id:
            item.request = "cancel"
            item.status = CANCELLING
            item.detail = "Cancelling…"
            self.item_updated.emit(item)
            self.counts_changed.emit()
            if self._worker is not None:
                self._worker.cancel()

    def retry_item(self, item_id: str) -> None:
        item = self._items.get(item_id)
        if item is None or item.status not in {FAILED, CANCELLED}:
            return
        item.status = QUEUED
        item.progress = 0
        item.error = ""
        item.detail = "Waiting in queue…"
        self.item_updated.emit(item)
        self.counts_changed.emit()
        self._process_next()

    def remove_item(self, item_id: str) -> bool:
        item = self._items.get(item_id)
        if item is None or item.id == self._active_id:
            return False
        if item.status in UNFINISHED and item.status not in {QUEUED, PAUSED}:
            return False
        if item.status in {COMPLETED, FAILED, CANCELLED} or item.status in {QUEUED, PAUSED}:
            self._order.remove(item_id)
            self._items.pop(item_id, None)
            self.item_removed.emit(item_id)
            self.counts_changed.emit()
            return True
        return False

    def clear_finished(self) -> None:
        for item in list(self.items()):
            if item.status in FINISHED:
                self._order.remove(item.id)
                self._items.pop(item.id, None)
                self.item_removed.emit(item.id)
        self.counts_changed.emit()

    def pause_all(self) -> None:
        self._global_paused = True
        for item in self.items():
            if item.status == QUEUED:
                item.status = PAUSED
                item.detail = "Paused"
                self.item_updated.emit(item)
            elif item.status == DOWNLOADING:
                self.pause_item(item.id)
        self.counts_changed.emit()

    def resume_all(self) -> None:
        self._global_paused = False
        for item in self.items():
            if item.status == PAUSED:
                item.status = QUEUED
                item.detail = "Waiting in queue…"
                self.item_updated.emit(item)
            elif item.status == PAUSING:
                item.request = "resume"
                item.detail = "Resuming…"
                self.item_updated.emit(item)
        self.counts_changed.emit()
        self._process_next()

    def shutdown(self) -> None:
        self._shutting_down = True
        self._global_paused = True
        if self._worker is not None and self._active_id:
            item = self._item(self._active_id)
            if item is not None:
                item.request = "cancel"
            self._worker.cancel()

    def wait_for_stop(self, timeout_ms: int = 6000) -> bool:
        if self._worker is None:
            return True
        return self._worker.wait(timeout_ms)
