from __future__ import annotations

import unittest

from videos_downloader.yt_service import AnalyzeWorker


class AnalyzeNormalizeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.worker = AnalyzeWorker("https://example.com/original")

    def test_single_video_extracts_heights(self) -> None:
        info = {
            "title": "Example clip",
            "id": "clip-id",
            "webpage_url": "https://example.com/clip",
            "uploader": "Creator",
            "duration": 42,
            "thumbnail": "https://example.com/thumb.jpg",
            "formats": [
                {"height": 1080, "vcodec": "avc1"},
                {"height": 720, "vcodec": "vp9"},
                {"height": 720, "vcodec": "none"},
                {"height": None, "vcodec": "avc1"},
            ],
        }
        result = self.worker._normalize(info)
        self.assertEqual(result.kind, "single")
        self.assertEqual(result.heights, [1080, 720])
        self.assertEqual(result.title, "Example clip")
        self.assertEqual(result.url, "https://example.com/clip")

    def test_playlist_preserves_positions_and_skips_missing_entries(self) -> None:
        info = {
            "_type": "playlist",
            "title": "My list",
            "id": "list-id",
            "entries": [
                {"title": "First", "url": "https://example.com/1", "duration": 10},
                None,
                {"title": "Third", "webpage_url": "https://example.com/3"},
            ],
        }
        result = self.worker._normalize(info)
        self.assertEqual(result.kind, "playlist")
        self.assertEqual(len(result.entries), 2)
        self.assertEqual([entry.index for entry in result.entries], [1, 3])
        self.assertEqual(result.entries[1].url, "https://example.com/3")

    def test_playlist_entry_without_url_still_kept_for_fallback(self) -> None:
        info = {
            "_type": "playlist",
            "title": "Fallback list",
            "entries": [{"title": "No direct url", "url": "not-a-url"}],
        }
        result = self.worker._normalize(info)
        self.assertEqual(len(result.entries), 1)
        self.assertEqual(result.entries[0].url, "")
        self.assertEqual(result.entries[0].index, 1)

    def test_flat_single_video_has_best_and_audio_options(self) -> None:
        info = {
            "title": "Direct media",
            "id": "x",
            "formats": [{"url": "https://example.com/media.mp4"}],
        }
        result = self.worker._normalize(info)
        self.assertEqual(result.kind, "single")
        self.assertEqual(result.heights, [])


if __name__ == "__main__":
    unittest.main()
