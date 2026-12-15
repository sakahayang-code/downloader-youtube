import os
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, jsonify, render_template, request, send_file, abort
import yt_dlp

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
DOWNLOAD_DIR = Path(os.environ.get("DOWNLOAD_DIR", "/tmp/youtube-downloads"))
MAX_DOWNLOAD_MB = int(os.environ.get("MAX_DOWNLOAD_MB", "500"))
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
JOBS = {}
LOCK = threading.Lock()
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "music.youtube.com"}


def valid_youtube_url(value):
    try:
        parsed = urlparse(value.strip())
        host = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and host in YOUTUBE_HOSTS and bool(parsed.path)
    except Exception:
        return False


def worker(job_id, url, fmt, quality):
    workdir = DOWNLOAD_DIR / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    try:
        with LOCK:
            JOBS[job_id] = {"status": "processing", "message": "Sedang memproses video."}
        height = {"360p": 360, "480p": 480, "720p": 720, "1080p": 1080}.get(quality, 720)
        opts = {
            "outtmpl": str(workdir / "%(title).100s.%(ext)s"),
            "format": f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best",
            "merge_output_format": "mp4",
            "noplaylist": True,
            "restrictfilenames": True,
            "max_filesize": MAX_DOWNLOAD_MB * 1024 * 1024,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 20,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        candidates = [p for p in workdir.iterdir() if p.is_file() and not p.name.endswith((".part", ".ytdl"))]
        if not candidates:
            raise RuntimeError("File hasil unduhan tidak ditemukan.")
        source = max(candidates, key=lambda p: p.stat().st_size)
        if source.stat().st_size > MAX_DOWNLOAD_MB * 1024 * 1024:
            raise RuntimeError(f"Ukuran file melebihi batas {MAX_DOWNLOAD_MB} MB.")
        if fmt == "avi":
            if not shutil.which("ffmpeg"):
                raise RuntimeError("FFmpeg tidak tersedia pada server.")
            output = workdir / (source.stem + ".avi")
            proc = subprocess.run(
                ["ffmpeg", "-y", "-i", str(source), "-c:v", "mpeg4", "-q:v", "5", "-c:a", "libmp3lame", "-q:a", "4", str(output)],
                capture_output=True, text=True, timeout=900
            )
            if proc.returncode != 0 or not output.exists():
                raise RuntimeError("Konversi AVI gagal. Coba format MP4.")
            source = output
        with LOCK:
            JOBS[job_id] = {"status": "done", "file": str(source), "name": source.name}
    except Exception as exc:
        with LOCK:
            JOBS[job_id] = {"status": "error", "message": str(exc)[:500]}


@app.get("/")
def index():
    return render_template("index.html", max_mb=MAX_DOWNLOAD_MB)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/api/download")
def create_download():
    data = request.get_json(silent=True) or {}
    url = str(data.get("url", "")).strip()
    fmt = str(data.get("format", "mp4")).lower()
    quality = str(data.get("quality", "720p"))
    if not data.get("authorized"):
        return jsonify(error="Konfirmasi bahwa Anda memiliki hak atau izin untuk mengunduh video ini."), 400
    if not valid_youtube_url(url):
        return jsonify(error="Masukkan URL YouTube publik yang valid menggunakan HTTPS."), 400
    if fmt not in {"mp4", "avi"}:
        return jsonify(error="Format tidak didukung."), 400
    if quality not in {"360p", "480p", "720p", "1080p"}:
        return jsonify(error="Kualitas tidak valid."), 400
    job_id = uuid.uuid4().hex
    with LOCK:
        JOBS[job_id] = {"status": "queued", "message": "Antrean dibuat."}
    threading.Thread(target=worker, args=(job_id, url, fmt, quality), daemon=True).start()
    return jsonify(job_id=job_id), 202


@app.get("/api/status/<job_id>")
def job_status(job_id):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        abort(404)
    with LOCK:
        job = JOBS.get(job_id)
    if not job:
        abort(404)
    result = {k: v for k, v in job.items() if k != "file"}
    if job.get("status") == "done":
        result["download_url"] = f"/api/file/{job_id}"
    return jsonify(result)


@app.get("/api/file/<job_id>")
def download_file(job_id):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        abort(404)
    with LOCK:
        job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        abort(404)
    path = Path(job["file"]).resolve()
    if DOWNLOAD_DIR.resolve() not in path.parents or not path.is_file():
        abort(404)
    return send_file(path, as_attachment=True, download_name=job["name"])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
