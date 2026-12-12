"""Reusable widgets for the Videos Downloader BT2 interface."""

from __future__ import annotations

from typing import Iterable

from PySide6.QtCore import QPointF, QRectF, QSignalBlocker, Qt, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
    QPolygonF,
)
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .config import DEVELOPER_NAME, DEVELOPER_PHONE, resource_path
from .utils import QualityOption, format_duration


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None, hero: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("HeroCard" if hero else "Card")


class Badge(QLabel):
    def __init__(self, text: str, violet: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setObjectName("BadgeViolet" if violet else "Badge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)


class LogoMark(QLabel):
    def __init__(self, size: int = 42, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        path = resource_path("assets", "logo.svg")
        renderer = QSvgRenderer(str(path), self)
        if renderer.isValid():
            scale = 2
            pixmap = QPixmap(size * scale, size * scale)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            renderer.render(painter)
            painter.end()
            pixmap.setDevicePixelRatio(float(scale))
            self.setPixmap(pixmap)
        else:
            self.setText("▶")
            self.setStyleSheet("font-size: 26px; color: #7C5CFF;")


class Thumbnail(QLabel):
    """A rounded, remotely-loaded thumbnail with a graceful placeholder."""

    def __init__(self, width: int = 220, height: int = 124, radius: int = 12, parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(width, height)
        self._radius = radius
        self._pixmap = QPixmap()
        self._manager = QNetworkAccessManager(self)
        self._reply: QNetworkReply | None = None

    def load(self, url: str) -> None:
        self._pixmap = QPixmap()
        self.update()
        if not url:
            return
        request = QNetworkRequest(QUrl(url))
        request.setHeader(
            QNetworkRequest.KnownHeaders.UserAgentHeader,
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        )
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy,
        )
        reply = self._manager.get(request)
        self._reply = reply
        reply.finished.connect(lambda: self._on_finished(reply))

    def _on_finished(self, reply: QNetworkReply) -> None:
        try:
            if reply.error() == QNetworkReply.NetworkError.NoError:
                pixmap = QPixmap()
                if pixmap.loadFromData(reply.readAll()):
                    self._pixmap = pixmap
                    self.update()
        finally:
            reply.deleteLater()
            if self._reply is reply:
                self._reply = None

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), self._radius, self._radius)
        painter.setClipPath(path)

        if not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)
        else:
            gradient = QLinearGradient(0, 0, self.width(), self.height())
            gradient.setColorAt(0.0, QColor("#20263A"))
            gradient.setColorAt(1.0, QColor("#121622"))
            painter.fillRect(self.rect(), gradient)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 38))
            center_x, center_y = self.width() / 2, self.height() / 2
            size = min(self.width(), self.height()) * 0.18
            triangle = QPolygonF(
                [
                    QPointF(center_x - size * 0.45, center_y - size),
                    QPointF(center_x - size * 0.45, center_y + size),
                    QPointF(center_x + size, center_y),
                ]
            )
            painter.drawPolygon(triangle)
        painter.end()


class QualitySelector(QWidget):
    changed = Signal(str)

    def __init__(self, columns: int = 4, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._columns = columns
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setHorizontalSpacing(8 if columns else 6)
        self._layout.setVerticalSpacing(8)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._values: dict[QPushButton, str] = {}
        self._value = "best"

    def set_options(self, options: list[QualityOption], selected: str = "best") -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
        self._group.deleteLater()
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._values.clear()

        for index, option in enumerate(options):
            button = QPushButton(option.label)
            button.setCheckable(True)
            button.setProperty("qualityPill", True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.toggled.connect(self._on_toggled)
            self._group.addButton(button)
            self._values[button] = option.value
            if self._columns:
                row, column = divmod(index, self._columns)
            else:
                row, column = 0, index
            self._layout.addWidget(button, row, column)

        values = {option.value for option in options}
        target = selected if selected in values else (options[0].value if options else "best")
        for button, value in self._values.items():
            if value == target:
                blocker = QSignalBlocker(button)
                button.setChecked(True)
                del blocker
                break
        self._value = target

    def _on_toggled(self, checked: bool) -> None:
        if not checked:
            return
        button = self.sender()
        if isinstance(button, QPushButton):
            self._value = self._values.get(button, "best")
            self.changed.emit(self._value)

    def value(self) -> str:
        return self._value


class ElidedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._full_text = text
        self.setToolTip(text)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._apply_elide()

    def setText(self, text: str) -> None:  # noqa: N802 - Qt naming
        self._full_text = text
        self.setToolTip(text)
        self._apply_elide()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        self._apply_elide()

    def _apply_elide(self) -> None:
        width = max(10, self.contentsRect().width())
        metrics = QFontMetrics(self.font())
        super().setText(
            metrics.elidedText(self._full_text, Qt.TextElideMode.ElideRight, width)
        )


class PlaylistRow(QFrame):
    selection_changed = Signal()

    def __init__(self, entry, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.entry = entry
        self.setObjectName("PlaylistRow")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        index = getattr(entry, "index", 0)
        title = getattr(entry, "title", "") or f"Video {index}"
        duration = format_duration(getattr(entry, "duration", None))
        uploader = getattr(entry, "uploader", "") or ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(10)

        self.checkbox = QCheckBox()
        self.checkbox.setChecked(True)
        self.checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
        self.checkbox.toggled.connect(lambda _checked: self.selection_changed.emit())
        layout.addWidget(self.checkbox)

        badge = QLabel(f"{index:02d}" if index else "•")
        badge.setObjectName("IndexBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setMinimumWidth(32)
        layout.addWidget(badge)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(2)
        title_label = ElidedLabel(title)
        title_label.setObjectName("RowTitle")
        meta = " · ".join(part for part in (uploader, duration) if part)
        meta_label = ElidedLabel(meta or "Ready to download")
        meta_label.setObjectName("TinyMuted")
        text_column.addWidget(title_label)
        text_column.addWidget(meta_label)
        layout.addLayout(text_column, 1)

        if duration:
            duration_label = QLabel(duration)
            duration_label.setObjectName("TinyMuted")
            layout.addWidget(duration_label)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.MouseButton.LeftButton:
            self.checkbox.toggle()
        super().mouseReleaseEvent(event)

    def is_checked(self) -> bool:
        return self.checkbox.isChecked()

    def set_checked(self, checked: bool, emit: bool = False) -> None:
        if emit:
            self.checkbox.setChecked(checked)
        else:
            blocker = QSignalBlocker(self.checkbox)
            self.checkbox.setChecked(checked)
            del blocker


class PlaylistList(QWidget):
    selection_changed = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        container.setObjectName("PlaylistContainer")
        self._rows_layout = QVBoxLayout(container)
        self._rows_layout.setContentsMargins(2, 2, 7, 2)
        self._rows_layout.setSpacing(6)
        self._rows_layout.addStretch(1)
        self._scroll.setWidget(container)
        outer.addWidget(self._scroll)
        self._rows: list[PlaylistRow] = []

    def set_entries(self, entries: Iterable) -> None:
        for row in self._rows:
            self._rows_layout.removeWidget(row)
            row.setParent(None)
            row.deleteLater()
        self._rows.clear()

        for entry in entries:
            row = PlaylistRow(entry)
            row.selection_changed.connect(self._emit_count)
            self._rows_layout.insertWidget(self._rows_layout.count() - 1, row)
            self._rows.append(row)
        self._scroll.verticalScrollBar().setValue(0)
        self._emit_count()

    def _emit_count(self) -> None:
        self.selection_changed.emit(self.selected_count())

    def select_all(self) -> None:
        for row in self._rows:
            row.set_checked(True, emit=False)
        self._emit_count()

    def clear_all(self) -> None:
        for row in self._rows:
            row.set_checked(False, emit=False)
        self._emit_count()

    def selected_count(self) -> int:
        return sum(1 for row in self._rows if row.is_checked())

    def total_count(self) -> int:
        return len(self._rows)

    def selected_entries(self) -> list:
        return [row.entry for row in self._rows if row.is_checked()]


class ProgressPanel(Card):
    cancel_requested = Signal()
    open_folder_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._folder = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(8)
        self._title = QLabel("Downloading…")
        self._title.setObjectName("SectionTitle")
        self._percent = QLabel("0%")
        self._percent.setObjectName("Muted")
        top.addWidget(self._title)
        top.addStretch(1)
        top.addWidget(self._percent)
        layout.addLayout(top)

        self._item = ElidedLabel("Preparing…")
        self._item.setObjectName("MediaMeta")
        layout.addWidget(self._item)

        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(False)
        layout.addWidget(self._bar)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self._detail = QLabel("")
        self._detail.setObjectName("TinyMuted")
        self._detail.setWordWrap(True)
        bottom.addWidget(self._detail, 1)
        self._open_button = QPushButton("Open folder")
        self._open_button.setObjectName("OpenButton")
        self._open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_button.clicked.connect(
            lambda: self.open_folder_requested.emit(self._folder) if self._folder else None
        )
        self._open_button.hide()
        self._cancel_button = QPushButton("Cancel")
        self._cancel_button.setObjectName("DangerButton")
        self._cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_button.clicked.connect(lambda: self.cancel_requested.emit())
        bottom.addWidget(self._open_button)
        bottom.addWidget(self._cancel_button)
        layout.addLayout(bottom)
        self.hide()

    def start(self, title: str) -> None:
        self._folder = ""
        self.setToolTip("")
        self._title.setText("Downloading…")
        self._item.setText(title)
        self._detail.setText("Preparing download…")
        self._percent.setText("0%")
        self._bar.setValue(0)
        self._open_button.hide()
        self._cancel_button.show()
        self._cancel_button.setEnabled(True)
        self._cancel_button.setText("Cancel")
        self.show()

    def update_progress(self, value: int, title: str, detail: str) -> None:
        value = max(0, min(100, value))
        self._bar.setValue(value)
        self._percent.setText(f"{value}%")
        self._item.setText(title)
        if detail:
            self._detail.setText(detail)

    def set_cancelling(self) -> None:
        self._cancel_button.setEnabled(False)
        self._cancel_button.setText("Cancelling…")
        self._detail.setText("Stopping the current download…")

    def finish(self, summary) -> None:
        self._folder = summary.folder
        self._cancel_button.hide()
        self._open_button.show()
        if summary.cancelled:
            self._title.setText("Download cancelled")
            self._detail.setText(f"{summary.saved} of {summary.total} saved")
            self._bar.setValue(int(self._bar.value()))
        elif summary.failed and not summary.saved:
            self._title.setText("Download failed")
            self._detail.setText(summary.failed[0])
            self.setToolTip("\n".join(summary.failed))
        elif summary.failed:
            self._title.setText("Finished with warnings")
            self._detail.setText(
                f"{summary.saved} saved · {len(summary.failed)} failed"
            )
            self.setToolTip("\n".join(summary.failed))
            self._bar.setValue(100)
            self._percent.setText("100%")
        else:
            self._title.setText("Download complete")
            self._detail.setText(f"{summary.saved} file(s) saved")
            self._bar.setValue(100)
            self._percent.setText("100%")

    def fail(self, message: str) -> None:
        self._title.setText("Download failed")
        self._item.setText("")
        self._detail.setText(message)
        self._cancel_button.hide()
        self._open_button.hide()
        self.show()


class EmptyState(Card):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 26, 26, 26)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel("⬇")
        icon.setObjectName("EmptyIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon)

        title = QLabel("Download videos your way")
        title.setObjectName("MediaTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(
            "Paste a video or playlist link above, choose your quality, and save it anywhere."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        steps = QHBoxLayout()
        steps.setSpacing(8)
        steps.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for number, text in (("1", "Paste link"), ("2", "Pick quality"), ("3", "Download")):
            chip = QLabel(f"{number}  {text}")
            chip.setObjectName("StepChip")
            steps.addWidget(chip)
        layout.addSpacing(2)
        layout.addLayout(steps)


class LoadingState(Card):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 30, 26, 30)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Reading your link…")
        title.setObjectName("MediaTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Fetching video details and playlist items.")
        subtitle.setObjectName("Muted")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        bar = QProgressBar()
        bar.setRange(0, 0)
        bar.setFixedWidth(280)
        bar.setTextVisible(False)
        layout.addWidget(bar, alignment=Qt.AlignmentFlag.AlignCenter)


class ErrorState(Card):
    retry_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 26, 26, 26)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Couldn't read that link")
        title.setObjectName("MediaTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        self.message = QLabel("")
        self.message.setObjectName("Muted")
        self.message.setWordWrap(True)
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setMaximumWidth(620)
        layout.addWidget(self.message)

        retry = QPushButton("Try another link")
        retry.setObjectName("SecondaryButton")
        retry.setCursor(Qt.CursorShape.PointingHandCursor)
        retry.clicked.connect(lambda: self.retry_requested.emit())
        layout.addWidget(retry, alignment=Qt.AlignmentFlag.AlignCenter)

    def set_message(self, message: str) -> None:
        self.message.setText(message)


def footer_widget(parent: QWidget | None = None) -> QWidget:
    footer = QWidget(parent)
    layout = QHBoxLayout(footer)
    layout.setContentsMargins(4, 0, 4, 0)
    layout.setSpacing(8)
    left = QLabel("Videos Downloader BT2")
    left.setObjectName("TinyMuted")
    right = QLabel(f"Developer: {DEVELOPER_NAME}  ·  {DEVELOPER_PHONE}")
    right.setObjectName("TinyMuted")
    right.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    layout.addWidget(left)
    layout.addStretch(1)
    layout.addWidget(right)
    return footer
