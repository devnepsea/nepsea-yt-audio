import os
import tempfile
import uuid
import yt_dlp

DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "downloads")


def convert_to_mp3(url: str):
    """
    Download a YouTube URL and convert to MP3 using Safari cookies + Deno JS runtime.
    Returns (filepath, title, tmp_dir). Raises on failure.
    """
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    tmp_dir = tempfile.mkdtemp(prefix="nepsea_", dir=DOWNLOAD_DIR)
    out_template = os.path.join(tmp_dir, f"{uuid.uuid4().hex}.%(ext)s")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "outtmpl": out_template,
        "format": "bestaudio/best",
        "cookiesfrombrowser": ("safari",),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filepath = ydl.prepare_filename(info)
        filepath = os.path.splitext(filepath)[0] + ".mp3"

    title = info.get("title", "audio")
    return filepath, title, tmp_dir
