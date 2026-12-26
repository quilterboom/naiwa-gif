#!/usr/bin/env python3
"""把视频转成丝滑循环 GIF（奶蛙动图技能内置工具）。

用法：
    python3 video_to_gif.py input.mp4 -o output.gif
    python3 video_to_gif.py input.mp4 -o out.gif -w 512 -f 18 --slow 1.3
    python3 video_to_gif.py input.mp4 -o out.gif --no-pingpong

流程：ffmpeg 慢放/缩放 → 正放+倒放拼接（ping-pong 无缝循环）→ 调色板高质量 GIF。
依赖：ffmpeg（macOS: brew install ffmpeg）
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="把视频转成丝滑循环 GIF")
    parser.add_argument("input", help="输入视频（mp4/mov）")
    parser.add_argument("-o", "--output", default="output.gif", help="输出 GIF 路径")
    parser.add_argument("-w", "--width", type=int, default=512, help="输出宽度像素")
    parser.add_argument("-f", "--fps", type=int, default=18, help="GIF 帧率（越高越丝滑）")
    parser.add_argument("--slow", type=float, default=1.0, help="慢放倍数，1.3=慢 30%%")
    parser.add_argument("--no-pingpong", action="store_true",
                        help="不做正放+倒放循环（默认做，循环无缝）")
    args = parser.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("错误：缺少 ffmpeg，请先安装：brew install ffmpeg")
    if not Path(args.input).is_file():
        sys.exit(f"错误：找不到视频 {args.input}")

    scale = f"scale={args.width}:-1:flags=lanczos"
    slow = f"setpts={args.slow}*PTS" if args.slow != 1.0 else "null"
    palette = ("split[s0][s1];[s0]palettegen=max_colors=256[p];"
               "[s1][p]paletteuse=dither=bayer:bayer_scale=4")

    out_path = Path(args.output)
    if out_path.parent and not out_path.parent.exists():
        out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        src = args.input
        if not args.no_pingpong:
            pong = str(Path(td) / "pingpong.mp4")
            cmd = ["ffmpeg", "-y", "-i", args.input, "-filter_complex",
                   f"[0:v]{slow},{scale},split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1[v]",
                   "-map", "[v]", "-an", "-preset", "fast", pong]
            subprocess.run(cmd, check=True, capture_output=True)
            src = pong

        cmd = ["ffmpeg", "-y", "-i", src, "-vf", f"fps={args.fps},{palette}",
               "-loop", "0", "-preset", "fast", str(out_path)]
        result = subprocess.run(cmd, check=True, capture_output=True)
        if not out_path.is_file():
            sys.exit(f"错误：GIF 未生成\n{result.stderr.decode()[:500]}")

    size_kb = out_path.stat().st_size / 1024
    loop = "正放+倒放无缝循环" if not args.no_pingpong else "单向循环"
    print(f"已生成：{out_path}  ({args.width}px，{args.fps}fps，{loop}，{size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
