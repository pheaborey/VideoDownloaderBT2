from __future__ import annotations

import unittest

from PySide6.QtCore import QCoreApplication

from videos_downloader.download_queue import (
    PAUSED,
    DownloadQueue,
)
from videos_downloader.yt_service import PlaylistEntry


class DownloadQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self) -> None:
        self.queue = DownloadQueue()
        self.queue.pause_all()

    def tearDown(self) -> None:
        self.queue.shutdown()

    def _target(self, index: int, url: str) -> PlaylistEntry:
        return PlaylistEntry(index=index, title=f"Video {index}", url=url)

    def test_enqueue_while_paused_and_deduplicate(self) -> None:
        targets = [
            self._target(1, "https://example.com/1"),
            self._target(2, "https://example.com/2"),
        ]
        self.assertEqual(self.queue.enqueue(targets, "720", "C:/Downloads"), 2)
        self.assertEqual(self.queue.enqueue(targets, "720", "C:/Downloads"), 0)
        self.assertEqual(self.queue.enqueue(targets, "1080", "C:/Downloads"), 2)

        counts = self.queue.counts()
        self.assertEqual(counts["total"], 4)
        self.assertEqual(counts[PAUSED], 4)
        self.assertEqual(counts["unfinished"], 4)

    def test_remove_paused_item(self) -> None:
        self.queue.enqueue(
            [self._target(1, "https://example.com/1")],
            "best",
            "C:/Downloads",
        )
        item = self.queue.items()[0]
        self.assertTrue(self.queue.remove_item(item.id))
        self.assertEqual(self.queue.counts()["total"], 0)
        self.assertFalse(self.queue.remove_item(item.id))

    def test_counts_track_finished_and_unfinished(self) -> None:
        self.queue.enqueue(
            [self._target(1, "https://example.com/1")],
            "best",
            "C:/Downloads",
        )
        counts = self.queue.counts()
        self.assertEqual(counts["unfinished"], 1)
        self.assertEqual(counts["finished"], 0)
        self.assertTrue(self.queue.has_unfinished())


if __name__ == "__main__":
    unittest.main()
