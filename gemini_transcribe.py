#!/usr/bin/env python3
"""Gemini audio transcription script — called by video-transcription skill.
Usage: python gemini_transcribe.py <audio_path> [output_path] [model]

Reads GOOGLE_API_KEY or GEMINI_API_KEY from env or ~/.hermes/.env.
Falls back through gemini-3.6-flash → gemini-3.5-flash-lite → gemini-2.0-flash.
⚠️ gemini-2.5-flash is 404 (deprecated since 2026-07), removed from chain.
⚠️ gemini-2.5-pro removed from chain (free tier quota often 0, not cost-effective).
"""
import base64, json, os, sys, time, urllib.request, ssl

def get_api_key():
    key = os.environ.get("GOOGLE_API_KEY", "") or os.environ.get("GEMINI_API_KEY", "")
    if not key:
        # Try multiple .env locations (Windows native: AppData\Local\hermes, WSL2: ~/.hermes)
        env_candidates = [
            os.path.expanduser("~/.hermes/.env"),
            os.path.join(os.environ.get("HERMES_HOME", ""), ".env"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes", ".env"),
        ]
        env_path = None
        for p in env_candidates:
            if p and os.path.exists(p):
                env_path = p
                break
        if env_path:
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("GOOGLE_API_KEY="):
                        key = line.split("=", 1)[1].strip()
                        break
                    elif line.startswith("GEMINI_API_KEY="):
                        key = line.split("=", 1)[1].strip()
                        break
    return key

def main():
    if len(sys.argv) < 2:
        print("Usage: python gemini_transcribe.py <audio_path> [output_path] [model]")
        sys.exit(1)

    audio_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "/tmp/gemini_result.txt"
    first_model = sys.argv[3] if len(sys.argv) > 3 else "gemini-3.6-flash"

    API_KEY = get_api_key()
    if not API_KEY:
        print("ERROR: No API key found!", flush=True)
        with open(output_path, "w") as f:
            f.write("ERROR: No API key found!\n")
        sys.exit(1)

    with open(audio_path, "rb") as f:
        audio_data = base64.b64encode(f.read()).decode("utf-8")

    file_size = os.path.getsize(audio_path)
    print(f"Audio: {audio_path} ({file_size/1024/1024:.2f} MB)", flush=True)

    # Determine MIME type from extension
    ext = os.path.splitext(audio_path)[1].lower()
    mime_map = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4",
                ".ogg": "audio/ogg", ".flac": "audio/flac", ".webm": "audio/webm"}
    mime_type = mime_map.get(ext, "audio/mpeg")

    models = [first_model]
    for m in ["gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-2.0-flash"]:
        if m not in models:
            models.append(m)

    prompt_text = ("請將上傳的音訊檔案完整轉錄為繁體中文逐字稿。\n\n"
                   "要求：\n1. 使用繁體中文（台灣用語）\n"
                   "2. 標記任何不確定的專有名詞，用 [?] 標記\n"
                   "3. 完整逐字稿，不要省略任何內容")

    result_text = None
    used_model = None

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    for model in models:
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{model}:generateContent?key={API_KEY}")
        payload = {
            "contents": [{"parts": [
                {"inline_data": {"mime_type": mime_type, "data": audio_data}},
                {"text": prompt_text}
            ]}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 65536},
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
            ]
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        print(f"Trying {model}...", flush=True)
        t0 = time.time()

        try:
            with urllib.request.urlopen(req, context=ctx, timeout=300) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                elapsed = time.time() - t0
                print(f"{model} responded in {elapsed:.1f}s", flush=True)

                if "candidates" in result and result["candidates"]:
                    candidate = result["candidates"][0]
                    finish_reason = candidate.get("finishReason", "UNKNOWN")
                    print(f"finishReason: {finish_reason}", flush=True)

                    if finish_reason == "PROHIBITED_CONTENT":
                        print(f"{model}: PROHIBITED_CONTENT, trying next", flush=True)
                        continue

                    if "content" in candidate and "parts" in candidate["content"]:
                        result_text = candidate["content"]["parts"][0]["text"]
                        used_model = model
                        break
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            print(f"{model}: HTTP {e.code} - {body[:200]}", flush=True)
            if e.code in (429, 503):
                print(f"  Retrying after 15s...", flush=True)
                time.sleep(15)
                try:
                    req2 = urllib.request.Request(
                        url,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"}
                    )
                    with urllib.request.urlopen(req2, context=ctx, timeout=300) as resp2:
                        result = json.loads(resp2.read().decode("utf-8"))
                        elapsed = time.time() - t0
                        print(f"{model} retry succeeded in {elapsed:.1f}s", flush=True)
                        if "candidates" in result and result["candidates"]:
                            candidate = result["candidates"][0]
                            if "content" in candidate and "parts" in candidate["content"]:
                                result_text = candidate["content"]["parts"][0]["text"]
                                used_model = model
                                break
                except Exception as e2:
                    print(f"{model} retry failed: {e2}", flush=True)
            continue
        except Exception as e:
            print(f"{model}: {e}", flush=True)
            continue

    if result_text:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"Model: {used_model}\n")
            f.write(f"Audio: {file_size/1024/1024:.2f} MB\n")
            f.write("=" * 60 + "\n")
            f.write(result_text + "\n")
        print(f"DONE - saved to {output_path}", flush=True)
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("ERROR: All Gemini models failed\n")
        print("ERROR: All models failed!", flush=True)
        sys.exit(1)

if __name__ == "__main__":
    main()