# Videos Downloader BT2

A modern, cross-platform desktop app for downloading a single video or hand-picking videos from a playlist. Built with Python, PySide6 and yt-dlp, it runs on **Windows, macOS and Linux**.

Developer: **Mr.PHEA BOREY** · **069563236**

## Features

- Paste a video or playlist URL and analyze it.
- Single video: choose from the qualities the site actually offers, or extract audio as MP3.
- Playlist: select one, several, or all videos, then send them to the queue.
- Playlist downloads automatically go into a subfolder named after the playlist.
- Choose any save folder (defaults to your Downloads folder).
- **Q Download queue:** multiple jobs, per-item progress, pause/resume, retry, cancel, and clear-finished controls.
- Live progress, speed, ETA, and an "Open folder" shortcut when finished.
- Remembers your last download folder and quality.
- Responsive dark interface with drag-and-drop URL support.

## Requirements

- Python 3.10+
- Internet access for analyzing and downloading media
- FFmpeg for merging high-quality video + audio and MP3 conversion. The app checks for:
  1. `FFMPEG_LOCATION` environment variable
  2. FFmpeg bundled by `imageio-ffmpeg` (installed from `requirements.txt`)
  3. FFmpeg on your `PATH`

## Run from source

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

macOS / Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Build a desktop app

Install PyInstaller, then run the build script for your platform.

Windows:

```powershell
.\scripts\build_windows.ps1
```

macOS / Linux:

```bash
chmod +x scripts/build_unix.sh
./scripts/build_unix.sh
```

Or build manually:

```bash
python scripts/make_icons.py
python -m PyInstaller packaging/VideosDownloaderBT2.spec --noconfirm --clean
```

The output appears in `dist/` (`VideosDownloaderBT2.exe` on Windows, `Videos Downloader BT2.app` on macOS, or a Linux executable). The included GitHub Actions workflow builds all three platforms automatically.

### Windows installer

After building the Windows executable, create the installer with [Inno Setup](https://jrsoftware.org/isinfo.php):

```powershell
& "C:\Program Files\Inno Setup 7\ISCC.exe" VideosDownloaderBT2.iss
```

The result is `dist\VideosDownloaderBT2_Setup.exe`. `scripts\build_windows.ps1` also compiles the installer automatically when Inno Setup is found.

## Tests

```bash
python -m unittest discover -v
```

## Project layout

```
VideosDownloaderBT2/
├── main.py                         # Launcher
├── VideosDownloaderBT2.iss         # Windows installer (Inno Setup)
├── videos_downloader/
│   ├── app.py                      # Qt bootstrap
│   ├── config.py                   # App metadata, paths, saved settings
│   ├── download_queue.py           # Q Download queue state machine
│   ├── main_window.py              # Main window and result views
│   ├── queue_widgets.py            # Q Download sidebar widgets
│   ├── theme.py                    # Dark theme stylesheet
│   ├── utils.py                    # URL, filename and formatting helpers
│   ├── widgets.py                  # Reusable UI components
│   └── yt_service.py               # yt-dlp analyze/download workers
├── assets/                         # Logo and generated app icons
├── packaging/                      # PyInstaller spec
├── scripts/                        # Icon generator and build scripts
└── tests/                          # Unit tests
```

## How it works

1. **Analyze** runs yt-dlp in a background thread. Playlists are read in flat mode so the list appears quickly; single videos are read with their available formats.
2. **Q Download** adds each selected video to a queue. Jobs run one at a time, with per-item progress.
3. Use the queue sidebar to pause, resume, retry, cancel, or remove items. Paused items keep their partial download and resume when possible.
4. For playlists, the app creates `<save folder>/<playlist title>/` and names files with their playlist index for easy ordering.
5. Cancel stops the active download cleanly and keeps any files that were already completed.

## Notes

- Download only content you own or have permission to download. Respect each site's terms of service and copyright rules.
- Some sites require cookies, a login, or may block automated access. yt-dlp supports many of these cases, but this app intentionally keeps the interface simple and does not collect your credentials.
- yt-dlp changes often. If a site stops working, update it with `pip install -U yt-dlp`.

## Contact

**Mr.PHEA BOREY** · **069563236**
