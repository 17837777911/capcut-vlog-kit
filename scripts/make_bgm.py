"""66BPM 流行向 lo-fi pop（C-G-Am-F），电钢+贝斯+拍手，输出 assets/bgm3.wav"""
import os
import wave

import numpy as np

SR = 44100
DUR = 110.0
N = int(SR * DUR)
rng = np.random.default_rng(23)

BPM = 66.0
BEAT = 60.0 / BPM
BAR = BEAT * 4

CHORDS = [
    (48, [60, 64, 67, 72]),
    (43, [59, 62, 67, 71]),
    (45, [57, 60, 64, 69]),
    (41, [57, 60, 65, 69]),
]


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def rhodes(freq, dur, amp=1.0):
    """FM 电钢，温暖圆润"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    idx = 2.6 * np.exp(-t * 5.2) + 0.35
    mod = np.sin(2 * np.pi * freq * 2 * t) * idx
    sig = np.sin(2 * np.pi * freq * t + mod)
    sig += 0.22 * np.sin(2 * np.pi * freq * 2 * t)
    env = np.minimum(1.0, t / 0.008) * np.exp(-t * 1.7)
    return amp * sig * env


def pluck(freq, dur, amp=1.0):
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k in (1, 2, 3):
        sig += (1.0 / k ** 1.5) * np.sin(2 * np.pi * freq * k * t) * np.exp(-t * (5 + 2 * k))
    env = np.minimum(1.0, t / 0.004)
    return amp * sig * env / 1.6


def bass(freq, dur, amp=1.0):
    n = int(SR * dur)
    t = np.arange(n) / SR
    env = (1 - np.exp(-t * 260)) * np.exp(-t * 1.4)
    return amp * (np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2 * t)) * env


def kick(amp=1.0):
    n = int(SR * 0.3)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 24) + 46
    ph = 2 * np.pi * np.cumsum(f) / SR
    return amp * np.sin(ph) * np.exp(-t * 15)


def clap(amp=1.0):
    n = int(SR * 0.18)
    t = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    env = np.exp(-t * 28) * (1 + 0.5 * np.exp(-((t - 0.012) ** 2) / 0.00002))
    return amp * noise * env


def hat(amp=1.0):
    n = int(SR * 0.04)
    t = np.arange(n) / SR
    noise = np.diff(rng.normal(0, 1, n), prepend=0)
    return amp * noise * np.exp(-t * 90)


L = np.zeros(N)
R = np.zeros(N)


def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    seg = sig[: j - i] * gain
    L[i:j] += seg * (0.5 - pan * 0.40)
    R[i:j] += seg * (0.5 + pan * 0.40)


bar = 0
t0 = 0.0
while t0 < DUR:
    root, notes = CHORDS[bar % 4]
    # 电钢和弦（每小节两次，第 2 拍反拍提前）
    for off, g in ((0.0, 0.20), (BEAT * 2 + BEAT * 0.5, 0.13)):
        for k, note in enumerate(notes):
            add(rhodes(midi_hz(note), 2.2, g), t0 + off, 1.0, -0.25 + 0.5 * (k % 2))
    # 分解点缀
    arp = [0, 2, 1, 3]
    for k, pi in enumerate(arp):
        add(pluck(midi_hz(notes[pi % 4] + 12), 1.8, 0.10),
            t0 + k * BEAT + BEAT * 0.5, 1.0, -0.30 + 0.60 * (k % 2))
    # 贝斯：根音 + 反拍
    add(bass(midi_hz(root), 1.5, 0.34), t0, 1.0)
    add(bass(midi_hz(root), 1.1, 0.22), t0 + BEAT * 2, 1.0)
    add(bass(midi_hz(root + 7), 0.7, 0.14), t0 + BEAT * 3.5, 1.0)
    # 鼓：轻四拍
    add(kick(0.16), t0, 1.0)
    add(kick(0.12), t0 + BEAT * 2, 1.0)
    add(clap(0.05), t0 + BEAT, 1.0, 0.1)
    add(clap(0.05), t0 + BEAT * 3, 1.0, -0.1)
    for k in range(8):
        add(hat(0.014 if k % 2 else 0.020), t0 + k * BEAT / 2, 1.0,
            0.28 if k % 2 else -0.28)
    bar += 1
    t0 += BAR

# 轻混响
rev = np.zeros(N)
for d, g in ((0.043, 0.22), (0.067, 0.15)):
    di = int(d * SR)
    rev[di:] += g * (L[:-di] + R[:-di])

left = L + 0.26 * rev
right = R + 0.26 * rev

# 柔和低通
a = 0.42
for _ in range(2):
    for ch in (left, right):
        for i in range(1, len(ch)):
            ch[i] = a * ch[i - 1] + (1 - a) * ch[i]

fi, fo = int(SR * 1.0), int(SR * 4.0)
left[:fi] *= np.linspace(0, 1, fi)
right[:fi] *= np.linspace(0, 1, fi)
left[-fo:] *= np.linspace(1, 0, fo)
right[-fo:] *= np.linspace(1, 0, fo)

peak = max(np.abs(left).max(), np.abs(right).max())
left = left / peak * 0.24
right = right / peak * 0.24

pcm = np.clip(np.stack([left, right], axis=1), -1, 1) * 32767
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(ROOT, "assets", "bgm3.wav")
os.makedirs(os.path.dirname(out), exist_ok=True)
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.astype("<i2").tobytes())
print("saved", out, DUR)
