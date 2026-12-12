"""Q Download queue sidebar widgets."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .download_queue import (
    CANCELLED,
    CANCELLING,
    COMPLETED,
    DOWNLOADING,
    FAILED,
    PAUSED,
    PAUSING,
    QUEUED,
    DownloadQueue,
    QueueItem,
)
from .utils import quality_name
from .widgets import Card, ElidedLabel


STATUS_LABELS = {
    QUEUED: "Queued",
    DOWNLOADING: "Downloading",
    PAUSING: "Pausing",
    PAUSED: "Paused",
    CANCELLING: "Cancelling",
    COMPLETED: "Completed",
    FAILED: "Failed",
    CANCELLED: "Cancelled",
}

STATUS_COLORS = {
    QUEUED: "#8B94A9",
    DOWNLOADING: "#A997FF",
    PAUSING: "#FFB454",
    PAUSED: "#FFB454",
    CANCELLING: "#FF8E9D",
    COMPLETED: "#21D4B4",
    FAILED: "#FF5D73",
    CANCELLED: "#8B94A9",
}


class QueueRow(QFrame):
    pause_requested = Signal(str)
    resume_requested = Signal(str)
    cancel_requested = Signal(str)
    retry_requested = Signal(str)
    remove_requested = Signal(str)
    open_requested = Signal(str)

    def __init__(self, item: QueueItem, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.item_id = item.id
        self._item = item
        self.setObjectName("QueueRow")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(6)
        self._title = ElidedLabel("")
        self._title.setObjectName("QueueTitle")
        self._percent = QLabel("0%")
        self._percent.setObjectName("QueuePercent")
        top.addWidget(self._title, 1)
        top.addWidget(self._percent)
        layout.addLayout(top)

        info = QHBoxLayout()
        info.setSpacing(6)
        self._status = QLabel("Queued")
        self._status.setObjectName("QueueStatus")
        self._detail = ElidedLabel("")
        self._detail.setObjectName("QueueMeta")
        info.addWidget(self._status)
        info.addWidget(self._detail, 1)
        layout.addLayout(info)

        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(False)
        layout.addWidget(self._bar)

        actions = QHBoxLayout()
        actions.setSpacing(5)
        self._action_button = QPushButton("Pause")
        self._action_button.setObjectName("QueueAction")
        self._action_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._action_button.clicked.connect(self._on_action)
        self._open_button = QPushButton("Open")
        self._open_button.setObjectName("QueueAction")
        self._open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_button.clicked.connect(lambda: self.open_requested.emit(self.item_id))
        self._remove_button = QPushButton("Remove")
        self._remove_button.setObjectName("QueueAction")
        self._remove_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._remove_button.clicked.connect(self._on_remove)
        actions.addWidget(self._action_button)
        actions.addWidget(self._open_button)
        actions.addStretch(1)
        actions.addWidget(self._remove_button)
        layout.addLayout(actions)

        self.update_item(item)

    def update_item(self, item: QueueItem) -> None:
        self._item = item
        prefix = f"{item.target.index:02d} · " if item.playlist_title and item.target.index else ""
        self._title.setText(f"{prefix}{item.title}")
        self._title.setToolTip(f"{prefix}{item.title}")
        self._percent.setText(f"{item.progress}%")
        self._bar.setValue(item.progress)
        status_label = STATUS_LABELS.get(item.status, item.status.title())
        self._status.setText(status_label)
        color = STATUS_COLORS.get(item.status, "#8B94A9")
        self._status.setStyleSheet(
            f"color: {color}; font-size: 10px; font-weight: 700;"
        )
        detail = item.error if item.status == FAILED and item.error else item.detail
        quality = quality_name(item.quality)
        detail_text = f"{quality} · {detail}" if detail else quality
        self._detail.setText(detail_text)
        self._detail.setToolTip(detail_text)

        self._action_button.setVisible(True)
        self._action_button.setEnabled(True)
        if item.status in {QUEUED, DOWNLOADING}:
            self._action_button.setText("Pause")
        elif item.status == PAUSED:
            self._action_button.setText("Resume")
        elif item.status in {FAILED, CANCELLED}:
            self._action_button.setText("Retry")
        elif item.status == PAUSING:
            self._action_button.setText("Pausing…")
            self._action_button.setEnabled(False)
        elif item.status == CANCELLING:
            self._action_button.setText("Cancelling…")
            self._action_button.setEnabled(False)
        elif item.status == COMPLETED:
            self._action_button.setVisible(False)

        self._open_button.setVisible(bool(item.folder) and item.status == COMPLETED)
        self._remove_button.setEnabled(True)
        if item.status == CANCELLING:
            self._remove_button.setText("Cancelling…")
            self._remove_button.setEnabled(False)
        elif item.status in {DOWNLOADING, PAUSING}:
            self._remove_button.setText("Cancel")
        else:
            self._remove_button.setText("Remove")

    def _on_action(self) -> None:
        status = self._item.status
        if status in {QUEUED, DOWNLOADING}:
            self.pause_requested.emit(self.item_id)
        elif status == PAUSED:
            self.resume_requested.emit(self.item_id)
        elif status in {FAILED, CANCELLED}:
            self.retry_requested.emit(self.item_id)

    def _on_remove(self) -> None:
        if self._item.status in {DOWNLOADING, PAUSING, CANCELLING}:
            self.cancel_requested.emit(self.item_id)
        else:
            self.remove_requested.emit(self.item_id)


class QueuePanel(Card):
    open_folder_requested = Signal(str)

    def __init__(self, queue: DownloadQueue, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._queue = queue
        self._rows: dict[str, QueueRow] = {}
        self.setFixedWidth(300)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(7)

        header = QHBoxLayout()
        header.setSpacing(7)
        title = QLabel("Q Download")
        title.setObjectName("SectionTitle")
        self._badge = QLabel("0")
        self._badge.setObjectName("BadgeViolet")
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(title)
        header.addWidget(self._badge)
        header.addStretch(1)
        layout.addLayout(header)

        self._summary = QLabel("Queue is empty")
        self._summary.setObjectName("TinyMuted")
        layout.addWidget(self._summary)

        controls = QHBoxLayout()
        controls.setSpacing(5)
        self._pause_all = QPushButton("Pause all")
        self._pause_all.setObjectName("QueueAction")
        self._pause_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pause_all.clicked.connect(self._queue.pause_all)
        self._resume_all = QPushButton("Resume")
        self._resume_all.setObjectName("QueueAction")
        self._resume_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self._resume_all.clicked.connect(self._queue.resume_all)
        self._clear_done = QPushButton("Clear")
        self._clear_done.setObjectName("QueueAction")
        self._clear_done.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_done.clicked.connect(self._queue.clear_finished)
        controls.addWidget(self._pause_all)
        controls.addWidget(self._resume_all)
        controls.addWidget(self._clear_done)
        controls.addStretch(1)
        layout.addLayout(controls)

        self._stack = QStackedWidget()
        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.setContentsMargins(12, 12, 12, 12)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_label = QLabel("Queue is empty\nDownloads you start will appear here.")
        empty_label.setObjectName("Muted")
        empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_label.setWordWrap(True)
        empty_layout.addWidget(empty_label)
        self._stack.addWidget(empty)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        self._rows_layout = QVBoxLayout(container)
        self._rows_layout.setContentsMargins(0, 0, 3, 0)
        self._rows_layout.setSpacing(5)
        self._rows_layout.addStretch(1)
        self._scroll.setWidget(container)
        self._stack.addWidget(self._scroll)
        self._stack.setCurrentIndex(0)
        layout.addWidget(self._stack, 1)

        queue.item_added.connect(self._on_item_added)
        queue.item_updated.connect(self._on_item_updated)
        queue.item_removed.connect(self._on_item_removed)
        queue.counts_changed.connect(self._update_counts)
        self._update_counts()

    def _on_item_added(self, item: QueueItem) -> None:
        row = QueueRow(item)
        row.pause_requested.connect(self._queue.pause_item)
        row.resume_requested.connect(self._queue.resume_item)
        row.cancel_requested.connect(self._queue.cancel_item)
        row.retry_requested.connect(self._queue.retry_item)
        row.remove_requested.connect(self._queue.remove_item)
        row.open_requested.connect(self.open_folder_requested)
        self._rows[item.id] = row
        self._rows_layout.insertWidget(self._rows_layout.count() - 1, row)
        self._stack.setCurrentIndex(1)

    def _on_item_updated(self, item: QueueItem) -> None:
        row = self._rows.get(item.id)
        if row is not None:
            row.update_item(item)

    def _on_item_removed(self, item_id: str) -> None:
        row = self._rows.pop(item_id, None)
        if row is not None:
            self._rows_layout.removeWidget(row)
            row.setParent(None)
            row.deleteLater()
        if not self._rows:
            self._stack.setCurrentIndex(0)

    def _update_counts(self) -> None:
        counts = self._queue.counts()
        active = counts[DOWNLOADING] + counts[PAUSING] + counts[CANCELLING]
        parts: list[str] = []
        if active:
            parts.append(f"{active} active")
        if counts[QUEUED]:
            parts.append(f"{counts[QUEUED]} queued")
        if counts[PAUSED]:
            parts.append(f"{counts[PAUSED]} paused")
        if not parts and counts["total"]:
            parts.append(f"{counts['finished']} finished")
        self._summary.setText(" · ".join(parts) if parts else "Queue is empty")
        self._badge.setText(str(counts["unfinished"]))
        self._pause_all.setEnabled(
            bool(counts[QUEUED] or counts[DOWNLOADING])
        )
        self._resume_all.setEnabled(bool(counts[PAUSED]))
        self._clear_done.setEnabled(bool(counts["finished"]))
