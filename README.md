# 🎬 Video Transcription Rose

丟任何影片連結，拿回文字。支援 1000+ 平台，GPU 加速 + Gemini API 雙引擎辨識。

## ✨ 功能特色

- **一鍵流程**：下載 → 提取音訊 → Whisper + Gemini 並行辨識 → 校正 → 輸出繁體中文
- **1000+ 平台**：Facebook、YouTube、Twitter/X、Instagram、TikTok 等（透過 yt-dlp）
- **雙引擎辨識**：Whisper（GPU 時碼）+ Gemini 3.6 Flash（繁體中文近零校正）並行
- **GPU 加速**：NVIDIA CUDA 支援（faster-whisper CTranslate2 引擎，比 openai-whisper 快 4-10 倍）
- **時間戳記**：Whisper 提供精確時碼 `[00:01:23-00:01:45]`
- **繁體中文直接輸出**：Gemini 繁體中文準確率近乎 100%，免除簡繁轉換與大規模校正
- **自動 Fallback**：Gemini 3.6 Flash → 3.5 Flash Lite → 2.0 Flash，API 失敗自動切換
- **多語言**：中文、英文、日文等 97+ 種語言

## 🚀 快速開始

### 安裝

```bash
# 1. 安裝 PyTorch（CUDA 版本 — 依你的 CUDA 版本調整）
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124

# 2. 安裝 faster-whisper + yt-dlp
pip install faster-whisper yt-dlp

# 3. 安裝 ffmpeg（如果尚未安裝）
# Windows: winget install ffmpeg
# macOS: brew install ffmpeg
# Linux:  sudo apt install ffmpeg
```

### 基本用法（僅 Whisper）

```bash
# 基本用法 — 自動偵測語言
python transcribe.py "https://www.facebook.com/share/v/XXXXX/"

# 指定語言（更快更準確）
python transcribe.py "https://youtube.com/watch?v=XXXXX" -l zh

# 選擇模型大小
python transcribe.py "https://youtube.com/watch?v=XXXXX" -m medium

# 儲存輸出到檔案
python transcribe.py "https://youtube.com/watch?v=XXXXX" -o output.txt

# Facebook 需登入的影片
python transcribe.py "https://facebook.com/watch/?v=XXXXX" --cookies-from-browser chrome
```

### 雙引擎辨識（推薦）

```bash
# Whisper + Gemini 並行 — 最佳品質
python gemini_transcribe.py /path/to/audio.mp3 /tmp/gemini_result.txt

# 指定模型
python gemini_transcribe.py /path/to/audio.mp3 /tmp/gemini_result.txt gemini-3.6-flash

# 環境變數設定 API Key
export GOOGLE_API_KEY="your-api-key-here"
# 或寫入 ~/.hermes/.env
```

## 🤖 Whisper 模型選擇

| 模型 | VRAM 需求 | CPU 速度 | 中文效果 | 適合場景 |
|------|-----------|---------|---------|----------|
| tiny | ~1 GB | 最快 | 差 | 快速預覽 |
| base | ~1 GB | 快 | 普通 | 短片/清晰語音 |
| **small** | **~2 GB** | **中** | **好** | **GTX 1650 推薦** |
| medium | ~5 GB | ⚠️ 極慢(CPU) | 很好 | 長篇/專業內容 |
| large | ~10 GB | ⚠️ 極慢(CPU) | 最佳 | 最高品質需求 |

> ⚠️ 中文文化類影片（時辰、卦象、中醫）Whisper 校正量 40-80 處，強烈建議搭配 Gemini 使用。

## 🔁 Gemini Fallback 鏈

```
gemini-3.6-flash（首選，免費、速度快）
    ↓ 503/429 失敗
gemini-3.5-flash-lite（備用，最快）
    ↓ 503/429 失敗
gemini-2.0-flash（最後備用）
    ↓ 全部失敗
僅用 Whisper（離線備案，校正量大幅增加）
```

### Gemini API 免費額度

| 模型 | 免費 tier | 速度 | 備註 |
|------|----------|------|------|
| gemini-3.6-flash | ✅ 有 | ~45s/10min | 首選 |
| gemini-3.5-flash-lite | ✅ 有 | ~6-20s | 最快 |
| gemini-2.0-flash | ✅ 有 | 快 | 最後備用 |

API Key 設定方式：
1. 環境變數：`export GOOGLE_API_KEY="your-key"`
2. 設定檔：寫入 `~/.hermes/.env` 的 `GOOGLE_API_KEY=your-key`
3. ⚠️ **不要把 API Key 寫在程式碼裡**

## 📊 效能基準

### Whisper（WSL2, GTX 1650 4GB, small GPU float16）

| 影片長度 | 音訊大小 | 辨識時間 | 速度倍率 |
|---------|---------|---------|---------|
| ~1:08 | 1.30 MB | 14.8s | ~4.6x 即時 |
| ~2:30 | 2.63 MB | 33.4s | ~4.5x 即時 |
| ~10:17 | 10.45 MB | 136.6s | ~4.6x 即時 |
| ~16:42 | 14.78 MB | 257.7s | ~3.9x 即時 |

### Gemini API

| 影片長度 | 音訊大小 | 處理時間 | 模型 | 校正量 |
|---------|---------|---------|------|--------|
| ~0:40 | 0.95 MB | 6.0s | 3.5 Flash Lite | 0 處 |
| ~2:05 | 1.57 MB | 11.0s | 2.5 Flash | 0 處 |
| ~10:17 | 11.64 MB | 20.4s | 3.5 Flash Lite | 近 0 處 |
| ~10:17 | 11.64 MB | 45.4s | 3.6 Flash | 近 0 處 |
| ~16:42 | 14.78 MB | ~75s | 2.5 Flash | 0 處 |

## 📄 授權

MIT License — 請見 [LICENSE](LICENSE)