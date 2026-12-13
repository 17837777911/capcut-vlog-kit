"""校验剪映草稿：视频轨无缝、同轨不重叠、字幕排版不重叠

用法：
    python check_draft.py "草稿名"
"""
import json
import os
import sys

DRAFT_ROOT = os.path.join(os.environ.get("LOCALAPPDATA", ""), "JianyingPro", "User Data",
                          "Projects", "com.lveditor.draft")
if len(sys.argv) < 2:
    print("用法: python check_draft.py \"草稿名\"")
    sys.exit(1)
name = sys.argv[1]
path = os.path.join(DRAFT_ROOT, name, "draft_content.json")

if not os.path.exists(path):
    print(f"[错误] 草稿不存在: {path}")
    sys.exit(1)

with open(path, "rb") as f:
    head = f.read(1)
if head != b"{":
    print(f"[跳过] 「{name}」已被剪映加密，无法解析内部结构。")
    print("       处理方式：在剪映里关闭该草稿再重新运行；或改为校验导出的 MP4。")
    sys.exit(0)

with open(path, encoding="utf-8") as f:
    d = json.load(f)
tracks = d["tracks"]
fail = 0

# 1. 视频轨无缝
v = sorted((s["target_timerange"]["start"], s["target_timerange"]["duration"])
           for t in tracks if t["type"] == "video" for s in t["segments"])
if v:
    gaps = [(v[i][0] + v[i][1] - v[i + 1][0]) / 1e6 for i in range(len(v) - 1)]
    print(f"视频段 {len(v)}，总长 {(v[-1][0] + v[-1][1]) / 1e6:.2f}s，"
          f"缝隙 {min(gaps):.3f}~{max(gaps):.3f}s")
    bad = [g for g in gaps if abs(g) > 0.002]
    if bad:
        fail += 1
        print(f"  [问题] 存在 {len(bad)} 处断点/重叠")

# 2. 同轨时间不重叠
for t in tracks:
    segs = sorted((s["target_timerange"]["start"], s["target_timerange"]["duration"])
                  for s in t["segments"])
    for (a1, d1), (a2, _) in zip(segs, segs[1:]):
        if a1 + d1 > a2 + 2000:
            fail += 1
            print(f"  [问题] 轨道「{t.get('name', t['type'])}」时间重叠 @{a1 / 1e6:.2f}s")

# 3. 字幕排版
mats = {m["id"]: m for m in d["materials"]["texts"]}
rows = []
for t in tracks:
    if t["type"] != "text":
        continue
    for s in t["segments"]:
        m = mats[s["material_id"]]
        c = json.loads(m["content"]) if isinstance(m["content"], str) else m["content"]
        st = c["styles"][0]
        size = float(st.get("size", 8))
        txt = c.get("text", "")
        shadow = (st.get("shadows") or [{}])[0].get("diffuse", 0) or 0
        lines = txt.count("\n") + 1
        a = s["target_timerange"]["start"] / 1e6
        b = a + s["target_timerange"]["duration"] / 1e6
        rows.append(dict(a=a, b=b, x=s["clip"]["transform"]["x"],
                         y=s["clip"]["transform"]["y"], size=size, lines=lines,
                         h=(size * 5.5 * lines + float(m.get("line_spacing", 0) or 0) * (lines - 1)) / 2 + float(shadow),
                         w=max(len(r) for r in txt.split("\n")) * size * 5.5 / 2,
                         txt=txt.replace("\n", " / ")[:14]))
rows.sort(key=lambda r: r["a"])
conf = 0
for i in range(len(rows)):
    for j in range(i + 1, len(rows)):
        p, q = rows[i], rows[j]
        if p["a"] >= q["b"] or q["a"] >= p["b"]:
            continue
        if abs(p["x"] - q["x"]) * 960 >= p["w"] + q["w"]:
            continue
        gap = abs(p["y"] - q["y"]) - (p["h"] + q["h"]) / 540
        if gap < 0.02:
            conf += 1
            print(f"  冲突 {p['txt']} <-> {q['txt']} gap={gap:.3f}")
print(f"文字段 {len(rows)}，排版冲突 {conf}")
fail += 1 if conf else 0

print("结论：", "通过" if not fail else f"{fail} 项需要处理")
sys.exit(1 if fail else 0)
