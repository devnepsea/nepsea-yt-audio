import os
import shutil
from flask import Blueprint, render_template, request, send_file, jsonify
from .services import convert_to_mp3

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/download", methods=["POST"])
def download():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()

    if not url:
        return jsonify({"error": "Please paste a YouTube URL."}), 400

    tmp_dir = None
    try:
        filepath, title, tmp_dir = convert_to_mp3(url)
        safe_title = "".join(c for c in title if c.isalnum() or c in " _-").strip() or "audio"

        # Read file into memory so we can safely delete the temp dir before returning
        with open(filepath, "rb") as f:
            audio_bytes = f.read()

        return send_file(
            __import__("io").BytesIO(audio_bytes),
            as_attachment=True,
            download_name=f"{safe_title}.mp3",
            mimetype="audio/mpeg",
        )

    except Exception as e:
        return jsonify({"error": f"Download failed: {e}"}), 500

    finally:
        if tmp_dir and os.path.isdir(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)
