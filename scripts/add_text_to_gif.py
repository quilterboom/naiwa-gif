#!/usr/bin/env python3
"""给 GIF 加文字（奶蛙动图技能内置工具）：位置、出现动画全可自定义，横幅模式绝不遮挡画面。

用法：
    python3 add_text_to_gif.py in.gif --text "被榨干了"                     # 默认：底部横幅 + 弹出
    python3 add_text_to_gif.py in.gif --text "被榨干了" --position top      # 顶部横幅
    python3 add_text_to_gif.py in.gif --text "被榨干了" --anim slide        # 滑入
    python3 add_text_to_gif.py in.gif --text "被榨干了" --layout corner --position top-right
    python3 add_text_to_gif.py in.gif --text "被榨干了" --layout free --position 0.8,0.15

布局（--layout）：
    banner  横幅条带：在画面外新增文字条，绝不遮挡人物（--position top/bottom/left/right）
    corner  角标：画内角落（top-left/top-right/bottom-left/bottom-right）
    free    自由位置：--position x,y（相对宽高的比例），画内叠加
出现动画（--anim）：
    pop 弹出（默认） | fade 淡入 | slide 滑入 | shake 抖动 | type 打字机 | none 无

依赖：Pillow（pip install pillow）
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
ANIM_FRAMES = 5  # 动画时长（帧）


def find_font():
    for p in FONT_CANDIDATES:
        if Path(p).is_file():
            return p
    sys.exit("错误：未找到中文字体，请用 --font 指定字体文件路径")


def hex_to_rgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def render_text_layer(text, font, fill_rgb, stroke_rgb, stroke_w, pad):
    """渲染紧凑文字层（RGBA），返回 (图层, 宽, 高)。"""
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bbox = probe.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    layer = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((pad - bbox[0], pad - bbox[1]), text, font=font,
           fill=fill_rgb + (255,), stroke_width=stroke_w, stroke_fill=stroke_rgb + (255,))
    return layer, layer.width, layer.height


def apply_anim(layer, k, anim, anim_dir):
    """按动画类型返回 (图层, dx, dy)；k=动画内第几帧（>=ANIM_FRAMES 时静止）。"""
    if anim == "none" or k >= ANIM_FRAMES:
        return layer, 0, 0
    if anim == "pop":
        scale = [0.50, 0.75, 0.92, 1.0, 1.0][k]
        w2, h2 = max(1, int(layer.width * scale)), max(1, int(layer.height * scale))
        return layer.resize((w2, h2), Image.BILINEAR), 0, 0
    if anim == "fade":
        alpha = int(255 * (k + 1) / ANIM_FRAMES)
        a = layer.getchannel("A").point(lambda v: v * alpha // 255)
        out = layer.copy()
        out.putalpha(a)
        return out, 0, 0
    if anim == "slide":
        dist = int(max(layer.size) * 0.6 * (1 - k / ANIM_FRAMES))
        dx, dy = 0, 0
        if anim_dir == "down":
            dy = -dist
        elif anim_dir == "up":
            dy = dist
        elif anim_dir == "right":
            dx = -dist
        elif anim_dir == "left":
            dx = dist
        return layer, dx, dy
    if anim == "shake":
        decay = 1 - k / ANIM_FRAMES
        dx = int(10 * decay * math.sin(k * 2.3))
        dy = int(8 * decay * math.cos(k * 1.9))
        return layer, dx, dy
    return layer, 0, 0


def main():
    parser = argparse.ArgumentParser(description="给 GIF 加文字（位置/动画可自定义，横幅不遮挡）")
    parser.add_argument("input", help="输入 GIF")
    parser.add_argument("--text", required=True, help="文字内容")
    parser.add_argument("-o", "--output", default=None, help="输出 GIF（默认 <输入>_文字版.gif）")
    parser.add_argument("--layout", choices=["banner", "corner", "free"], default="banner",
                        help="布局：banner 横幅(不遮挡) / corner 角标 / free 自由（默认 banner）")
    parser.add_argument("--position", default="bottom",
                        help="banner: top/bottom/left/right；corner: top-left 等；free: x,y 比例")
    parser.add_argument("--anim", choices=["pop", "fade", "slide", "shake", "type", "none"],
                        default="pop", help="出现动画（默认 pop 弹出）")
    parser.add_argument("--anim-dir", choices=["up", "down", "left", "right"], default=None,
                        help="slide 方向（默认按位置自动推断）")
    parser.add_argument("--appear", type=float, default=0.05,
                        help="动画开始位置 0~1（默认 0.05）")
    parser.add_argument("--size", type=float, default=0.12, help="字号相对宽度比例（默认 0.12）")
    parser.add_argument("--color", default="#FFD54F", help="文字颜色（默认黄 #FFD54F）")
    parser.add_argument("--stroke-color", default="#000000", help="描边颜色（默认黑）")
    parser.add_argument("--bg", default="#FFFFFF", help="横幅背景色（默认白，与贴纸底一致）")
    parser.add_argument("--font", default=None, help="自定义字体文件路径")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.is_file():
        sys.exit(f"错误：找不到 {in_path}")
    out_path = Path(args.output) if args.output else in_path.with_name(in_path.stem + "_文字版.gif")

    im = Image.open(in_path)
    n_frames = getattr(im, "n_frames", 1)
    w, h = im.size

    font_size = max(16, round(w * args.size))
    font = ImageFont.truetype(args.font or find_font(), font_size)
    stroke_w = max(2, font_size // 12)
    layer, lw, lh = render_text_layer(args.text, font, hex_to_rgb(args.color),
                                      hex_to_rgb(args.stroke_color), stroke_w, pad=font_size // 4)

    vertical = args.layout == "banner" and args.position in ("left", "right")
    if vertical:
        layer = layer.transpose(Image.ROTATE_90)
        lw, lh = layer.width, layer.height

    # 计算画布与文字落点
    bg = hex_to_rgb(args.bg) + (255,)
    if args.layout == "banner":
        if args.position in ("top", "bottom"):
            out_size, strip = (w, h + lh), lh
            content_off = (0, 0 if args.position == "bottom" else strip)
            base = (0, strip if args.position == "bottom" else 0)
        else:  # left / right
            out_size, strip = (w + lw, h), lw
            content_off = (0, 0 if args.position == "right" else strip)
            base = (strip if args.position == "right" else 0, 0)
        text_xy = (base[0] + (out_size[0] - lw) // 2 if args.position in ("top", "bottom")
                   else base[0], base[1] + (out_size[1] - lh) // 2 if args.position in ("left", "right")
                   else base[1])
    else:
        out_size, content_off = (w, h), (0, 0)
        margin = round(min(w, h) * 0.04)
        if args.layout == "free":
            try:
                fx, fy = (float(v) for v in args.position.split(","))
            except ValueError:
                sys.exit("错误：free 布局的 --position 需为 x,y 比例（如 0.8,0.15）")
            text_xy = (int(w * fx) - lw // 2, int(h * fy) - lh // 2)
        else:
            corners = {
                "top-left": (margin, margin), "top-right": (w - lw - margin, margin),
                "bottom-left": (margin, h - lh - margin), "bottom-right": (w - lw - margin, h - lh - margin),
            }
            if args.position not in corners:
                sys.exit("错误：corner 布局位置为 top-left/top-right/bottom-left/bottom-right")
            text_xy = corners[args.position]

    # slide 方向自动推断
    anim_dir = args.anim_dir or {
        "top": "down", "bottom": "up", "left": "right", "right": "left",
    }.get(args.position, "up")

    appear_idx = int(n_frames * max(0.0, min(1.0, args.appear)))
    frames, durations = [], []
    for i in range(n_frames):
        im.seek(i)
        frame = im.convert("RGBA")
        canvas = Image.new("RGBA", out_size, bg)
        canvas.paste(frame, content_off)
        k = i - appear_idx
        if k >= 0:
            if args.anim == "type":
                n_chars = min(len(args.text), 1 + k * max(1, len(args.text)) // ANIM_FRAMES)
                sub_layer, slw, slh = render_text_layer(args.text[:n_chars], font,
                                                        hex_to_rgb(args.color),
                                                        hex_to_rgb(args.stroke_color),
                                                        stroke_w, pad=font_size // 4)
                if vertical:
                    sub_layer = sub_layer.transpose(Image.ROTATE_90)
                canvas.alpha_composite(sub_layer, (text_xy[0], text_xy[1] + (lh - sub_layer.height) // 2))
            else:
                tl, dx, dy = apply_anim(layer, k, args.anim, anim_dir)
                px = text_xy[0] + dx + (lw - tl.width) // 2
                py = text_xy[1] + dy + (lh - tl.height) // 2
                canvas.alpha_composite(tl, (px, py))
        frames.append(canvas.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=256))
        durations.append(im.info.get("duration", 100))

    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=False, disposal=2)
    size_kb = out_path.stat().st_size / 1024
    print(f"已生成：{out_path}  （「{args.text}」，{args.layout}/{args.position}，"
          f"动画 {args.anim}，{out_size[0]}x{out_size[1]}，{size_kb:.0f} KB）")


if __name__ == "__main__":
    main()
