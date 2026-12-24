import os
import json
import time
from flask import Blueprint, render_template, request, send_file, jsonify, abort
from .services import get_info, start_job, JOBS

bp = Blueprint("main", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "history.json")


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_history(items):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(items[:50], f, indent=2)


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/api/info", methods=["POST"])
def api_info():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "Paste a video URL first."}), 400
    try:
        info = get_info(url)
        return jsonify(info)
    except Exception as e:
        return jsonify({"error": f"Could not load video info: {e}"}), 500


@bp.route("/api/download", methods=["POST"])
def api_download():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    mode = (data.get("mode") or "audio").strip().lower()
    if not url:
        return jsonify({"error": "Missing URL."}), 400
    job_id = start_job(url, mode)
    return jsonify({"job_id": job_id})


@bp.route("/api/job/<job_id>")
def api_job(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "Job not found."}), 404
    return jsonify(job)


@bp.route("/api/job/<job_id>/file")
def api_job_file(job_id):
    job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        abort(404)
    filepath = job.get("filepath")
    if not filepath or not os.path.exists(filepath):
        abort(404)
    return send_file(filepath, as_attachment=True, download_name=job["filename"])


@bp.route("/api/job/<job_id>/save-history", methods=["POST"])
def api_job_save_history(job_id):
    job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        return jsonify({"error": "Job not done."}), 400
    hist = load_history()
    hist.insert(0, {
        "id": job_id,
        "title": job.get("title"),
        "filename": job.get("filename"),
        "mode": job.get("mode"),
        "time": int(time.time()),
    })
    save_history(hist)
    return jsonify({"ok": True})


@bp.route("/api/history")
def api_history():
    return jsonify(load_history())


@bp.route("/api/history/clear", methods=["POST"])
def api_history_clear():
    save_history([])
    return jsonify({"ok": True})
