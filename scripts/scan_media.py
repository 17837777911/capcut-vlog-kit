"""扫描素材目录，生成 meta.json（idx / path / dur）

用法：
    python scan_media.py "H:\\DCIM" "G:\\DCIM" -o meta.json
"""
import argparse
import json
import os

from pymediainfo import MediaInfo

VIDEO_EXT = {".mp4", ".mov", ".m4v"}


def scan(folders):
    files = []
    for root_dir in folders:
        for dirpath, _, names in os.walk(root_dir):
            for n in names:
                if os.path.splitext(n)[1].lower() in VIDEO_EXT:
                    files.append(os.path.join(dirpath, n))
    files.sort()
    items = []
    for i, path in enumerate(files, 1):
        info = MediaInfo.parse(path)
        v = next((t for t in info.tracks if t.track_type == "Video"), None)
        if v is None or not v.duration:
            continue
        items.append({
            "idx": i,
            "path": path,
            "dur": round(float(v.duration) / 1000, 3),
            "w": v.width,
            "h": v.height,
            "mb": round(os.path.getsize(path) / 1024 / 1024, 1),
        })
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("-o", "--out", default="meta.json")
    args = ap.parse_args()

    items = scan(args.folders)
    total = sum(it["dur"] for it in items)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print(f"扫描 {len(items)} 个素材，总时长 {total / 60:.1f} 分钟 -> {args.out}")
    for it in items[:5]:
        print(f"  #{it['idx']:<3} {it['dur']:6.2f}s {it['w']}x{it['h']} {os.path.basename(it['path'])}")


if __name__ == "__main__":
    main()
