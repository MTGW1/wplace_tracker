from typing import Dict, Tuple, List

class ColorPalette:
    """颜色配置管理"""
    
    def __init__(self):
        # 完整的颜色配置（从原wplace_color_config.py移植）
        self.colors = {
            "TRANSPARENT": (0, 0, 0, 0),
            "BLACK": (0, 0, 0, 255),
            "DARK_GRAY": (60, 60, 60, 255),
            "GRAY": (120, 120, 120, 255),
            "LIGHT_GRAY": (210, 210, 210, 255),
            "WHITE": (255, 255, 255, 255),
            "DEEP_RED": (96, 0, 24, 255),
            "RED": (237, 36, 36, 255),
            "ORANGE": (255, 127, 39, 255),
            "GOLD": (246, 170, 9, 255),
            "YELLOW": (249, 221, 59, 255),
            "LIGHT_YELLOW": (255, 250, 188, 255),
            "DARK_GREEN": (14, 185, 104, 255),
            "GREEN": (19, 230, 123, 255),
            "LIGHT_GREEN": (135, 255, 94, 255),
            "DARK_TEAL": (12, 129, 110, 255),
            "TEAL": (16, 170, 166, 255),
            "LIGHT_TEAL": (19, 225, 190, 255),
            "DARK_BLUE": (40, 80, 158, 255),
            "BLUE": (64, 147, 228, 255),
            "CYAN": (96, 247, 242, 255),
            "INDIGO": (107, 80, 246, 255),
            "LIGHT_INDIGO": (153, 177, 251, 255),
            "DARK_PURPLE": (120, 12, 153, 255),
            "PURPLE": (170, 56, 185, 255),
            "LIGHT_PURPLE": (224, 159, 249, 255),
            "DARK_PINK": (203, 0, 122, 255),
            "PINK": (236, 31, 128, 255),
            "LIGHT_PINK": (243, 141, 169, 255),
            "DARK_BROWN": (104, 70, 52, 255),
            "BROWN": (149, 74, 42, 255),
            "BEIGE": (248, 178, 119, 255),
            "MEDIUM_GRAY": (170, 170, 170, 255),
            "DARK_RED": (165, 14, 30, 255),
            "LIGHT_RED": (250, 128, 114, 255),
            "DARK_ORANGE": (228, 92, 26, 255),
            "LIGHT_TAN": (214, 181, 148, 255),
            "DARK_GOLDENROD": (156, 132, 49, 255),
            "GOLDENROD": (197, 173, 49, 255),
            "LIGHT_GOLDENROD": (232, 212, 95, 255),
            "DARK_OLIVE": (74, 107, 58, 255),
            "OLIVE": (90, 148, 74, 255),
            "LIGHT_OLIVE": (132, 197, 115, 255),
            "DARK_CYAN": (15, 121, 159, 255),
            "LIGHT_CYAN": (187, 250, 242, 255),
            "LIGHT_BLUE": (125, 199, 255, 255),
            "DARK_INDIGO": (77, 49, 184, 255),
            "DARK_SLATE_BLUE": (74, 66, 132, 255),
            "SLATE_BLUE": (122, 113, 196, 255),
            "LIGHT_SLATE_BLUE": (181, 174, 241, 255),
            "LIGHT_BROWN": (219, 164, 99, 255),
            "DARK_BEIGE": (209, 128, 81, 255),
            "LIGHT_BEIGE": (255, 197, 165, 255),
            "DARK_PEACH": (155, 82, 73, 255),
            "PEACH": (209, 128, 120, 255),
            "LIGHT_PEACH": (250, 182, 164, 255),
            "DARK_TAN": (123, 99, 82, 255),
            "TAN": (156, 132, 107, 255),
            "DARK_SLATE": (51, 57, 65, 255),
            "SLATE": (109, 117, 141, 255),
            "LIGHT_SLATE": (179, 185, 209, 255),
            "DARK_STONE": (109, 100, 63, 255),
            "STONE": (148, 140, 107, 255),
            "LIGHT_STONE": (205, 197, 158, 255)
        }
        
        self.free_colors = [
            "TRANSPARENT", "BLACK", "DARK_GRAY", "GRAY", "LIGHT_GRAY", 
            "WHITE", "DEEP_RED", "RED", "ORANGE", "GOLD", "YELLOW",
            "LIGHT_YELLOW", "DARK_GREEN", "GREEN", "LIGHT_GREEN",
            "DARK_TEAL", "TEAL", "LIGHT_TEAL", "DARK_BLUE", "BLUE",
            "CYAN", "INDIGO", "LIGHT_INDIGO", "DARK_PURPLE", "PURPLE",
            "LIGHT_PURPLE", "DARK_PINK", "PINK", "LIGHT_PINK", "DARK_BROWN",
            "BROWN", "BEIGE"
        ]
        
        self.premium_colors = [
            "MEDIUM_GRAY", "DARK_RED", "LIGHT_RED", "DARK_ORANGE",
            "LIGHT_TAN", "DARK_GOLDENROD", "GOLDENROD", "LIGHT_GOLDENROD",
            "DARK_OLIVE", "OLIVE", "LIGHT_OLIVE", "DARK_CYAN", "LIGHT_CYAN",
            "LIGHT_BLUE", "DARK_INDIGO", "DARK_SLATE_BLUE", "SLATE_BLUE",
            "LIGHT_SLATE_BLUE", "LIGHT_BROWN", "DARK_BEIGE", "LIGHT_BEIGE",
            "DARK_PEACH", "PEACH", "LIGHT_PEACH", "DARK_TAN", "TAN",
            "DARK_SLATE", "SLATE", "LIGHT_SLATE", "DARK_STONE", "STONE",
            "LIGHT_STONE"
        ]
        
        # 付费颜色成本（保留原有字段）
        self.premium_cost = 2000
        # 当严格匹配失败时，允许的“最近颜色”额外容差（基于 RGB 差异）
        self._nearest_extra = 20
        
    def get_rgba(self, color_name: str) -> Tuple[int, int, int, int]:
        """获取颜色的RGBA值"""
        return self.colors.get(color_name, (0, 0, 0, 0))
        
    def get_color_name(self, rgba: Tuple[int, int, int, int], tolerance: int = 10) -> str:
        """根据RGBA值获取颜色名称"""
        # 若目标像素近似透明，直接视为 TRANSPARENT
        if rgba[3] < 16:
            return "TRANSPARENT"

        # 非透明像素：忽略 TRANSPARENT 的匹配，避免因仅比较 RGB 将近黑色误判为透明
        for name, target_rgba in self.colors.items():
            if name == "TRANSPARENT":
                continue
            if self._colors_match(rgba, target_rgba, tolerance):
                return name
        # 严格匹配失败：尝试最近颜色回退，减少 UNKNOWN（处理抗锯齿/轻微偏色）
        nearest_name = None
        nearest_dist = None
        for name, target_rgba in self.colors.items():
            if name == "TRANSPARENT":
                continue
            d = self._rgb_distance(rgba, target_rgba)
            if nearest_dist is None or d < nearest_dist:
                nearest_dist = d
                nearest_name = name
        # 仅在差异不大时采用最近颜色（阈值：tolerance + _nearest_extra）
        if nearest_dist is not None:
            # 使用曼哈顿距离，对应每通道最大差值约等于 tolerance
            if nearest_dist <= (tolerance + self._nearest_extra):
                return nearest_name
        return "UNKNOWN"
        
    def _colors_match(self, c1: Tuple[int, int, int, int], c2: Tuple[int, int, int, int], 
                     tolerance: int) -> bool:
        """检查两个颜色是否匹配（考虑容差，仅比较 RGB）。
        注：透明判定在 get_color_name 中先行处理，避免误将深色匹配为 TRANSPARENT。
        """
        return (abs(c1[0] - c2[0]) <= tolerance and
                abs(c1[1] - c2[1]) <= tolerance and
                abs(c1[2] - c2[2]) <= tolerance)

    def _rgb_distance(self, c1: Tuple[int, int, int, int], c2: Tuple[int, int, int, int]) -> int:
        """简易的 RGB 曼哈顿距离，用于最近颜色回退。"""
        return (abs(c1[0] - c2[0]) +
                abs(c1[1] - c2[1]) +
                abs(c1[2] - c2[2]))