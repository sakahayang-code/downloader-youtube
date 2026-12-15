FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8000 DOWNLOAD_DIR=/tmp/youtube-downloads
EXPOSE 8000
CMD ["sh", "-c", "gunicorn --workers 1 --threads 4 --timeout 900 --bind 0.0.0.0:$PORT app:app"]
