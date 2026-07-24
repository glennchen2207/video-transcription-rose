#!/usr/bin/env python3
"""影片語音轉文字流程 — 下載影片、提取音訊、使用 Whisper 辨識。

支援 GPU 加速（CUDA float16）和自動 fallback 到 CPU（int8）。
使用 faster-whisper（CTranslate2 引擎），比 openai-whisper 快 4-10 倍。
"""

import argparse
import subprocess
import sys
import os
import time
from pathlib import Path


def check_dependencies():
    """檢查必要工具是否已安裝。"""
    missing = []
    try:
        from faster_whisper import WhisperModel  # noqa: F401
    except ImportError:
        missing.append("faster-whisper (pip install faster-whisper)")

    # 檢查外部工具
    for cmd in ["yt-dlp", "ffmpeg"]:
        try:
            subprocess.run([cmd, "--version"], capture_output=True, check=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            missing.append(cmd)

    if missing:
        print("缺少必要套件：")
        for m in missing:
            print(f"  - {m}")
        sys.exit(1)


def download_video(url, output_dir, cookies_from_browser=None):
    """使用 yt-dlp 下載影片。"""
    output_template = os.path.join(output_dir, "video.%(ext)s")
    cmd = [
        "yt-dlp",
        "-o", output_template,
        "--no-check-certificates",
    ]
    if cookies_from_browser:
        cmd.extend(["--cookies-from-browser", cookies_from_browser])
    cmd.append(url)

    print(f"下載中：{url}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"下載失敗：{result.stderr}")
        sys.exit(1)

    # 找到下載的檔案
    video_files = list(Path(output_dir).glob("video.*"))
    if not video_files:
        print("找不到下載的檔案")
        sys.exit(1)

    video_path = str(video_files[0])
    print(f"已下載：{video_path}")
    return video_path


def extract_audio(video_path, output_dir):
    """使用 ffmpeg 提取音訊。"""
    audio_path = os.path.join(output_dir, "audio.mp3")
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vn", "-acodec", "libmp3lame", "-q:a", "2",
        audio_path, "-y"
    ]

    print("提取音訊中...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"音訊提取失敗：{result.stderr}")
        sys.exit(1)

    print(f"音訊已提取：{audio_path}")
    return audio_path


def transcribe(audio_path, model_name="small", language=None):
    """使用 faster-whisper 辨識音訊（GPU 加速）。"""
    from faster_whisper import WhisperModel

    file_size = os.path.getsize(audio_path)
    print(f"音訊：{audio_path} ({file_size/1024/1024:.2f} MB)")

    # 嘗試 GPU，失敗則 fallback 到 CPU
    try:
        model = WhisperModel(model_name, device="cuda", compute_type="float16")
        print("使用 GPU（CUDA float16）")
    except Exception as e:
        print(f"GPU 不可用（{e}），改用 CPU")
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        print("使用 CPU（int8）")

    kwargs = {}
    if language:
        kwargs["language"] = language
    # 關閉 VAD 濾波器，避免長影片提前截斷
    kwargs["vad_filter"] = False

    print(f"開始辨識（模型：{model_name}）...")
    t0 = time.time()
    segments, info = model.transcribe(audio_path, **kwargs)
    segments_list = list(segments)
    elapsed = time.time() - t0

    print(f"辨識完成，耗時 {elapsed:.1f}s")
    print(f"偵測語言：{info.language}（信心度：{info.language_probability:.2f}）")

    return segments_list, info, elapsed


def main():
    parser = argparse.ArgumentParser(
        description="影片語音轉文字 — yt-dlp + ffmpeg + faster-whisper"
    )
    parser.add_argument("url", help="影片 URL（Facebook、YouTube 等）")
    parser.add_argument("-m", "--model", default="small",
                        choices=["tiny", "base", "small", "medium", "large", "large-v3-turbo"],
                        help="Whisper 模型大小（預設：small）")
    parser.add_argument("-l", "--language", default=None,
                        help="語言代碼（如 zh、en、ja）。省略則自動偵測。")
    parser.add_argument("-o", "--output", default=None,
                        help="輸出文字檔路徑（預設：顯示在螢幕）")
    parser.add_argument("--cookies-from-browser", default=None,
                        help="瀏覽器名稱，用於提取 cookies（如 chrome）")
    parser.add_argument("--keep-temp", action="store_true",
                        help="保留暫存影片/音訊檔案")
    parser.add_argument("--no-check", action="store_true",
                        help="跳過套件檢查")

    args = parser.parse_args()

    if not args.no_check:
        check_dependencies()

    # 使用暫存目錄存放中間檔案
    import tempfile
    temp_dir = tempfile.mkdtemp(prefix="vtrans_")

    try:
        # 步驟 1：下載
        video_path = download_video(args.url, temp_dir, args.cookies_from_browser)

        # 步驟 2：提取音訊
        audio_path = extract_audio(video_path, temp_dir)

        # 步驟 3：辨識
        segments_list, info, elapsed = transcribe(audio_path, args.model, args.language)

        # 輸出結果
        full_text = " ".join(s.text for s in segments_list)

        print("\n" + "=" * 50)
        print("完整辨識結果")
        print("=" * 50)
        print(full_text)

        print("\n" + "=" * 50)
        print("分段結果（含時間戳）")
        print("=" * 50)
        for s in segments_list:
            ms, ss = int(s.start) // 60, int(s.start) % 60
            me, se = int(s.end) // 60, int(s.end) % 60
            print(f"[{ms:02d}:{ss:02d}-{me:02d}:{se:02d}] {s.text}")

        # 儲存到檔案
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(f"Size: {os.path.getsize(audio_path)/1024/1024:.2f} MB\n")
                f.write(f"Transcribed in {elapsed:.1f}s\n")
                f.write(f"Language: {info.language} (prob: {info.language_probability:.2f})\n")
                f.write("=" * 60 + "\n")
                f.write(full_text + "\n")
                f.write("=" * 60 + "\n")
                for s in segments_list:
                    ms, ss = int(s.start) // 60, int(s.start) % 60
                    me, se = int(s.end) // 60, int(s.end) % 60
                    f.write(f"[{ms:02d}:{ss:02d}-{me:02d}:{se:02d}] {s.text}\n")
            print(f"\n已儲存至：{args.output}")

    finally:
        if not args.keep_temp:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()