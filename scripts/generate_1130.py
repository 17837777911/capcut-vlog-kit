"""11/30「一个人的大学，能有多爽」横屏 v10（爆款版，60s）

开头强化：受众标签 + 利益点主张；第三版流行向 lo-fi pop；章节标签 + 描边字幕。
这是完整成片的实现范例：换项目时改 GROUPS / VOICE_TEXT / ENDING 即可。

若存在 voice_timing.json（align_voice.py 产出），字幕按识别出的真实起止对齐；
否则退回「音频时长 + 呼吸留白」估算。

可用环境变量 DRAFT_NAME 覆盖草稿名（自检时避免覆盖正式草稿）。
"""
import json
import math
import os
import subprocess
import wave

import imageio_ffmpeg
import pyJianYingDraft as d
from pymediainfo import MediaInfo
from pyJianYingDraft import trange

BASE = os.path.dirname(os.path.abspath(__file__))
META = os.environ.get("JY_META", os.path.join(BASE, "..", "meta.json"))
DRAFT_ROOT = os.path.join(os.environ.get("LOCALAPPDATA", ""), "JianyingPro", "User Data",
                          "Projects", "com.lveditor.draft")
DRAFT_NAME = os.environ.get("DRAFT_NAME", "11-30_一个人的大学能有多爽_v10_爆款版")

W, H, FPS = 1920, 1080, 30
BEAT = 60 / 66
WARM = d.FilterType.云暖
FADE = d.TransitionType.叠化
TITLE_FONT = d.FontType.SourceHanSerifCN_Light
BOLD_FONT = d.FontType.SourceHanSansCN_Bold
BODY_FONT = d.FontType.SourceHanSansCN_Light

GROUPS = [
    {"vk": "v1", "shots": [(1, 2.0, 1), (2, 10.0, 1), (2, 22.0, 1)]},
    {"vk": "v2a", "trans": 0.7,
     "shots": [(3, 0.0, 1), (3, 10.0, 1), (3, 25.0, 1.2)]},
    {"vk": "v3", "trans": 0.6, "shots": [(3, 42.0, 1), (4, 0.0, 1), (4, 6.0, 1.3)]},
    {"sub": "一个人逛超市，份量是道难题", "trans": 0.5, "emoji": "🛒", "shots": [(6, 18.0, 1)]},
    {"vk": "v4", "shots": [(8, 10.0, 1), (10, 8.0, 1), (12, 6.0, 1)]},
    {"vk": "v5", "shots": [(13, 5.0, 1), (14, 12.0, 1)]},
    {"vk": "v7", "shots": [(15, 1.0, 1), (20, 5.0, 1.3), (21, 1.0, 1), (22, 1.0, 1)]},
    {"vk": "v9", "shots": [(23, 5.0, 1), (25, 6.0, 1), (27, 20.0, 1.2)]},
    {"vk": "v10", "shots": [(29, 28.0, 1), (28, 70.0, 1)]},
    {"vk": "v11", "end": True, "shots": [(29, 36.0, 1), (29, 40.0, 1)]},
    {"vk": "v12", "trans": 0.7, "shots": [(29, 42.0, 1), (28, 82.0, 1)]},
]
VOICE_TEXT = {
    "v1": "别人都在结伴的时候，我反而越来越喜欢一个人。",
    "v2a": "还没开始逛，先被这股香味勾了过去。",
    "v2": "一份烤面筋，加辣，不用问谁的意见。",
    "v3": "拿到手里还是烫的，这种小满足，一个人也能有。",
    "v4": "一盒肥牛卷，够三四个人吃，可我只想涮一顿。",
    "v5": "蔬菜更夸张，一把就是一顿半，宿舍还没有冰箱。",
    "v6": "挑来挑去，最后拎回去的，还是一大袋。",
    "v7": "结账的时候才发现，一个人生活，连份量都要慢慢适应。",
    "v8": "回去的路上，风有点凉，心里却是松的。",
    "v9": "回到宿舍，全下锅了，吃不完就明天再吃。",
    "v10": "一个人吃饭，也要认认真真的。",
    "v11": "把一个人的日子，过成自己喜欢的样子。",
    "v12": "不知道其他大学生，他们的大学生活，又是什么样子的呢？",
}
VFILE = {
    "v1": "1130b_v1", "v2a": "1130b_v2a", "v2": "1130b_v2", "v3": "1130b_v3",
    "v4": "1130c_v4n", "v5": "1130c_v5n", "v6": "1130c_v6n", "v7": "1130c_v7n",
    "v8": "1130b_v8", "v9": "1130c_v9n", "v10": "1130b_v10", "v11": "1130b_v11",
    "v12": "1130b_v12",
}
ENDING = "不必非要结伴\n一个人也能把校园日子过舒服\n慢慢走，好好吃饭，好好生活"


def adur(path):
    """音频真实时长（秒）"""
    return float(next(t.duration for t in MediaInfo.parse(path).tracks
                      if t.track_type == "Audio")) / 1000


def make_ding(path):
    """合成一声音效（880/1320/1760Hz 衰减包络）"""
    sr = 44100
    frames = bytearray()
    for i in range(int(sr * 0.7)):
        t = i / sr
        env = math.exp(-5 * t) * min(1.0, t / 0.01)
        v = 0.5 * env * (math.sin(2 * math.pi * 880 * t) * 0.6
                         + math.sin(2 * math.pi * 1320 * t) * 0.25
                         + math.sin(2 * math.pi * 1760 * t) * 0.15)
        frames += int(max(-1, min(1, v)) * 32767).to_bytes(2, "little", signed=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))


items = json.load(open(META, encoding="utf-8"))
by_idx = {it["idx"]: it for it in items}
used = {idx for g in GROUPS for (idx, _, _) in g["shots"]}
miss_src = [by_idx[i]["path"] for i in sorted(used) if not os.path.exists(by_idx[i]["path"])]
assert not miss_src, ("源素材离线，请插好盘后重试：\n"
                      + "\n".join(miss_src[:5]) + (f"\n… 共 {len(miss_src)} 个" if len(miss_src) > 5 else ""))
vpath = {k: os.path.join(BASE, "..", "assets", f"{VFILE[k]}.mp3") for k in VOICE_TEXT}
missing = [p for p in vpath.values() if not os.path.exists(p)]
bgm_src = os.path.join(BASE, "..", "assets", "bgm3.wav")
if not os.path.exists(bgm_src):
    missing.append(bgm_src)
assert not missing, "素材缺失：\n" + "\n".join(missing)
voices = {k: adur(p) for k, p in vpath.items()}

# 若跑过 align_voice.py，用语音识别的真实起止时间对齐字幕；没有则退回按音频时长估算
TIMING = {}
timing_path = os.path.join(BASE, "..", "voice_timing.json")
if os.path.exists(timing_path):
    with open(timing_path, encoding="utf-8") as f:
        for name, v in json.load(f).items():
            TIMING[os.path.splitext(name)[0]] = v
    print("已载入 voice_timing.json，字幕按识别时间对齐")

GRID = BEAT / 2          # 半拍网格，切点更密
PAD = 0.35               # 配音后的呼吸留白
END_PAD = 3.5            # 金句字幕需要的额外时长
MIN_SHOT = 3 * GRID      # 单镜最短 1.36s

for g in GROUPS:
    if g.get("vk"):
        need = voices[g["vk"]] + PAD + (END_PAD if g.get("end") else 0)
        dur = max(3 * GRID, math.ceil(need / GRID) * GRID)
        ws = [s[2] for s in g["shots"]]
        tot = sum(ws)
        durs = [max(MIN_SHOT, round(dur * w / tot / GRID) * GRID) for w in ws]
        durs[-1] += dur - sum(durs)
        while durs[-1] < MIN_SHOT:
            shift = MIN_SHOT - durs[-1]
            durs[-1] += shift
            durs[0] -= shift
        assert durs[0] >= MIN_SHOT, f"{g.get('vk')} 镜头过多，最短镜被压缩到 {durs[0]:.2f}s"
        g["durs"] = durs
    else:
        need = 2.2 * len(g["shots"])
        dur = max(3 * GRID, math.ceil(need / GRID) * GRID)
        n = len(g["shots"])
        first = max(MIN_SHOT, round(dur / n / GRID) * GRID)
        g["durs"] = [first] * (n - 1) + [dur - first * (n - 1)]
    for (idx, src, _), dd in zip(g["shots"], g["durs"]):
        assert src + dd <= by_idx[idx]["dur"], f"#{idx} 越界 {src}+{dd}>{by_idx[idx]['dur']}"

total = sum(sum(g["durs"]) for g in GROUPS)
print("total", round(total, 2), "shots", sum(len(g["shots"]) for g in GROUPS))

bgm_out = os.path.join(BASE, "..", "assets", "bgm_final.wav")
r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-stream_loop", "2",
                    "-i", bgm_src,
                    "-t", f"{total + 0.5:.3f}", "-c:a", "pcm_s16le", bgm_out],
                   capture_output=True, timeout=180)
assert r.returncode == 0 and os.path.exists(bgm_out), f"BGM 生成失败: {r.stderr[-300:]}"
ding = os.path.join(BASE, "..", "assets", "sfx_ding.wav")
make_ding(ding)

folder = d.DraftFolder(DRAFT_ROOT)
script = folder.create_draft(DRAFT_NAME, W, H, FPS, allow_replace=True)
script.append_track(d.TrackSpec(d.TrackType.video, "主画面"))

cursor_us = 0
shot_idx = 0
last_seg = None
vmat = {}
for g in GROUPS:
    g["start"] = cursor_us / 1e6
    for (idx, src, _), dd in zip(g["shots"], g["durs"]):
        dur_us = int(round(dd * 1e6))
        dur = dur_us / 1e6
        start = cursor_us / 1e6
        if idx not in vmat:
            vmat[idx] = d.VideoMaterial(by_idx[idx]["path"])
        seg = d.VideoSegment(vmat[idx],
                             trange(f"{start:.6f}s", f"{dur:.6f}s"),
                             source_timerange=trange(f"{src:.3f}s", f"{dur:.6f}s"),
                             volume=0.22, clip_settings=d.ClipSettings())
        seg.add_filter(WARM, 45)
        for prop, val in ((d.KeyframeProperty.contrast, 0.10),
                          (d.KeyframeProperty.saturation, -0.12),
                          (d.KeyframeProperty.brightness, 0.02)):
            seg.add_keyframe(prop, "0s", val)
            seg.add_keyframe(prop, f"{dur:.6f}s", val)
        if shot_idx % 2 == 0:
            seg.add_keyframe(d.KeyframeProperty.uniform_scale, "0s", 1.0)
            seg.add_keyframe(d.KeyframeProperty.uniform_scale, f"{dur:.6f}s", 1.06)
        else:
            seg.add_keyframe(d.KeyframeProperty.uniform_scale, "0s", 1.06)
            seg.add_keyframe(d.KeyframeProperty.uniform_scale, f"{dur:.6f}s", 1.0)
        if shot_idx == 0:
            seg.add_fade("0.25s", "0s")
        else:
            seg.add_transition(FADE, duration=f"{g.get('trans', 0.35):.2f}s")
        script.add_segment(seg)
        last_seg = seg
        cursor_us += dur_us
        shot_idx += 1
    g["end_t"] = cursor_us / 1e6

last_seg.add_fade("0s", "1.4s")

bgm_track = script.append_track(d.TrackSpec(d.TrackType.audio, "BGM"))
bgm = d.AudioSegment(bgm_out, trange("0s", f"{total:.6f}s"), volume=0.20)
bgm.add_fade("1.2s", "3.0s")
script.add_segment(bgm, bgm_track)

voice_track = script.append_track(d.TrackSpec(d.TrackType.audio, "旁白"))
sfx_track = script.append_track(d.TrackSpec(d.TrackType.audio, "音效"))
spans = []
for g in GROUPS:
    if g.get("vk"):
        st = g["start"] + 0.15
        script.add_segment(d.AudioSegment(vpath[g["vk"]],
                                          trange(f"{st:.6f}s", f"{voices[g['vk']]:.6f}s"),
                                          volume=1.0), voice_track)
        spans.append((st, st + voices[g["vk"]]))
spans.sort()
for a, b in zip(spans, spans[1:]):
    assert a[1] <= b[0] + 0.001, f"配音重叠 {a} {b}"

title_track = script.append_track(d.TrackSpec(d.TrackType.text, "标题"))
tag_track = script.append_track(d.TrackSpec(d.TrackType.text, "受众标签"))
chip_track = script.append_track(d.TrackSpec(d.TrackType.text, "章节标签"))
decor_track = script.append_track(d.TrackSpec(d.TrackType.text, "装饰线上"))
decor_track2 = script.append_track(d.TrackSpec(d.TrackType.text, "装饰线下"))
text_track = script.append_track(d.TrackSpec(d.TrackType.text, "字幕"))
sticker_track = script.append_track(d.TrackSpec(d.TrackType.text, "贴纸"))

SHADOW_PX = 14
LAYOUT = []
BODY_BORDER = d.TextBorder(alpha=0.42, color=(0.0, 0.0, 0.0), width=12)


def add_text(text, start, end, size, y, x=0.0, bold=False, font=None, track=None,
             spacing=1.5, lspacing=8, width=0.8, alpha=1.0, border=None,
             shadow_px=SHADOW_PX, shadow_alpha=0.5,
             intro=None, intro_dur="0.40s"):
    style = d.TextStyle(size=size, bold=bold, alpha=alpha, color=(1.0, 1.0, 1.0),
                        align=1, letter_spacing=spacing, line_spacing=lspacing,
                        max_line_width=width)
    shadow = d.TextShadow(alpha=shadow_alpha, color=(0.0, 0.0, 0.0),
                          diffuse=shadow_px, distance=3, angle=-45)
    seg = d.TextSegment(text, trange(f"{start:.3f}s", f"{end - start:.3f}s"),
                        font=font or BODY_FONT, style=style, shadow=shadow,
                        border=border,
                        clip_settings=d.ClipSettings(transform_x=x, transform_y=y))
    if intro is not None:
        seg.add_animation(intro, duration=intro_dur)
    script.add_segment(seg, track or text_track)
    rows = text.split("\n")
    w = max(len(r) for r in rows) * size * 5.5
    h = (size * 5.5 * len(rows) + lspacing * (len(rows) - 1)) + shadow_px * 2
    LAYOUT.append({"t0": start, "t1": end, "y": y, "x": x,
                   "hy": h / 2 / (H / 2), "hx": w / 2 / (W / 2),
                   "text": text.replace("\n", " / ")[:12]})


GOLD = next(g for g in GROUPS if g.get("vk") == "v11")

# 开头三层：受众标签 -> 主标题 -> 旁白字幕
add_text("大学生 · 独处生活实录", 0.10, 4.10, 6.0, 0.41, bold=True,
         font=BOLD_FONT, track=tag_track, spacing=3,
         intro=d.TextIntro.向右擦除, intro_dur="0.60s")
add_text("一个人的大学\n能有多爽", 0.22, 4.10, 14.0, 0.08, bold=True,
         font=BOLD_FONT, track=title_track, spacing=2, lspacing=14,
         intro=d.TextIntro.弹入, intro_dur="0.60s")


def gstart(vk):
    return next(g["start"] for g in GROUPS if g.get("vk") == vk)


# 章节标签：固定在左上，全片同一坐标
for label, st in (("01 · 一个人的晚饭", gstart("v2a")),
                  ("02 · 买菜的份量", gstart("v4")),
                  ("03 · 一个人的火锅", gstart("v9"))):
    add_text(label, st + 0.1, st + 3.9, 4.8, 0.42, x=-0.62, bold=True,
             font=BOLD_FONT, track=chip_track, spacing=3, alpha=0.95,
             shadow_px=10, shadow_alpha=0.45,
             intro=d.TextIntro.向右擦除, intro_dur="0.45s")

for g in GROUPS:
    if g.get("vk"):
        st = g["start"] + 0.15
        tim = TIMING.get(VFILE[g["vk"]])
        if tim and tim.get("segments"):
            # 识别出的首句起点 / 末句终点，前留 40ms、后留 300ms
            sub_start = max(g["start"], st + tim["segments"][0]["start"] - 0.04)
            sub_end = min(g["end_t"] - 0.12, st + tim["segments"][-1]["end"] + 0.30)
        else:
            sub_start = st
            sub_end = min(g["end_t"] - 0.12, st + voices[g["vk"]] + 0.45)
        add_text(VOICE_TEXT[g["vk"]], sub_start, sub_end, 7.5, -0.27, border=BODY_BORDER,
                 intro=d.TextIntro.向上滑动, intro_dur="0.35s")
    elif g.get("sub"):
        add_text(g["sub"], g["start"] + 0.2, g["end_t"] - 0.15, 7.5, -0.27,
                 border=BODY_BORDER, intro=d.TextIntro.向上滑动, intro_dur="0.35s")
    if g.get("emoji"):
        add_text(g["emoji"], g["start"] + 0.2, g["end_t"] - 0.1, 15, 0.27,
                 track=sticker_track, shadow_alpha=0.35)

# 结尾金句：上下细装饰线 + 逐行露出
GOLD_LEN = 3.1
end_start = GOLD["end_t"] - GOLD_LEN - 0.2
add_text(ENDING, end_start, GOLD["end_t"] - 0.2, 8.5, -0.08, font=TITLE_FONT,
         track=title_track, spacing=2, lspacing=12, alpha=0.98,
         intro=d.TextIntro.向上露出, intro_dur="0.60s")
add_text("———————————", end_start + 0.05, GOLD["end_t"] - 0.25, 4.0, 0.16,
         x=0.0, track=decor_track, spacing=2, alpha=0.42, shadow_px=0,
         shadow_alpha=0.0, intro=d.TextIntro.向右擦除, intro_dur="0.70s")
add_text("———————————", end_start + 0.05, GOLD["end_t"] - 0.25, 4.0, -0.34,
         x=0.0, track=decor_track2, spacing=2, alpha=0.42, shadow_px=0,
         shadow_alpha=0.0, intro=d.TextIntro.向右擦除, intro_dur="0.70s")

# 排版自检：时间相交 + 水平区间相交，垂直净空不得小于 20px
MIN_GAP = 0.02
issues = []
for i in range(len(LAYOUT)):
    for j in range(i + 1, len(LAYOUT)):
        a, b = LAYOUT[i], LAYOUT[j]
        if a["t0"] >= b["t1"] or b["t0"] >= a["t1"]:
            continue
        if abs(a["x"] - b["x"]) >= a["hx"] + b["hx"]:
            continue
        gap = abs(a["y"] - b["y"]) - a["hy"] - b["hy"]
        if gap < MIN_GAP:
            issues.append(f'{a["text"]} <-> {b["text"]} gap={gap:.3f}')
print("字幕排版检查:", "通过" if not issues else f"{len(issues)} 处冲突")
for it in issues:
    print("  冲突", it)
assert not issues, "存在字幕重叠"

for st in (0.10, end_start):
    script.add_segment(d.AudioSegment(ding, trange(f"{st:.3f}s", "0.7s"), volume=0.35), sfx_track)

script.save()
print("saved", os.path.join(DRAFT_ROOT, DRAFT_NAME))
for g in GROUPS:
    print(f"  {g['start']:6.2f}-{g['end_t']:6.2f} [{len(g['shots'])}镜] "
          f"trans={g.get('trans', 0.35)} {g.get('vk') or g.get('sub')}")
