"""Main application window and result views."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .config import APP_NAME, APP_VERSION, AppSettings
from .download_queue import DownloadQueue
from .utils import (
    format_duration,
    normalize_url,
    playlist_quality_options,
    quality_from_options,
    single_quality_options,
)
from .widgets import (
    Badge,
    Card,
    ElidedLabel,
    EmptyState,
    ErrorState,
    LoadingState,
    LogoMark,
    PlaylistList,
    QualitySelector,
    Thumbnail,
    footer_widget,
)
from .queue_widgets import QueuePanel
from .yt_service import Analysis, AnalyzeWorker, PlaylistEntry


class SingleResultCard(Card):
    download_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        top = QHBoxLayout()
        top.setSpacing(16)
        self.thumbnail = Thumbnail(220, 124, 13)
        top.addWidget(self.thumbnail)

        details = QVBoxLayout()
        details.setSpacing(6)
        details.addWidget(Badge("SINGLE VIDEO", violet=True), alignment=Qt.AlignmentFlag.AlignLeft)
        self.title_label = ElidedLabel("")
        self.title_label.setObjectName("MediaTitle")
        details.addWidget(self.title_label)
        self.meta_label = ElidedLabel("")
        self.meta_label.setObjectName("MediaMeta")
        details.addWidget(self.meta_label)
        details.addStretch(1)
        top.addLayout(details, 1)
        layout.addLayout(top)

        quality_header = QLabel("Choose quality")
        quality_header.setObjectName("FieldLabel")
        layout.addWidget(quality_header)
        self.quality_selector = QualitySelector()
        layout.addWidget(self.quality_selector)

        bottom = QHBoxLayout()
        note = QLabel("Saved directly to your download folder")
        note.setObjectName("TinyMuted")
        bottom.addWidget(note)
        bottom.addStretch(1)
        self.download_button = QPushButton("Q Download")
        self.download_button.setObjectName("PrimaryButton")
        self.download_button.setToolTip("Add this video to the Q Download queue")
        self.download_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.download_button.clicked.connect(lambda: self.download_requested.emit())
        bottom.addWidget(self.download_button)
        layout.addLayout(bottom)
        layout.addStretch(1)

    def set_data(self, analysis: Analysis, preferred_quality: str = "best") -> None:
        self.thumbnail.load(analysis.thumbnail)
        self.title_label.setText(analysis.title)
        meta_parts = [analysis.uploader, format_duration(analysis.duration)]
        if analysis.heights:
            meta_parts.append(f"Up to {max(analysis.heights)}p")
        self.meta_label.setText(" · ".join(part for part in meta_parts if part))
        options = single_quality_options(analysis.heights)
        self.quality_selector.set_options(
            options, quality_from_options(options, preferred_quality)
        )

    def quality(self) -> str:
        return self.quality_selector.value()

    def set_busy(self, busy: bool) -> None:
        self.quality_selector.setEnabled(not busy)
        self.download_button.setEnabled(not busy)


class PlaylistResultCard(Card):
    download_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._busy = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(11)

        header = QHBoxLayout()
        header.setSpacing(14)
        self.thumbnail = Thumbnail(132, 74, 11)
        header.addWidget(self.thumbnail)
        details = QVBoxLayout()
        details.setSpacing(4)
        details.addWidget(Badge("PLAYLIST"), alignment=Qt.AlignmentFlag.AlignLeft)
        self.title_label = ElidedLabel("")
        self.title_label.setObjectName("MediaTitle")
        details.addWidget(self.title_label)
        self.meta_label = ElidedLabel("")
        self.meta_label.setObjectName("MediaMeta")
        details.addWidget(self.meta_label)
        details.addStretch(1)
        header.addLayout(details, 1)
        layout.addLayout(header)

        quality_header = QLabel("Quality for selected videos")
        quality_header.setObjectName("FieldLabel")
        layout.addWidget(quality_header)
        self.quality_selector = QualitySelector(columns=0)
        layout.addWidget(self.quality_selector)

        list_header = QHBoxLayout()
        list_header.setSpacing(8)
        self.list_title = QLabel("Videos")
        self.list_title.setObjectName("SectionTitle")
        list_header.addWidget(self.list_title)
        self.selection_label = QLabel("")
        self.selection_label.setObjectName("TinyMuted")
        list_header.addWidget(self.selection_label)
        list_header.addStretch(1)
        select_all = QPushButton("Select all")
        select_all.setObjectName("GhostButton")
        select_all.setCursor(Qt.CursorShape.PointingHandCursor)
        select_all.clicked.connect(self._select_all)
        clear = QPushButton("Clear")
        clear.setObjectName("GhostButton")
        clear.setCursor(Qt.CursorShape.PointingHandCursor)
        clear.clicked.connect(self._clear_all)
        list_header.addWidget(select_all)
        list_header.addWidget(clear)
        self.download_button = QPushButton("Q Download")
        self.download_button.setObjectName("PrimaryButton")
        self.download_button.setToolTip("Add the selected videos to the Q Download queue")
        self.download_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.download_button.clicked.connect(lambda: self.download_requested.emit())
        list_header.addWidget(self.download_button)
        self._select_all_button = select_all
        self._clear_button = clear
        layout.addLayout(list_header)

        self.playlist_list = PlaylistList()
        self.playlist_list.setMinimumHeight(160)
        self.playlist_list.selection_changed.connect(self._update_selection)
        layout.addWidget(self.playlist_list, 1)

    def set_data(self, analysis: Analysis, preferred_quality: str = "best") -> None:
        self.thumbnail.load(analysis.thumbnail)
        self.title_label.setText(analysis.title)
        meta_parts = [analysis.uploader, f"{len(analysis.entries)} videos"]
        self.meta_label.setText(" · ".join(part for part in meta_parts if part))
        self.list_title.setText(f"Videos ({len(analysis.entries)})")
        options = playlist_quality_options()
        self.quality_selector.set_options(
            options, quality_from_options(options, preferred_quality)
        )
        self.playlist_list.set_entries(analysis.entries)
        self._update_selection(self.playlist_list.selected_count())

    def _select_all(self) -> None:
        self.playlist_list.select_all()

    def _clear_all(self) -> None:
        self.playlist_list.clear_all()

    def _update_selection(self, count: int) -> None:
        total = self.playlist_list.total_count()
        self.selection_label.setText(f"{count} of {total} selected")
        self.download_button.setText(f"Q Download ({count})")
        self.download_button.setEnabled(not self._busy and count > 0)

    def selected_entries(self) -> list[PlaylistEntry]:
        return self.playlist_list.selected_entries()

    def quality(self) -> str:
        return self.quality_selector.value()

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.quality_selector.setEnabled(not busy)
        self.playlist_list.setEnabled(not busy)
        self._select_all_button.setEnabled(not busy)
        self._clear_button.setEnabled(not busy)
        self.download_button.setEnabled(
            not busy and self.playlist_list.selected_count() > 0
        )


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = AppSettings.load()
        self.analysis: Analysis | None = None
        self.analyze_worker: AnalyzeWorker | None = None
        self.download_queue = DownloadQueue(self)

        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(980, 720)
        self.resize(
            max(980, min(2400, self.settings.window_width)),
            max(720, min(1600, self.settings.window_height)),
        )
        self.setAcceptDrops(True)

        central = QWidget()
        central.setObjectName("Root")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(26, 20, 26, 14)
        root.setSpacing(13)

        root.addLayout(self._build_header())
        root.addWidget(self._build_command_card())

        self.result_stack = QStackedWidget()
        self.result_stack.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.empty_state = EmptyState()
        self.loading_state = LoadingState()
        self.single_card = SingleResultCard()
        self.playlist_card = PlaylistResultCard()
        self.error_state = ErrorState()
        self.result_stack.addWidget(self.empty_state)
        self.result_stack.addWidget(self.loading_state)
        self.result_stack.addWidget(self.single_card)
        self.result_stack.addWidget(self.playlist_card)
        self.result_stack.addWidget(self.error_state)
        self.result_stack.setCurrentWidget(self.empty_state)

        content = QHBoxLayout()
        content.setSpacing(13)
        content.addWidget(self.result_stack, 1)
        self.queue_panel = QueuePanel(self.download_queue)
        self.queue_panel.open_folder_requested.connect(self.open_folder)
        content.addWidget(self.queue_panel)
        root.addLayout(content, 1)

        root.addWidget(footer_widget())

        self.single_card.download_requested.connect(self.start_download)
        self.playlist_card.download_requested.connect(self.start_download)
        self.error_state.retry_requested.connect(self._focus_url)

    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        header.setSpacing(12)
        header.addWidget(LogoMark(42))
        titles = QVBoxLayout()
        titles.setSpacing(1)
        title = QLabel("Videos Downloader BT2")
        title.setObjectName("AppTitle")
        subtitle = QLabel(f"BT2  ·  v{APP_VERSION}")
        subtitle.setObjectName("AppSubtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch(1)
        header.addWidget(Badge("WINDOWS  ·  MACOS  ·  LINUX", violet=True))
        return header

    def _build_command_card(self) -> Card:
        card = Card(hero=True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)

        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        self.url_input = QLineEdit()
        self.url_input.setObjectName("UrlInput")
        self.url_input.setPlaceholderText("Paste a video or playlist URL here…")
        self.url_input.setToolTip(
            "Works with YouTube, Vimeo, TikTok, Facebook and 1000+ sites."
        )
        self.url_input.setClearButtonEnabled(True)
        self.url_input.returnPressed.connect(self.analyze_url)
        url_row.addWidget(self.url_input, 1)

        self.paste_button = QPushButton("Paste")
        self.paste_button.setObjectName("SecondaryButton")
        self.paste_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.paste_button.clicked.connect(self.paste_url)
        url_row.addWidget(self.paste_button)

        self.analyze_button = QPushButton("Analyze")
        self.analyze_button.setObjectName("PrimaryButton")
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.analyze_button.clicked.connect(self.analyze_url)
        url_row.addWidget(self.analyze_button)
        layout.addLayout(url_row)

        folder_row = QHBoxLayout()
        folder_row.setSpacing(8)
        label = QLabel("SAVE TO")
        label.setObjectName("FieldLabel")
        folder_row.addWidget(label)

        self.folder_input = QLineEdit(self.settings.download_dir)
        self.folder_input.setClearButtonEnabled(False)
        self.folder_input.setToolTip(
            "Playlist downloads are automatically saved in a subfolder named after the playlist."
        )
        folder_row.addWidget(self.folder_input, 1)

        browse = QPushButton("Browse")
        browse.setObjectName("SecondaryButton")
        browse.setCursor(Qt.CursorShape.PointingHandCursor)
        browse.clicked.connect(self.choose_folder)
        folder_row.addWidget(browse)

        open_button = QPushButton("Open")
        open_button.setObjectName("GhostButton")
        open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_button.clicked.connect(self.open_download_folder)
        folder_row.addWidget(open_button)

        subfolder_hint = QLabel("Playlist → subfolder")
        subfolder_hint.setObjectName("TinyMuted")
        subfolder_hint.setToolTip(
            "Each playlist download is placed in its own folder named after the playlist."
        )
        folder_row.addWidget(subfolder_hint)
        layout.addLayout(folder_row)
        return card

    def paste_url(self) -> None:
        text = QApplication.clipboard().text().strip()
        if text:
            self.url_input.setText(text)
            self.url_input.setFocus()

    def _focus_url(self) -> None:
        self.url_input.setFocus()
        self.url_input.selectAll()

    def choose_folder(self) -> None:
        current = self.folder_input.text().strip() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(self, "Choose download folder", current)
        if chosen:
            self.folder_input.setText(chosen)
            self.settings.download_dir = chosen
            self.settings.save()

    def open_download_folder(self) -> None:
        folder = self.folder_input.text().strip() or self.settings.download_dir
        path = Path(folder).expanduser()
        if not path.exists():
            try:
                path.mkdir(parents=True, exist_ok=True)
            except OSError:
                QMessageBox.warning(self, APP_NAME, f"Cannot open folder:\n{path}")
                return
        self.open_folder(str(path))

    def open_folder(self, folder: str) -> None:
        if not folder:
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def analyze_url(self) -> None:
        if self.analyze_worker is not None:
            return
        url = normalize_url(self.url_input.text())
        if not url:
            self.error_state.set_message(
                "That doesn't look like a valid link. Try a full URL, for example "
                "https://www.youtube.com/watch?v=…"
            )
            self.result_stack.setCurrentWidget(self.error_state)
            self._focus_url()
            return

        self.url_input.setText(url)
        self.analysis = None
        self._set_analyzing(True)
        self.result_stack.setCurrentWidget(self.loading_state)

        worker = AnalyzeWorker(url, self)
        self.analyze_worker = worker
        worker.succeeded.connect(self._on_analysis)
        worker.failed.connect(self._on_analyze_failed)
        worker.finished.connect(self._cleanup_analyze)
        worker.start()

    def _set_analyzing(self, active: bool) -> None:
        self.analyze_button.setEnabled(not active)
        self.analyze_button.setText("Analyzing…" if active else "Analyze")
        self.paste_button.setEnabled(not active)
        self.url_input.setEnabled(not active)

    def _on_analysis(self, analysis: Analysis) -> None:
        self._set_analyzing(False)
        if analysis.kind == "playlist" and not analysis.entries:
            self.error_state.set_message("This playlist is empty or its videos are unavailable.")
            self.result_stack.setCurrentWidget(self.error_state)
            return
        self.analysis = analysis
        preferred = self.settings.last_quality
        if analysis.kind == "playlist":
            self.playlist_card.set_data(analysis, preferred)
            self.result_stack.setCurrentWidget(self.playlist_card)
        else:
            self.single_card.set_data(analysis, preferred)
            self.result_stack.setCurrentWidget(self.single_card)

    def _on_analyze_failed(self, message: str) -> None:
        self._set_analyzing(False)
        self.error_state.set_message(message)
        self.result_stack.setCurrentWidget(self.error_state)

    def _cleanup_analyze(self) -> None:
        worker = self.analyze_worker
        self.analyze_worker = None
        if worker is not None:
            worker.deleteLater()

    def start_download(self) -> None:
        if self.analysis is None:
            return
        save_dir = self.folder_input.text().strip()
        if not save_dir:
            QMessageBox.warning(self, APP_NAME, "Choose a folder to save your downloads.")
            return
        target_dir = Path(save_dir).expanduser()
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            QMessageBox.warning(
                self, APP_NAME, f"Cannot create the download folder:\n{exc}"
            )
            return

        if self.analysis.kind == "playlist":
            entries = self.playlist_card.selected_entries()
            if not entries:
                QMessageBox.information(
                    self, APP_NAME, "Select at least one video from the playlist."
                )
                return
            quality = self.playlist_card.quality()
            playlist_title = self.analysis.title
            playlist_url = self.analysis.url
        else:
            entries = [
                PlaylistEntry(
                    index=0,
                    title=self.analysis.title,
                    url=self.analysis.url,
                    duration=self.analysis.duration,
                    uploader=self.analysis.uploader,
                )
            ]
            quality = self.single_card.quality()
            playlist_title = ""
            playlist_url = ""

        self.settings.download_dir = str(target_dir)
        self.settings.last_quality = quality
        self.settings.save()

        added = self.download_queue.enqueue(
            entries,
            quality,
            str(target_dir),
            playlist_title=playlist_title,
            playlist_url=playlist_url,
        )
        if not added:
            QMessageBox.information(
                self, APP_NAME, "Those videos are already in the Q Download queue."
            )

    def dragEnterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802 - Qt naming
        text = ""
        if event.mimeData().hasUrls():
            text = event.mimeData().urls()[0].toString()
        elif event.mimeData().hasText():
            text = event.mimeData().text()
        if text:
            self.url_input.setText(text.strip())
            self.analyze_url()
            event.acceptProposedAction()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if self.download_queue.has_unfinished():
            answer = QMessageBox.question(
                self,
                APP_NAME,
                "Downloads are still in the Q Download queue. Cancel them and quit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.download_queue.shutdown()
            if not self.download_queue.wait_for_stop(6000):
                QMessageBox.warning(
                    self,
                    APP_NAME,
                    "A download is still stopping. Please wait a moment and close again.",
                )
                event.ignore()
                return
        if self.analyze_worker is not None:
            if not self.analyze_worker.wait(5000):
                QMessageBox.warning(
                    self,
                    APP_NAME,
                    "Still reading the link. Please wait a moment and close again.",
                )
                event.ignore()
                return

        self.settings.download_dir = self.folder_input.text().strip() or self.settings.download_dir
        self.settings.window_width = self.width()
        self.settings.window_height = self.height()
        self.settings.save()
        event.accept()
