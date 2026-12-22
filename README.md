# YouLoad

A graphical interface for [yt-dlp](https://github.com/yt-dlp/yt-dlp), written in Python and Tkinter, with a download queue, themes and configurable quality.

> `>> YouLoad // fedor design`

## Features

- **Download queue:** add multiple links and download them one after another.
- **Three formats:** MP3, MP4 or BEST (yt-dlp's default choice).
- **MP4 quality:** 444p, 720p or 1080p, at 24 or 30 FPS.
- **Chapter splitting:** also creates a separate file for each chapter of a video.
- **Parallel fragments:** adjustable number of threads (16 by default).
- **Three themes:** `ascii` (orange/yellow), `Dark` (black/purple) and `Light` (white/red/black).
- **Progress and log:** progress bar, status and live yt-dlp output.
- **Auto-save:** settings and queue are restored on the next launch.

## Requirements

| Component | Used for |
|---|---|
| Python 3.6 or later, with Tkinter | Running the application |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) in your `PATH` | Downloading (required) |
| [ffmpeg](https://ffmpeg.org/) in your `PATH` | MP3, MP4 and chapter splitting (also recommended for BEST) |

No extra Python packages are needed: the app uses only the standard library.

## Installation

**Windows (tested)**

```bash
winget install yt-dlp
winget install ffmpeg
```

**macOS** (Homebrew) (untested)

```bash
brew install yt-dlp ffmpeg python-tk
```

**Linux** (Debian/Ubuntu) (untested)

```bash
sudo apt install python3-tk ffmpeg pipx
pipx install yt-dlp
```

## Running

```bash
python YouLoad.v1.py
```

On macOS and Linux use `python3`. At startup, the top-right corner shows whether yt-dlp and ffmpeg were found. The program may won't be as good as on windows.

## Usage

1. Paste a link into the **LINK** field (or click **PASTE**).
2. Click **ADD** or press `Enter`.
3. Choose the folder in **SAVE TO** (`Downloads` by default).
4. Select the format and options.
5. Click **START QUEUE**. **STOP** interrupts the current download and the rest of the queue.

To remove an item, select it and click **REMOVE**, or double-click it. **CLEAR** empties the whole queue.

### Queue status

| Symbol | Meaning |
|---|---|
| `[ ]` | Pending |
| `[>]` | In progress |
| `[+]` | Completed |
| `[!]` | Error |
| `[-]` | Skipped or stopped |

Clicking **START QUEUE** again processes the pending, failed and skipped items.

## Notes

- **Quality limits:** resolution and FPS are preferences. If no matching format exists, the FPS limit is dropped first and, as a last resort, the resolution limit too.
- **Playlists:** a link that contains a playlist may download all of it.
- **File names:** `title.ext`. Chapters are named `001 - Chapter title.ext`.
- **Threads:** this is yt-dlp's `-N` option and only affects fragmented downloads.

## Configuration

Preferences and the queue are saved in `~/.youload_config.json` (in your user folder on Windows). Delete the file to restore the defaults.

## Troubleshooting

- **yt-dlp or ffmpeg "MISSING":** make sure they are in your `PATH`, then restart the app.
- **Downloads suddenly failing:** update yt-dlp (`winget upgrade yt-dlp`, `brew upgrade yt-dlp` or `pipx upgrade yt-dlp`).
- **`No module named tkinter`:** install the Tkinter package for your Python version.

## Disclaimer

Only download content you have the right to download, respecting copyright and each site's terms of service.
