#!/usr/bin/env python3
"""给 GIF 加"从嘴里喊出来"的漫画喊话气泡（奶蛙动图技能内置工具）。

用法：
    python3 add_shout_text.py input.gif --text "被榨干了"
    python3 add_shout_text.py input.gif --text "啊啊啊" --mouth 0.52,0.33 --bubble 0.70,0.20
    python3 add_shout_text.py input.gif --text "救救我" --appear 0.1 --color "#FF3B30"

效果：漫画爆炸气泡（尖角指向嘴部）+ 红字白底黑边，循环开头从小到大弹出（喊出来的感觉）。
坐标均为相对宽高的比例 (x,y)。依赖：Pillow
"""
import argparse
import math
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("错误：缺少 Pillow 依赖，请先执行：pip3 install pillow")

FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/System/Library/Fonts/Supplemental/STHeiti Light.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
]


def find_font():
    for p in FONT_CANDIDATES:
        if Path(p).is_file():
            return p
    sys.exit("错误：未找到中文字体，请用 --font 指定字体文件路径")


def hex_to_rgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def parse_xy(s):
    x, y = s.split(",")
    return float(x), float(y)


def build_bubble_layer(size, bubble_c, mouth, text, font, text_rgb, stroke_w):
    """绘制整幅画布大小的喊话气泡层（白色爆炸框 + 红字黑边 + 指向嘴的尖角）。"""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    r_base = max(tw, th) * 0.72
    cx, cy = bubble_c
    ang_mouth = math.atan2(mouth[1] - cy, mouth[0] - cx)

    pts = []
    n_spikes = 12
    for i in range(n_spikes * 2):
        ang = i * math.pi / n_spikes
        r = r_base * (1.0 if i % 2 == 0 else 0.74)
        # 最靠近嘴方向的凹点拉长成尖角（喊话尾巴，刚好够到嘴）
        diff = abs((ang - ang_mouth + math.pi) % (2 * math.pi) - math.pi)
        if i % 2 == 1 and diff < 0.45:
            dist = math.hypot(mouth[0] - cx, mouth[1] - cy)
            r = max(r, dist + r_base * 0.05)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))

    d.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=max(3, stroke_w))
    d.text((cx, cy), text, font=font, fill=text_rgb + (255,), anchor="mm",
           stroke_width=max(1, stroke_w // 2), stroke_fill=(0, 0, 0, 255))
    return layer


def main():
    parser = argparse.ArgumentParser(description="给 GIF 加从嘴里喊出来的喊话气泡")
    parser.add_argument("input", help="输入 GIF")
    parser.add_argument("--text", required=True, help="喊话文字")
    parser.add_argument("-o", "--output", default=None, help="输出 GIF（默认 <输入>_喊话版.gif）")
    parser.add_argument("--mouth", default="0.52,0.33", help="嘴部位置比例 x,y（默认 0.52,0.33）")
    parser.add_argument("--bubble", default="0.78,0.14", help="气泡中心比例 x,y（默认 0.78,0.14）")
    parser.add_argument("--appear", type=float, default=0.08,
                        help="气泡出现位置（0~1 循环比例，默认 0.08）")
    parser.add_argument("--size", type=float, default=0.085, help="字号相对宽度比例（默认 0.085）")
    parser.add_argument("--color", default="#E53935", help="文字颜色（默认红 #E53935）")
    parser.add_argument("--font", default=None, help="自定义字体文件路径")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.is_file():
        sys.exit(f"错误：找不到 {in_path}")
    out_path = Path(args.output) if args.output else in_path.with_name(in_path.stem + "_喊话版.gif")

    im = Image.open(in_path)
    n_frames = getattr(im, "n_frames", 1)
    w, h = im.size
    mouth = (w * parse_xy(args.mouth)[0], h * parse_xy(args.mouth)[1])
    bubble_c = (w * parse_xy(args.bubble)[0], h * parse_xy(args.bubble)[1])

    font_size = max(16, round(w * args.size))
    font = ImageFont.truetype(args.font or find_font(), font_size)
    stroke_w = max(3, font_size // 10)
    layer = build_bubble_layer((w, h), bubble_c, mouth, args.text,
                               font, hex_to_rgb(args.color), stroke_w)

    appear_idx = int(n_frames * max(0.0, min(1.0, args.appear)))
    pop_scales = [0.55, 0.80, 1.0]  # 弹出动画

    frames, durations = [], []
    for i in range(n_frames):
        im.seek(i)
        frame = im.convert("RGBA")
        if i >= appear_idx:
            k = i - appear_idx
            factor = pop_scales[k] if k < len(pop_scales) else 1.0
            if factor >= 1.0:
                frame.alpha_composite(layer)
            else:
                lw, lh = layer.size
                nl = layer.resize((max(1, int(lw * factor)), max(1, int(lh * factor))),
                                  Image.BILINEAR)
                frame.alpha_composite(nl, dest=(int(bubble_c[0] * (1 - factor)),
                                                int(bubble_c[1] * (1 - factor))))
        frames.append(frame.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=256))
        durations.append(im.info.get("duration", 100))

    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=False, disposal=2)
    size_kb = out_path.stat().st_size / 1024
    print(f"已生成：{out_path}  （喊话「{args.text}」，气泡弹出于 {args.appear:.0%} 处，"
          f"{n_frames} 帧，{size_kb:.0f} KB）")


if __name__ == "__main__":
    main()
