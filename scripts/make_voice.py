"""文案 -> edge-tts 配音。需 Python 3.14 环境（新版 edge-tts）

用法：改 TEXTS 后运行，输出到 assets/。配音时长用 pymediainfo 实时读取，不靠估算。
"""
import asyncio
import os

import edge_tts

TEXTS = {
    "v1": "别人都在结伴的时候，我反而越来越喜欢一个人。",
    "v2": "一份烤面筋，加辣，不用问谁的意见。",
    "v3": "拿到手里还是烫的，这种小满足，一个人也能有。",
}

VOICE = "zh-CN-YunxiNeural"
OUT = "assets"


async def main():
    os.makedirs(OUT, exist_ok=True)
    for name, text in TEXTS.items():
        out = f"{OUT}/{name}.mp3"
        comm = edge_tts.Communicate(text, VOICE, rate="-4%", pitch="+0Hz")
        await comm.save(out)
        print("saved", out, flush=True)


if __name__ == "__main__":
    asyncio.run(main())
