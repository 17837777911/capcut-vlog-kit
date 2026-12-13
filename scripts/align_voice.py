"""用 faster-whisper 取配音的真实起止时间，替代按字数估算字幕时长

用法：
    python align_voice.py assets        # 目录下放 v1.mp3 / v2.mp3 ...
    python align_voice.py               # 默认 assets/

环境：.venv314 装 faster-whisper；国内需设 HF_ENDPOINT=https://hf-mirror.com
输出：voice_timing.json（每句 start/end/text + 总时长）
"""
import json
import os
import subprocess
import sys
import tempfile
import wave

import imageio_ffmpeg
import numpy as np
from faster_whisper import WhisperModel


def load_pcm(path):
    """用 ffmpeg 解码成 16k 单声道，绕开 PyAV 版本兼容问题"""
    wav = os.path.join(tempfile.gettempdir(), "asr16k.wav")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", path,
                    "-ac", "1", "-ar", "16000", wav],
                   capture_output=True, check=True, timeout=120)
    with wave.open(wav) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "assets"
    files = sorted(n for n in os.listdir(folder) if n.lower().endswith(".mp3"))
    if not files:
        print(f"{folder} 里没有 mp3")
        sys.exit(1)

    model = WhisperModel("small", device="cpu", compute_type="int8")
    out = {}
    for n in files:
        # initial_prompt 用简体中文，能压住繁体输出
        segs, info = model.transcribe(load_pcm(os.path.join(folder, n)), language="zh",
                                      initial_prompt="以下是简体中文普通话旁白。")
        items = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
                 for s in segs]
        out[n] = {"dur": round(info.duration, 3), "segments": items}
        print(f"{n}\t{info.duration:.2f}s\t{len(items)} 段")

    with open("voice_timing.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("saved voice_timing.json")


if __name__ == "__main__":
    main()
