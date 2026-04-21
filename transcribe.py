#!/usr/bin/env python3
"""Video Transcription Pipeline — Download video, extract audio, transcribe with Whisper."""

import argparse
import subprocess
import sys
import os
import tempfile
from pathlib import Path


def check_dependencies():
    """Check that all required tools are installed."""
    missing = []
    try:
        import whisper
    except ImportError:
        missing.append("openai-whisper (pip install openai-whisper)")
    
    try:
        import torch
        if not torch.cuda.is_available():
            print("WARNING: CUDA not available, will use CPU (much slower)")
    except ImportError:
        missing.append("torch (pip install torch)")
    
    # Check external tools
    for cmd in ["yt-dlp", "ffmpeg"]:
        try:
            subprocess.run([cmd, "--version"], capture_output=True, check=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            missing.append(cmd)
    
    if missing:
        print("Missing dependencies:")
        for m in missing:
            print(f"  - {m}")
        sys.exit(1)


def download_video(url, output_dir, cookies_from_browser=None):
    """Download video from URL using yt-dlp."""
    output_template = os.path.join(output_dir, "video.%(ext)s")
    cmd = [
        "yt-dlp",
        "-o", output_template,
        "--no-check-certificates",
    ]
    if cookies_from_browser:
        cmd.extend(["--cookies-from-browser", cookies_from_browser])
    cmd.append(url)
    
    print(f"Downloading: {url}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Download failed: {result.stderr}")
        sys.exit(1)
    
    # Find the downloaded file
    video_files = list(Path(output_dir).glob("video.*"))
    if not video_files:
        print("Downloaded file not found")
        sys.exit(1)
    
    video_path = str(video_files[0])
    print(f"Downloaded: {video_path}")
    return video_path


def extract_audio(video_path, output_dir):
    """Extract audio from video using ffmpeg."""
    audio_path = os.path.join(output_dir, "audio.mp3")
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vn", "-acodec", "libmp3lame", "-q:a", "2",
        audio_path, "-y"
    ]
    
    print(f"Extracting audio...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Audio extraction failed: {result.stderr}")
        sys.exit(1)
    
    print(f"Audio extracted: {audio_path}")
    return audio_path


def transcribe(audio_path, model_name="small", language=None):
    """Transcribe audio using Whisper with GPU acceleration."""
    import whisper
    import time
    
    print(f"Loading Whisper {model_name} model...")
    t0 = time.time()
    model = whisper.load_model(model_name)
    load_time = time.time() - t0
    print(f"Model loaded in {load_time:.1f}s")
    
    kwargs = {}
    if language:
        kwargs["language"] = language
    
    print(f"Transcribing...")
    t0 = time.time()
    result = model.transcribe(audio_path, **kwargs)
    transcribe_time = time.time() - t0
    print(f"Transcribed in {transcribe_time:.1f}s")
    
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Video Transcription Pipeline — yt-dlp + ffmpeg + Whisper"
    )
    parser.add_argument("url", help="Video URL (Facebook, YouTube, etc.)")
    parser.add_argument("-m", "--model", default="small",
                        choices=["tiny", "base", "small", "medium", "large"],
                        help="Whisper model size (default: small)")
    parser.add_argument("-l", "--language", default=None,
                        help="Language code (e.g., zh, en, ja). Omit for auto-detect.")
    parser.add_argument("-o", "--output", default=None,
                        help="Output text file path (default: print to stdout)")
    parser.add_argument("--cookies-from-browser", default=None,
                        help="Browser to extract cookies from (e.g., chrome)")
    parser.add_argument("--keep-temp", action="store_true",
                        help="Keep temporary video/audio files")
    parser.add_argument("--no-check", action="store_true",
                        help="Skip dependency check")
    
    args = parser.parse_args()
    
    if not args.no_check:
        check_dependencies()
    
    # Use temp directory for intermediate files
    temp_dir = tempfile.mkdtemp(prefix="vtrans_")
    
    try:
        # Step 1: Download
        video_path = download_video(args.url, temp_dir, args.cookies_from_browser)
        
        # Step 2: Extract audio
        audio_path = extract_audio(video_path, temp_dir)
        
        # Step 3: Transcribe
        result = transcribe(audio_path, args.model, args.language)
        
        # Output
        print("\n" + "=" * 50)
        print("FULL TRANSCRIPTION")
        print("=" * 50)
        print(result["text"])
        
        print("\n" + "=" * 50)
        print("SEGMENTS")
        print("=" * 50)
        for seg in result["segments"]:
            print(f"[{seg['start']:.1f}-{seg['end']:.1f}s] {seg['text']}")
        
        # Save to file if requested
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(result["text"])
            print(f"\nSaved to: {args.output}")
    
    finally:
        if not args.keep_temp:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()