import os
from typing import List, Tuple, Dict, Optional
from PIL import Image
from dataclasses import dataclass
import time

from wplace_tracker.config.colors import ColorPalette
from wplace_tracker.core.logger import logger


@dataclass
class ProgressReport:
    name: str
    total_target: int
    total_evaluable: int
    matched: int
    percent: float
    color_stats: List[Dict]
    match_image: Optional[Image.Image] = None
    # 新增：剩余未匹配像素列表（仅在阈值条件触发时填充）
    # 结构：[{"x": int, "y": int, "color": str}]
    remaining_pixels: Optional[List[Dict]] = None
    remaining_count: int = 0


class ProjectProgressTracker:
    def __init__(self, color_palette: ColorPalette):
        self.color_palette = color_palette

    def analyze_project(self, project: dict, stitched_image: Image.Image,
                        region_chunks: List[Tuple[int, int]], pic_size: int) -> Optional[ProgressReport]:
        """分析项目进度，附加接近完成时的剩余未涂像素坐标与颜色。

        显示条件（任一满足）：
        - 剩余未匹配像素数 <= 50
        - 剩余未匹配像素 / total_evaluable <= 0.0005 (0.05%)
        """
        image_path = project.get("image_path")
        base_coord = project.get("base_coord", {})
        tolerance = project.get("tolerance", 10)

        if not image_path or not os.path.exists(image_path):
            logger.warning(f"项目图像不存在: {image_path}")
            return None

        try:
            target_image = Image.open(image_path).convert("RGBA")
        except Exception as e:
            logger.error(f"打开项目图像失败: {image_path} - {e}")
            return None

        # 解析基础坐标
        tl_row = base_coord.get("tl_x", 0)
        tl_col = base_coord.get("tl_y", 0)
        px_off_x = base_coord.get("px_x", 0)
        px_off_y = base_coord.get("px_y", 0)

        # 计算区域边界
        chunk_set = set((r, c) for r, c in region_chunks)
        rmin = min(r for r, _ in region_chunks)
        rmax = max(r for r, _ in region_chunks)
        cmin = min(c for _, c in region_chunks)
        cmax = max(c for _, c in region_chunks)

        target_pixels = target_image.load()
        stitched_pixels = stitched_image.load()

        # 创建匹配图像（用于可视化）
        match_image = Image.new("RGBA", target_image.size, (0, 0, 0, 0))
        match_pixels = match_image.load()

        total_target = 0
        total_evaluable = 0
        matched = 0
        color_stats = {}

        # 第一遍：统计，不收集剩余像素（避免大规模内存占用）

        for y in range(target_image.height):
            for x in range(target_image.width):
                target_rgba = target_pixels[x, y]
                # 跳过透明像素
                if target_rgba[3] < 16:
                    continue

                total_target += 1
                color_name = self.color_palette.get_color_name(target_rgba, tolerance)

                # 计算世界坐标
                abs_px = px_off_x + x
                abs_py = px_off_y + y
                chunk_row = tl_row + abs_px // pic_size
                chunk_col = tl_col + abs_py // pic_size

                if (chunk_row, chunk_col) not in chunk_set:
                    continue

                in_x = abs_px % pic_size
                in_y = abs_py % pic_size

                # 转换为拼接图像坐标
                sx = (chunk_row - rmin) * pic_size + in_x
                sy = (chunk_col - cmin) * pic_size + in_y

                if 0 <= sx < stitched_image.width and 0 <= sy < stitched_image.height:
                    total_evaluable += 1
                    actual_rgba = stitched_pixels[sx, sy]

                    # 如果实际像素不透明且颜色匹配
                    if actual_rgba[3] >= 16 and self.color_palette._colors_match(target_rgba, actual_rgba, tolerance):
                        matched += 1
                        match_pixels[x, y] = target_rgba

                        # 更新颜色统计
                        if color_name not in color_stats:
                            color_stats[color_name] = {"target": 0, "evaluable": 0, "matched": 0}
                        color_stats[color_name]["matched"] += 1

                # 更新颜色统计的目标计数
                if color_name not in color_stats:
                    color_stats[color_name] = {"target": 0, "evaluable": 0, "matched": 0}
                color_stats[color_name]["target"] += 1

        # 计算完成百分比
        percent = (matched / total_evaluable * 100) if total_evaluable > 0 else 0
        remaining_count = total_evaluable - matched
        remaining_ratio = (remaining_count / total_evaluable) if total_evaluable > 0 else 0

        # 构建颜色统计列表
        color_stats_list = []
        for color_name, stats in color_stats.items():
            color_stats_list.append({
                "color": color_name,
                "target": stats["target"],
                "evaluable": stats.get("evaluable", stats["target"]),  # 保持原逻辑
                "matched": stats["matched"],
                "percent": (stats["matched"] / stats["target"] * 100) if stats["target"] > 0 else 0
            })

        remaining_pixels: Optional[List[Dict]] = None
        trigger = False
        if total_evaluable > 0:
            trigger = (remaining_count <= 50) or (remaining_ratio <= 0.0005)

        if trigger and remaining_count > 0:
            # 第二遍：仅在接近完成时收集剩余像素信息
            remaining_pixels = []
            target_pixels_second = target_image.load()
            stitched_pixels_second = stitched_image.load()
            for y in range(target_image.height):
                for x in range(target_image.width):
                    tgt_rgba = target_pixels_second[x, y]
                    if tgt_rgba[3] < 16:
                        continue
                    # 计算世界坐标映射与可评估判定
                    abs_px = px_off_x + x
                    abs_py = px_off_y + y
                    chunk_row = tl_row + abs_px // pic_size
                    chunk_col = tl_col + abs_py // pic_size
                    if (chunk_row, chunk_col) not in chunk_set:
                        continue
                    in_x = abs_px % pic_size
                    in_y = abs_py % pic_size
                    sx = (chunk_row - rmin) * pic_size + in_x
                    sy = (chunk_col - cmin) * pic_size + in_y
                    if 0 <= sx < stitched_image.width and 0 <= sy < stitched_image.height:
                        actual_rgba = stitched_pixels_second[sx, sy]
                        # 未匹配条件：世界像素透明或颜色不匹配
                        if not (actual_rgba[3] >= 16 and self.color_palette._colors_match(tgt_rgba, actual_rgba, tolerance)):
                            color_name = self.color_palette.get_color_name(tgt_rgba, tolerance)
                            remaining_pixels.append({"x": x, "y": y, "color": color_name})
            # 安全保障：若收集数量与 remaining_count 不一致（理论不该发生），以实际长度覆盖 remaining_count
            remaining_count = len(remaining_pixels)

        return ProgressReport(
            name=project.get("name", os.path.basename(image_path)),
            total_target=total_target,
            total_evaluable=total_evaluable,
            matched=matched,
            percent=percent,
            color_stats=color_stats_list,
            match_image=match_image,
            remaining_pixels=remaining_pixels,
            remaining_count=remaining_count
        )