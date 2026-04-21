# Video Transcription Rose

Drop any video link, get text back. Powered by yt-dlp + ffmpeg + OpenAI Whisper with GPU acceleration.

## Features

- **One-command pipeline**: Download → Extract audio → GPU transcribe → Text output
- **1000+ platforms**: Facebook, YouTube, Twitter/X, Instagram, TikTok, and more via yt-dlp
- **GPU accelerated**: NVIDIA CUDA support via PyTorch + Whisper (10-50x faster than CPU)
- **Timestamped segments**: Get both full text and per-segment timestamps
- **Multilingual**: Chinese, English, Japanese, and 97 more languages

## Quick Start

### Install

```bash
# 1. Install PyTorch (CUDA version — adjust for your CUDA version)
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124

# 2. Install Whisper + yt-dlp
pip install openai-whisper yt-dlp

# 3. Install ffmpeg (if not already)
# Windows: winget install ffmpeg
# macOS: brew install ffmpeg
# Linux: sudo apt install ffmpeg
```

### Usage

```bash
# Basic — auto-detect language
python transcribe.py "https://www.facebook.com/share/v/XXXXX/"

# Specify language (faster + more accurate)
python transcribe.py "https://youtube.com/watch?v=XXXXX" -l zh

# Choose model size
python transcribe.py "https://youtube.com/watch?v=XXXXX" -m medium

# Save output to file
python transcribe.py "https://youtube.com/watch?v=XXXXX" -o output.txt

# Facebook login-required videos
python transcribe.py "https://facebook.com/watch/?v=XXXXX" --cookies-from-browser chrome
```

## Whisper Model Selection

| Model | VRAM | Speed | Chinese Quality | Best For |
|-------|------|-------|-----------------|----------|
| tiny | ~1 GB | Fastest | Poor | Quick preview |
| base | ~1 GB | Fast | OK | Short clips |
| **small** | **~2 GB** | **Medium** | **Good** | **GTX 1650 (4GB) recommended** |
| medium | ~5 GB | Slow | Very Good | VRAM >5GB |
| large | ~10 GB | Slowest | Best | VRAM >10GB |

## Full Windows + CUDA Install Guide

See [INSTALL.md](INSTALL.md) for the complete zero-to-hero installation guide including:
- NVIDIA driver + CUDA Toolkit setup
- PyTorch CUDA verification
- PATH troubleshooting
- Facebook video specifics

## How It Works

```
Video URL → yt-dlp (download) → ffmpeg (extract audio) → Whisper GPU (transcribe) → Text
```

## Requirements

- Python 3.9+
- NVIDIA GPU + CUDA (optional but recommended)
- ffmpeg
- See [requirements.txt](requirements.txt)

## License

MIT

---

Made with Rose by [glennchen2207](https://github.com/glennchen2207)
