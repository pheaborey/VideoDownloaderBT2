from __future__ import annotations

import unittest

from videos_downloader.utils import (
    format_bytes,
    format_duration,
    format_selector,
    normalize_url,
    playlist_quality_options,
    quality_name,
    sanitize_filename,
    single_quality_options,
)


class NormalizeUrlTests(unittest.TestCase):
    def test_accepts_full_url(self) -> None:
        url = "https://www.youtube.com/watch?v=abc123"
        self.assertEqual(normalize_url(url), url)

    def test_adds_https_to_bare_domain(self) -> None:
        self.assertEqual(
            normalize_url("vimeo.com/12345"), "https://vimeo.com/12345"
        )

    def test_rejects_empty_and_invalid_values(self) -> None:
        self.assertIsNone(normalize_url(""))
        self.assertIsNone(normalize_url("not a url"))
        self.assertIsNone(normalize_url("ftp://example.com/file"))

    def test_strips_angle_brackets_and_quotes(self) -> None:
        self.assertEqual(
            normalize_url('  "<https://example.com/video>"  '),
            "https://example.com/video",
        )


class SanitizeFilenameTests(unittest.TestCase):
    def test_replaces_invalid_characters(self) -> None:
        self.assertEqual(
            sanitize_filename('My: Playlist / "Best" <Videos>?'),
            "My_ Playlist _ _Best_ _Videos__",
        )

    def test_reserved_windows_name_is_prefixed(self) -> None:
        self.assertEqual(sanitize_filename("CON"), "_CON")

    def test_empty_name_uses_fallback(self) -> None:
        self.assertEqual(sanitize_filename("   ", fallback="Playlist"), "Playlist")

    def test_truncates_long_names(self) -> None:
        self.assertEqual(len(sanitize_filename("a" * 500)), 120)


class FormattingTests(unittest.TestCase):
    def test_duration(self) -> None:
        self.assertEqual(format_duration(65), "1:05")
        self.assertEqual(format_duration(3725), "1:02:05")
        self.assertEqual(format_duration(None), "")

    def test_bytes(self) -> None:
        self.assertEqual(format_bytes(1024), "1.0 KB")
        self.assertEqual(format_bytes(1536), "1.5 KB")
        self.assertEqual(format_bytes(None), "")

    def test_selector(self) -> None:
        self.assertEqual(format_selector("best"), "bv*+ba/b")
        self.assertEqual(format_selector("audio"), "bestaudio/best")
        self.assertEqual(
            format_selector("1080"), "bv*[height<=1080]+ba/b[height<=1080]"
        )

    def test_quality_options(self) -> None:
        single = single_quality_options([1080, 720, 720])
        values = [option.value for option in single]
        self.assertEqual(values[:3], ["best", "1080", "720"])
        self.assertIn("audio", values)
        playlist = playlist_quality_options()
        self.assertEqual(playlist[0].value, "best")
        self.assertEqual(playlist[-1].value, "audio")

    def test_quality_name(self) -> None:
        self.assertEqual(quality_name("best"), "Best")
        self.assertEqual(quality_name("audio"), "MP3")
        self.assertEqual(quality_name("1080"), "1080p")
        self.assertEqual(quality_name("custom"), "custom")


if __name__ == "__main__":
    unittest.main()
