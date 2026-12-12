"""Launch Videos Downloader BT2."""

from __future__ import annotations

import multiprocessing

from videos_downloader.app import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
