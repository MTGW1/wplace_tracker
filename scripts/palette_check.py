#!/usr/bin/env python3
"""
调色盘一致性检查：扫描给定图像，统计不在 ColorPalette 中的像素颜色数量，
并给出最近颜色建议（用于诊断 UNKNOWN 的来源）。

用法：
  python -m wplace_tracker.scripts.palette_check --image <path> [--tolerance 10] [--limit 20]
"""
import argparse
import os
from collections import Counter
from typing import Tuple
from PIL import Image

from wplace_tracker.config.colors import ColorPalette


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True, help='要检查的图像路径')
    ap.add_argument('--tolerance', type=int, default=10, help='颜色匹配容差')
    ap.add_argument('--limit', type=int, default=20, help='打印前N个最频繁未知颜色')
    args = ap.parse_args()

    if not os.path.exists(args.image):
        print(f"[ERR] 图像不存在: {args.image}")
        return 2

    img = Image.open(args.image).convert('RGBA')
    px = img.load()

    palette = ColorPalette()
    unknown_counter = Counter()

    for y in range(img.height):
        for x in range(img.width):
            rgba = px[x, y]
            if rgba[3] < 16:
                continue
            name = palette.get_color_name(rgba, tolerance=args.tolerance)
            if name == 'UNKNOWN':
                unknown_counter[(rgba[0], rgba[1], rgba[2], rgba[3])] += 1

    total_unknown = sum(unknown_counter.values())
    print(f"总未知像素: {total_unknown}")
    if total_unknown == 0:
        return 0

    # 列出最常见的未知颜色，并给出最近颜色建议
    print("Top 未知颜色(最多显示 {} 个):".format(args.limit))
    for (rgba, cnt) in unknown_counter.most_common(args.limit):
        r, g, b, a = rgba
        nearest_name, nearest_dist = _nearest(palette, (r, g, b, a))
        print(f"  RGBA={rgba}  count={cnt}  nearest={nearest_name} dist={nearest_dist}")

    return 0


def _nearest(palette: ColorPalette, c: Tuple[int, int, int, int]):
    best_name = None
    best_dist = None
    for name, t in palette.colors.items():
        if name == 'TRANSPARENT':
            continue
        d = abs(c[0]-t[0]) + abs(c[1]-t[1]) + abs(c[2]-t[2])
        if best_dist is None or d < best_dist:
            best_dist = d
            best_name = name
    return best_name, best_dist


if __name__ == '__main__':
    raise SystemExit(main())
