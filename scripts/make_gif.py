#!/usr/bin/env python3
"""把帧图片合成为 GIF 动图（奶蛙动图技能内置工具）。

用法：
    python3 make_gif.py <frames目录> -o output.gif
    python3 make_gif.py frame1.png frame2.png frame3.png -o output.gif
    python3 make_gif.py frames/ -o out.gif -d 180 -w 512 --loop 0

参数：
    frames        帧目录（按文件名自然排序）或若干帧图片路径
    -o/--output   输出 GIF 路径（默认 output.gif）
    -d/--duration 单帧时长毫秒（默认 200）
    -w/--width    输出宽度像素（默认 512，高度按首帧比例缩放）
    --loop        循环次数，0=无限循环（默认 0）

说明：帧尺寸不一致时自动等比缩放并补白/补透明居中，不拉伸变形。

依赖：Pillow（pip install pillow）
"""
import argparse
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None


def natural_key(p: Path):
    """文件名自然排序：frame_2 排在 frame_10 前面。"""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def collect_frames(args_frames):
    paths = []
    for item in args_frames:
        p = Path(item)
        if p.is_dir():
            found = sorted(
                [f for f in p.iterdir() if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp")],
                key=natural_key,
            )
            if not found:
                sys.exit(f"错误：目录 {p} 中没有可用的帧图片（png/jpg/webp/bmp）")
            paths.extend(found)
        elif p.is_file():
            paths.append(p)
        else:
            sys.exit(f"错误：找不到 {p}")
    return paths


def rgba_to_p(img):
    """RGBA -> 调色板模式，保留 1-bit 透明度。"""
    alpha = img.getchannel("A")
    img_p = img.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=255)
    mask = Image.eval(alpha, lambda a: 255 if a <= 128 else 0)
    img_p.paste(255, mask)
    return img_p, 255


def fit_pad(img, target, pad_color):
    """等比缩放进目标尺寸并居中补底，不拉伸变形。"""
    if img.size == target:
        return img
    r = min(target[0] / img.width, target[1] / img.height)
    new_size = (max(1, round(img.width * r)), max(1, round(img.height * r)))
    img = img.resize(new_size, Image.LANCZOS)
    canvas = Image.new("RGBA", target, pad_color)
    canvas.paste(img, ((target[0] - new_size[0]) // 2, (target[1] - new_size[1]) // 2))
    return canvas


def main():
    parser = argparse.ArgumentParser(description="把帧图片合成为 GIF 动图")
    parser.add_argument("frames", nargs="+", help="帧目录或帧图片路径（多个）")
    parser.add_argument("-o", "--output", default="output.gif", help="输出 GIF 路径")
    parser.add_argument("-d", "--duration", type=int, default=200, help="单帧时长（毫秒）")
    parser.add_argument("-w", "--width", type=int, default=512, help="输出宽度（像素）")
    parser.add_argument("--loop", type=int, default=0, help="循环次数，0=无限")
    args = parser.parse_args()

    if Image is None:
        sys.exit("错误：缺少 Pillow 依赖，请先执行：pip3 install pillow")

    paths = collect_frames(args.frames)
    print(f"共读取 {len(paths)} 帧")

    opened = []
    for p in paths:
        img = Image.open(p)
        img.load()
        opened.append(img.convert("RGBA") if img.mode != "RGBA" else img)

    # 统一尺寸：宽度按 --width 缩放，高度按首帧比例
    first = opened[0]
    target_h = max(1, round(args.width * first.height / first.width))
    target = (args.width, target_h)

    out_frames = []
    transparency = None
    for img in opened:
        if img.mode == "RGBA":
            has_alpha = img.getchannel("A").getextrema()[0] < 255
        else:
            has_alpha = False
        if img.size != target:
            pad = (255, 255, 255, 0) if has_alpha else (255, 255, 255, 255)
            img = fit_pad(img, target, pad)
        if has_alpha:
            frame, transparency = rgba_to_p(img)
        else:
            frame = img.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=256)
        out_frames.append(frame)

    out_path = Path(args.output)
    if out_path.parent and not out_path.parent.exists():
        out_path.parent.mkdir(parents=True, exist_ok=True)

    save_kwargs = dict(
        save_all=True,
        append_images=out_frames[1:],
        duration=args.duration,
        loop=args.loop,
        optimize=False,
        disposal=2,
    )
    if transparency is not None:
        save_kwargs["transparency"] = transparency

    out_frames[0].save(out_path, **save_kwargs)
    size_kb = out_path.stat().st_size / 1024
    print(f"已生成：{out_path}  ({target[0]}x{target[1]}，{len(out_frames)} 帧，"
          f"每帧 {args.duration}ms，{size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
