import os
import threading
import time
import uuid
import yt_dlp

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, "downloads")

# In-memory job store: {job_id: {status, progress, filename, filepath, error, title, mode}}
JOBS = {}

COOKIE_OPTS = {
    "cookiesfrombrowser": ("safari",),
    "js_runtimes": {"deno": {}},
}


def get_info(url: str):
    """Fetch metadata without downloading."""
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        **COOKIE_OPTS,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    # Best available video/audio formats for UI
    formats = info.get("formats") or []
    best_video = None
    best_audio = None

    for f in formats:
        if f.get("vcodec") != "none" and f.get("acodec") == "none":
            if best_video is None or (f.get("height") or 0) > (best_video.get("height") or 0):
                best_video = f
        if f.get("acodec") != "none" and f.get("vcodec") == "none":
            if best_audio is None or (f.get("abr") or 0) > (best_audio.get("abr") or 0):
                best_audio = f

    return {
        "id": info.get("id"),
        "title": info.get("title") or "video",
        "uploader": info.get("uploader") or info.get("channel") or "Unknown",
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "webpage_url": info.get("webpage_url") or url,
        "extractor": info.get("extractor_key") or "Generic",
        "video_format": {
            "height": best_video.get("height") if best_video else None,
            "ext": best_video.get("ext") if best_video else None,
            "fps": best_video.get("fps") if best_video else None,
        },
        "audio_format": {
            "abr": best_audio.get("abr") if best_audio else None,
            "ext": best_audio.get("ext") if best_audio else None,
        },
        "has_video": bool(info.get("vcodec") != "none" or best_video),
    }


def _progress_hook(job_id):
    def hook(d):
        job = JOBS.get(job_id)
        if not job:
            return
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            done = d.get("downloaded_bytes") or 0
            percent = (done / total * 100) if total else 0
            job["progress"] = round(percent, 1)
            job["status"] = "downloading"
        elif status == "finished":
            job["progress"] = 100
            job["status"] = "processing"
    return hook


def start_job(url: str, mode: str = "audio"):
    """Create a job and run download in background thread."""
    if mode not in ("audio", "video"):
        mode = "audio"

    job_id = uuid.uuid4().hex
    JOBS[job_id] = {
        "id": job_id,
        "status": "queued",
        "progress": 0,
        "mode": mode,
        "title": "",
        "filename": "",
        "filepath": "",
        "error": "",
        "created_at": time.time(),
    }

    thread = threading.Thread(target=_run_job, args=(job_id, url, mode), daemon=True)
    thread.start()
    return job_id


def _run_job(job_id: str, url: str, mode: str):
    job = JOBS[job_id]
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    out_template = os.path.join(DOWNLOAD_DIR, f"{job_id}_%(title).120B.%(ext)s")

    if mode == "audio":
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "outtmpl": out_template,
            "format": "bestaudio/best",
            "progress_hooks": [_progress_hook(job_id)],
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
            **COOKIE_OPTS,
        }
    else:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "outtmpl": out_template,
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best[ext=mp4]/best",
            "merge_output_format": "mp4",
            "progress_hooks": [_progress_hook(job_id)],
            **COOKIE_OPTS,
        }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filepath = ydl.prepare_filename(info)
            if mode == "audio":
                filepath = os.path.splitext(filepath)[0] + ".mp3"
            else:
                # merge_output_format changes ext to mp4
                if not os.path.exists(filepath):
                    filepath = os.path.splitext(filepath)[0] + ".mp4"

        title = info.get("title") or "audio"
        safe_title = "".join(c for c in title if c.isalnum() or c in " _-").strip() or "audio"
        ext = ".mp3" if mode == "audio" else ".mp4"
        filename = f"{safe_title}{ext}"

        job["title"] = title
        job["filename"] = filename
        job["filepath"] = filepath
        job["progress"] = 100
        job["status"] = "done"

    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)
