# 🔧 安裝指南

## 系統需求

- Python 3.10+
- NVIDIA GPU（建議，CPU 也可以但慢很多）
- ffmpeg

## 安裝步驟

### 1. 安裝 PyTorch（CUDA 版本）

```bash
# CUDA 12.4（最常見）
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124

# CUDA 12.1
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121

# 無 GPU（CPU only）
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### 2. 安裝核心套件

```bash
pip install faster-whisper yt-dlp
```

> ⚠️ 本專案使用 `faster-whisper`（CTranslate2 引擎），比 `openai-whisper` 快 4-10 倍。
> 如果你之前安裝過 `openai-whisper`，請先移除：`pip uninstall openai-whisper`

### 3. 安裝 ffmpeg

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows
winget install ffmpeg
```

### 4. 安裝 CUDA Runtime（WSL2 使用 GPU）

```bash
# WSL2 Ubuntu 需要安裝 CUDA runtime 庫
sudo apt-get update && sudo apt-get install -y \
    libcublas12 libcublaslt12 libcudart12 libcufft11 \
    libcurand10 libcusolver11 libcusparse12 libnvrtc12 \
    libnvrtc-builtins12.0
```

### 5.（可選）設定 Gemini API

如果你想使用雙引擎辨識（Whisper + Gemini），需要設定 API Key：

```bash
# 方法一：環境變數
export GOOGLE_API_KEY="your-api-key-here"

# 方法二：寫入設定檔
echo "GOOGLE_API_KEY=your-api-key-here" >> ~/.hermes/.env
```

API Key 申請：https://aistudio.google.com/app/apikey

## 驗證安裝

```bash
# 測試 Whisper GPU
python -c "from faster_whisper import WhisperModel; m = WhisperModel('small', device='cuda', compute_type='float16'); print('✅ Whisper GPU 正常')"

# 測試 Gemini API（需要設定 API Key）
python gemini_transcribe.py --help
```

## 常見問題

### CUDA not available

```
WARNING: CUDA not available, will use CPU (much slower)
```

確認已安裝 CUDA runtime 庫和正確版本的 PyTorch。

### yt-dlp 下載失敗

```bash
# 更新 yt-dlp 到最新版本
pip install --upgrade yt-dlp
```

### Gemini API 429/503 錯誤

免費 tier 有每日請求限額。腳本會自動 fallback 到備用模型：

```
gemini-3.6-flash → gemini-3.5-flash-lite → gemini-2.0-flash
```

如果三個都失敗，只使用 Whisper 結果（校正量會增加）。