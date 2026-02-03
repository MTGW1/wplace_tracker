#!/usr/bin/env python3
"""将任意 RGBA 图像量化到项目内置调色盘，减少 UNKNOWN 颜色。

用法：
  python -m wplace_tracker.scripts.quantize_to_palette --image <path> [--out <outfile>] \
       [--alpha-threshold 16] [--dither]

特性：
  - 透明像素 (alpha < threshold) 原样保持透明。
  - 非透明像素以曼哈顿距离选择最接近的调色盘颜色。
  - 可选简单抖动（Floyd–Steinberg），仅对 RGB 通道生效。
"""
import argparse
import os
from typing import Tuple
from PIL import Image

from wplace_tracker.config.colors import ColorPalette


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True, help='输入图像路径')
    ap.add_argument('--out', help='输出文件路径（默认自动生成 *_pal.png）')
    ap.add_argument('--alpha-threshold', type=int, default=16, help='透明判定阈值 (alpha < threshold => 保持透明)')
    ap.add_argument('--dither', action='store_true', help='启用简易 Floyd–Steinberg 抖动')
    args = ap.parse_args()

    if not os.path.exists(args.image):
        print(f'[ERR] 输入图像不存在: {args.image}')
        return 2

    out_path = args.out or _default_out(args.image)
    palette = ColorPalette()

    img = Image.open(args.image).convert('RGBA')
    w, h = img.size
    pixels = img.load()

    # 建立调色盘 RGB 列表（忽略 TRANSPARENT）
    palette_colors = [(name, rgba) for name, rgba in palette.colors.items() if name != 'TRANSPARENT']

    # 转为可写输出图
    out_img = Image.new('RGBA', (w, h))
    out_px = out_img.load()

    # 若启用抖动，使用临时工作数组（浮点）
    if args.dither:
        # 建立一个二维数组存 RGB 值（包含未来误差累计）
        work = [[list(pixels[x, y][0:3]) + [pixels[x, y][3]] for x in range(w)] for y in range(h)]
    else:
        work = None

    for y in range(h):
        for x in range(w):
            if args.dither:
                r, g, b, a = work[y][x]
            else:
                r, g, b, a = pixels[x, y]

            if a < args.alpha_threshold:
                out_px[x, y] = (0, 0, 0, 0)
                continue

            # 寻找最近颜色
            best_name = None
            best_rgba = None
            best_dist = None
            for name, rgba in palette_colors:
                dr = r - rgba[0]
                dg = g - rgba[1]
                db = b - rgba[2]
                dist = abs(dr) + abs(dg) + abs(db)
                if best_dist is None or dist < best_dist:
                    best_dist = dist
                    best_name = name
                    best_rgba = rgba

            out_px[x, y] = best_rgba

            if args.dither:
                # 计算误差 (RGB 三通道)，忽略 alpha
                err_r = r - best_rgba[0]
                err_g = g - best_rgba[1]
                err_b = b - best_rgba[2]
                _fs_distribute(work, x, y, w, h, err_r, err_g, err_b)

    out_img.save(out_path, 'PNG')
    print(f'[OK] 量化完成: {out_path}')
    return 0


def _fs_distribute(work, x, y, w, h, er, eg, eb):
    """Floyd–Steinberg 抖动分布 (简化版)。"""
    # 分布权重：
    #       X   7/16
    # 3/16 5/16 1/16
    def add(x2, y2, factor):
        if 0 <= x2 < w and 0 <= y2 < h:
            wr, wg, wb, wa = work[y2][x2]
            work[y2][x2][0] = _clamp255(wr + er * factor)
            work[y2][x2][1] = _clamp255(wg + eg * factor)
            work[y2][x2][2] = _clamp255(wb + eb * factor)
            # alpha 不变

    add(x+1, y,   7/16)
    add(x-1, y+1, 3/16)
    add(x,   y+1, 5/16)
    add(x+1, y+1, 1/16)


def _clamp255(v):
    if v < 0: return 0
    if v > 255: return 255
    return int(v)


def _default_out(path: str) -> str:
    base, ext = os.path.splitext(path)
    return base + '_pal.png'


if __name__ == '__main__':
    raise SystemExit(main())
