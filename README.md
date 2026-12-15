# Downloader YouTube

Downloader berbasis **GitHub Actions**. Tidak memerlukan Termux atau server hosting terpisah. Proses dijalankan saat Anda menekan **Run workflow** di repository, lalu hasilnya diunduh sebagai GitHub Actions Artifact.

## Cara menggunakan dari Android

1. Buka tab **Actions** pada repository: https://github.com/sakahayang-code/downloader-youtube/actions
2. Pilih workflow **Download YouTube video**.
3. Tekan **Run workflow**.
4. Isi URL video YouTube publik yang Anda miliki atau Anda punya izin untuk mengunduhnya.
5. Pilih format **MP4** atau **AVI**, lalu resolusi maksimum.
6. Tekan **Run workflow** dan tunggu sampai proses selesai (status hijau).
7. Buka detail proses yang selesai, gulir ke bagian **Artifacts**, lalu unduh `youtube-video-<nomor-run>`.
8. Ekstrak ZIP Artifact untuk mendapatkan file video.

## Pilihan workflow

- Format: MP4 atau AVI.
- Resolusi maksimum: 360p, 480p, 720p, atau 1080p (bergantung pada ketersediaan sumber).
- Batas ukuran sumber: 500 MB.
- Batas durasi: 30 menit.
- Artifact disimpan selama 1 hari; unduh hasil sebelum kedaluwarsa.

## Batasan GitHub Actions

- Ini bukan situs downloader publik dengan kolom URL yang selalu aktif. GitHub Actions hanya berjalan setelah workflow dijalankan secara manual.
- GitHub memberlakukan kuota, batas penggunaan, dan kebijakan Actions. Proses dapat gagal jika kuota habis atau sumber tidak dapat diakses.
- Tidak ada jaminan setiap video menyediakan semua resolusi atau format.
- Workflow tidak memakai cookie akun, tidak melewati login, DRM, video privat, paywall, atau pembatasan akses lainnya.
- Jangan gunakan workflow untuk mengunduh atau mendistribusikan konten tanpa hak atau izin. Patuhi hukum hak cipta dan ketentuan YouTube.

## File proyek

- `.github/workflows/download-youtube.yml`: workflow unduhan manual.
- `app.py` dan `templates/index.html`: prototipe antarmuka web Flask (tidak dijalankan oleh workflow Actions).
- `Dockerfile`, `render.yaml`: konfigurasi alternatif untuk hosting mandiri; tidak diperlukan untuk cara GitHub Actions.

