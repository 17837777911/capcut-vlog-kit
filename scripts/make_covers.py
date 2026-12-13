"""生成抖音封面：1920x1080，左对齐大字 + 黑描边 + 小标签

改 CASES 里的 (文件名, 素材 idx, 取帧秒数, 两行主文案, 副文案, 右下角系列名)
"""
import json
import os
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.environ.get("JY_META", os.path.join(ROOT, "meta.json"))
OUT = os.path.join(ROOT, "covers")
os.makedirs(OUT, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()

FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_LIGHT = r"C:\Windows\Fonts\msyh.ttc"

by = {i["idx"]: i for i in json.load(open(META, encoding="utf-8"))}

CASES = [
    ("A_一个人也很爽", 2, 10.0, ["一个人", "也很爽"], "夜骑、超市、火锅，一个人也行", "一个人的大学 能有多爽"),
    ("B_份量是道难题", 19, 60.0, ["份量", "是道难题"], "一个人逛超市的日常", "一个人的大学 能有多爽"),
    ("C_没冰箱也要吃火锅", 27, 82.0, ["没冰箱", "也要吃火锅"], "宿舍做饭，主打一个将就", "一个人的大学 能有多爽"),
]


def gradient(width, height):
    """左侧压黑，保证白字对比度"""
    img = Image.new("L", (width, height), 0)
    px = img.load()
    for x in range(width):
        v = int(150 * max(0.0, 1 - x / (width * 0.72)) ** 1.6)
        for y in range(height):
            px[x, y] = v
    return img


def draw_text(d, xy, text, font, fill=(255, 255, 255), stroke=0, stroke_fill=(0, 0, 0)):
    d.text(xy, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)


for name, idx, ts, lines, sub, tag in CASES:
    src = by[idx]["path"]
    raw = os.path.join(OUT, f"_{name}_raw.jpg")
    subprocess.run([FF, "-y", "-ss", f"{ts:.2f}", "-i", src, "-frames:v", "1",
                    "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                    "-q:v", "2", raw], capture_output=True, timeout=120)

    im = Image.open(raw).convert("RGB")
    im = im.resize((1920, 1080), Image.LANCZOS)
    im.paste(Image.new("RGB", im.size, (10, 8, 6)), (0, 0), gradient(1920, 1080))
    d = ImageDraw.Draw(im)

    big = ImageFont.truetype(FONT_BOLD, 148)
    small = ImageFont.truetype(FONT_LIGHT, 42)
    tiny = ImageFont.truetype(FONT_LIGHT, 34)

    y = 250
    for ln in lines:
        draw_text(d, (112, y), ln, big, stroke=7)
        y += 168

    d.rectangle([112, y + 22, 112 + 96, y + 28], fill=(255, 255, 255))
    draw_text(d, (112, y + 52), sub, small, fill=(238, 232, 224), stroke=3)

    d.rectangle([112, 132, 112 + 8, 186], fill=(255, 96, 88))
    draw_text(d, (140, 132), "大学生 · 独处生活实录", tiny, fill=(245, 242, 238), stroke=3)

    tw = d.textlength(tag, font=tiny)
    draw_text(d, (1920 - 112 - tw, 966), tag, tiny, fill=(210, 205, 198), stroke=3)

    out = os.path.join(OUT, f"{name}.png")
    im.save(out, quality=95)
    os.remove(raw)
    print("saved", out)
