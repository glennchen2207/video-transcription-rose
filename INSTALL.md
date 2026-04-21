# Full Installation Guide (Windows + NVIDIA GPU)

Complete guide to set up the video transcription pipeline from scratch on Windows with an NVIDIA GPU.

## Prerequisites

- Windows 10/11
- NVIDIA GPU (e.g., GTX 1650 with 4GB VRAM)
- Python 3.9+ installed
- Internet connection

## Step 1: Install NVIDIA Driver

1. Go to https://www.nvidia.com/Download/index.aspx
2. Select your GPU model and download the latest driver
3. Install: run the `.exe` with silent mode: `<driver.exe> -s -noreboot`
4. Verify:
   ```powershell
   nvidia-smi
   ```
   Should show your GPU name and driver version.

## Step 2: Install CUDA Toolkit

1. Go to https://developer.nvidia.com/cuda-toolkit-archive
2. Download CUDA 12.5.1 (or latest 12.x):
   - Direct URL: `https://developer.download.nvidia.com/compute/cuda/12.5.1/local_installers/cuda_12.5.1_555.85_windows.exe`
   - **Note**: NVIDIA frequently changes URLs. If 404, try the archive page.
3. Install: `<cuda.exe> -s` (silent mode)
4. CUDA includes a bundled driver, but if yours is newer it will be skipped

**Important**: Install driver FIRST, then CUDA Toolkit.

## Step 3: Fix PATH

After CUDA install, add to system PATH if not already present:

```powershell
$cudaBin = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.5\bin"
$cudaLibnvvp = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.5\libnvvp"
$currentPath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
foreach ($p in @($cudaBin, $cudaLibnvvp)) {
    if (Test-Path $p -and $currentPath -notlike "*$p*") {
        $currentPath = $currentPath + ";" + $p
    }
}
[System.Environment]::SetEnvironmentVariable("Path", $currentPath, "Machine")
$env:Path = $env:Path + ";" + $cudaBin + ";" + $cudaLibnvvp
```

Verify:
```powershell
nvcc --version
nvidia-smi
```

## Step 4: Install PyTorch (CUDA version)

```bash
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124
```

**Note**: `cu124` means CUDA 12.4 and is compatible with CUDA 12.5 toolkit.

Verify:
```python
import torch
print("PyTorch:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())
print("Device:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "N/A")
```

Expected:
```
PyTorch: 2.6.0+cu124
CUDA available: True
Device: NVIDIA GeForce GTX 1650
```

## Step 5: Install Whisper + yt-dlp

```bash
pip install openai-whisper yt-dlp
```

## Step 6: Install ffmpeg

- **Windows**: `winget install ffmpeg` or download from https://ffmpeg.org/download.html
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt install ffmpeg`

## Step 7: Verify Everything

```bash
python -c "import whisper; print('Whisper OK')"
yt-dlp --version
ffmpeg -version | head -1
```

## Step 8: Test the Pipeline

```bash
python transcribe.py "https://www.facebook.com/share/v/XXXXX/" -l zh
```

## Troubleshooting

### nvidia-smi not found
Add to PATH: `C:\Program Files\NVIDIA Corporation\NVSMI` and `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.5\bin`

### CUDA not available in PyTorch
- Make sure you installed the CUDA version of PyTorch (`--index-url https://download.pytorch.org/whl/cu124`)
- Verify nvcuda.dll exists: `Test-Path C:\Windows\System32\nvcuda.dll`

### Out of Memory (OOM) with medium/large model
GTX 1650 only has 4GB VRAM. Use the `small` model (max recommended).

### Facebook video download fails
Some Facebook videos require login cookies:
```bash
yt-dlp --cookies-from-browser chrome "https://facebook.com/..."
python transcribe.py "https://facebook.com/..." --cookies-from-browser chrome
```

### CUDA download URL 404
NVIDIA regularly changes download URLs. Check https://developer.nvidia.com/cuda-toolkit-archive for current links.
