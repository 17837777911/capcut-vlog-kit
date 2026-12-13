---
name: capcut-vlog-editor
description: 用 pyJianYingDraft + edge-tts 生成剪映草稿，剪校园生活/日常 vlog（按拍摄日时间线、AI 旁白、卡点、调色、字幕排版、封面）。当用户要求剪辑视频、生成剪映草稿、按日期批量出片、做有网感的短视频、或提到"百万剪辑师水平""卡点""旁白""一键出片"时使用。
---

# 剪映 vlog 自动化剪辑

把原始素材变成可直接在剪映里打开、微调、导出的草稿。核心原则：**先定 BGM 拍点，再定镜头时长，最后用配音真实时长回填**，不要凭感觉卡时长。

## 环境

```powershell
python -m venv .venv                      # Python 3.8
.\.venv\Scripts\pip install pyJianYingDraft==0.3.1 pymediainfo imageio-ffmpeg Pillow numpy

python -m venv .venv314                   # Python 3.14，旧版 edge-tts 会 403
.\.venv314\Scripts\pip install edge-tts auto-editor faster-whisper imageio-ffmpeg
```

剪映草稿目录（Windows）：

```
C:\Users\<用户名>\AppData\Local\JianyingPro\User Data\Projects\com.lveditor.draft
```

脚本在 `scripts/`。

## 流程

0. **粗剪摸底（auto-editor）**：先看素材里有多少废段，不产出文件
   ```powershell
   auto-editor "素材.mp4" --preview          # 只统计，会切掉多少
   auto-editor "素材.mp4" -ex json --no-open # 导出时间线，不重编码
   ```
   默认模式会重新编码并新出文件（画质有损），4K 原始素材只用来摸底，不要用它出成片。
1. **扫描素材**：`python scripts/scan_media.py "H:\DCIM" "G:\DCIM" -o meta.json`
   输出 `{idx, path, dur}`，idx 从 1 开始，与分镜表编号一一对应。
2. **抽帧看内容**：每段取首帧拼 contact sheet，按画面写主题和文案。不要按文件名猜内容。
3. **写配音**：`python scripts/make_voice.py`，用 pymediainfo 读真实时长，不估算。
4. **校准字幕时间轴**：`python scripts/align_voice.py assets` → `voice_timing.json`
   faster-whisper 识别每句真实起止；生成脚本检测到该文件就按它对齐字幕，没有则退回按时长估算。
   国内必须先设 `HF_ENDPOINT=https://hf-mirror.com`，否则模型下不下来。
5. **生成草稿**：`python scripts/generate_1130.py`（范例，按项目改 GROUPS）。
6. **校验**：`python scripts/check_draft.py "草稿名"`。
7. **导出**：1080P / 30fps / H.264 / 码率「更高」。

## 参数规范（已验证）

| 项 | 值 |
|---|---|
| 画布 | 1920×1080 横屏，不裁剪，画面铺满；用户要竖屏才改 1080×1920 |
| 滤镜 | 云暖 45 |
| 调色关键帧 | contrast +0.10 / saturation −0.12 / brightness +0.02（首尾同值） |
| 音乐 | 66 BPM，一拍 0.909s，切点落在半拍网格 0.4545s |
| 单镜时长 | 最短 1.36s（3 半拍），常规 1.8–2.7s |
| 转场 | 叠化 0.35s 常规；进门/重音处 0.5–0.7s |
| 运镜 | 奇偶镜交替 1.00→1.06 缓推 / 1.06→1.00 缓拉 |
| 旁白 | zh-CN-YunxiNeural，rate −4%，pitch 0，音量 1.0 |
| BGM | 音量 0.20，淡入 1.2s；视频原声 0.22 |
| 字幕 | 白字 7.5 号 + 42% 黑描边 + 轻阴影，字距 1.5，y = −0.27 |
| 标题 | 思源黑体 Bold，主标题 14 号；章节标签 4.8 号，左上 x=−0.62 |

## 时长分配

```
need   = 配音时长 + 0.35（呼吸留白）
总镜长 = ceil(need / 0.4545) * 0.4545
每镜时长 = 按权重分配后四舍五入到半拍，最后一镜吸收误差
```

金句段额外留 3.5s 给字幕阅读。每组时长必须 ≥ 该组配音，脚本里有断言。

## API 速查（pyJianYingDraft 0.3.1）

```python
script = d.DraftFolder(ROOT).create_draft(name, 1920, 1080, 30, allow_replace=True)
script.append_track(d.TrackSpec(d.TrackType.video, "主画面"))
seg = d.VideoSegment(mat, trange(start, dur), source_timerange=trange(src, dur), volume=0.22)
seg.add_filter(d.FilterType.云暖, 45)
seg.add_keyframe(d.KeyframeProperty.contrast, "0s", 0.10)
seg.add_fade("0.25s", "0s")
seg.add_transition(d.TransitionType.叠化, duration="0.35s")

d.AudioSegment(path, trange(start, dur), volume=1.0)
d.TextSegment(text, trange(start, dur), font=..., style=d.TextStyle(...),
              shadow=d.TextShadow(...), border=d.TextBorder(alpha=0.42, width=12),
              clip_settings=d.ClipSettings(transform_x=x, transform_y=y))
seg.add_animation(d.TextIntro.向上滑动, duration="0.35s")
```

文字动画可用：`向右擦除`、`弹入`、`向上滑动`、`向上露出`。

## 字幕排版自检

把字号、行数、行距、阴影扩散换算成实际高度，对**时间相交且水平区间相交**的文字两两比对，垂直净空 < 20px 即报错。少了水平判断会把左上章节标签误判成重叠。

## 坑

- 草稿被剪映打开并保存后会变成加密格式，脚本读不了；先关草稿再跑，或改验导出的 MP4。
- 素材盘拔出后剪映里画面变黑（草稿只存路径）。生成脚本必须先做存在性预检。
- 导出码率会被剪映记住：1080p 用 12 Mbps 导夜景会糊，必须选「更高」或自定义 25 Mbps；草稿 30fps 就不要导出 60fps。
- 剪映占用草稿时 `allow_replace` 会 PermissionError，批量生成用唯一草稿名。
- 4K HEVC 抽帧用 imageio-ffmpeg，并行 3 线程、单帧超时 45s。
- 素材盘剩余 < 1GB 时不要往该盘导出。
- **faster-whisper 三连坑**：Hugging Face 在国内连不上，必须设 `HF_ENDPOINT=https://hf-mirror.com`；PyAV 19 移除了 `metadata_errors` 参数，直接喂文件路径会 TypeError，改用 ffmpeg 解成 16k 单声道 PCM 数组；默认输出繁体，`initial_prompt` 写「以下是简体中文普通话旁白」可压回简体。
- **auto-editor 默认重编码**，输出体积变小、画质有损，只适合摸底和粗看；要保画质就用 `-ex json` 导时间线。
