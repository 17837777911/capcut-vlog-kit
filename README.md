# capcut-vlog-kit

用代码生成剪映草稿，剪校园生活类 vlog。核心是 [SKILL.md](SKILL.md) 里的方法与参数规范，脚本是它的可执行实现。

## 目录

```
SKILL.md                剪辑方法、参数规范、API 速查、常见坑
scripts/scan_media.py   扫描素材目录 -> meta.json
scripts/make_voice.py   文案 -> edge-tts 配音
scripts/make_bgm.py     合成 BGM（66 BPM）
scripts/generate_1130.py 草稿生成范例（11/30 那条 60s 成片）
scripts/check_draft.py  草稿校验：无缝、无重叠、字幕排版
scripts/make_covers.py  封面图生成
```

## 快速开始

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

.\.venv\Scripts\python scripts\scan_media.py "H:\DCIM" -o meta.json
.\.venv314\Scripts\python scripts\make_voice.py
.\.venv\Scripts\python scripts\generate_1130.py
.\.venv\Scripts\python scripts\check_draft.py "草稿名"
```

配音需要单独的 Python 3.14 环境（新版 edge-tts），其余脚本跑在 3.8。
