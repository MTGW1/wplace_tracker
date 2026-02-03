import threading
import time
import json
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import mmap
import hashlib
import struct

from PIL import Image

from wplace_tracker.utils.rate_limiter import RateLimiter
from wplace_tracker.core.pixel_info_fetcher import get_pixel_info
from wplace_tracker.core.logger import logger


@dataclass
class Contributor:
    id: int
    name: str
    count: int = 0

@dataclass
class Alliance:
    name: str
    count: int = 0


class ContributorAnalyzer:
    def __init__(self, info_limiter: RateLimiter = None):
        """初始化贡献分析器。

        info_limiter: 用于速率限制的 RateLimiter；若未提供则默认 180 rpm。
        """
        self.state_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "state"))
        self.info_limiter = info_limiter if info_limiter else RateLimiter(rpm=180)
        self._projects: Dict[str, ProjectContext] = {}
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._last_flush = time.time()
        self._flush_interval = 15  # 秒级定期 flush，防止 Ctrl+C 时丢数据
        self.rpm = self.info_limiter.rpm
        # 轮询索引：用于在多项目（多限速统计任务）场景下交替处理
        self._project_rr_index = 0
        os.makedirs(self.state_dir, exist_ok=True)

    def start_or_update(self, project: dict, progress_report: dict,
                        region_chunks: List[Tuple[int, int]], pic_size: int,
                        stitched_image):
        """创建或更新项目分析上下文，并刷新像素的 '已画/未画' 状态。

        状态编码：
        0 = 目标像素（非透明）尚未在世界画出（或透明 / 不在区块）
        1 = 已画出（世界像素非透明），但尚未识别贡献者
        2 = 已画出且已识别贡献者
        """
        project_key = self._get_project_key(project)
        ctx = self._projects.get(project_key)
        if ctx is None:
            ctx = ProjectContext(project, progress_report, self.state_dir,
                                 region_chunks=region_chunks, pic_size=pic_size)
            self._projects[project_key] = ctx
        # 更新 painted 状态（0/1）—不触碰已识别的 2
        try:
            ctx.scan_state.update_painted_states(stitched_image)
        except Exception as e:
            logger.error(f"更新像素绘制状态失败: {e}")

        # 启动工作线程（如果还没启动）
        # 需求：扫描启动时重新开始扫描（原有进度保留）
        # 实现：在首次启动工作线程前，重置所有项目的扫描游标至最早的“已画未识别(1)”位置。
        if not self._worker_thread or not self._worker_thread.is_alive():
            # 重置游标仅影响本次进程的扫描顺序，不修改状态文件与聚合数据
            for _ctx in self._projects.values():
                try:
                    _ctx.scan_state.restart_from_beginning()
                except Exception as _e:
                    logger.warning(f"重置扫描游标失败: {_e}")

            self._stop_event.clear()
            self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
            self._worker_thread.start()

    def reset_scan_cursors(self):
        """将所有已登记项目的扫描游标重置到最早的待识别像素。
        不修改像素状态或聚合数据，可在每轮抓取开始时调用。
        """
        if not self._projects:
            return
        for _ctx in self._projects.values():
            try:
                _ctx.scan_state.restart_from_beginning()
            except Exception as _e:
                logger.warning(f"重置扫描游标失败: {_e}")

    def _get_project_key(self, project: dict) -> str:
        """生成项目唯一键"""
        base = project.get("base_coord", {})
        key_data = f"{project.get('image_path')}|{base.get('tl_x')}|{base.get('tl_y')}|{base.get('px_x')}|{base.get('px_y')}"
        # 可以使用哈希，这里简化
        return str(hash(key_data))

    def _worker_loop(self):
        """工作线程主循环（多任务交替进行，遵循限速）"""
        while not self._stop_event.is_set():
            did_work = False

            # 构建当前项目键列表，支持动态增删
            project_keys = list(self._projects.keys())
            n = len(project_keys)
            if n == 0:
                time.sleep(0.5)
                continue

            # 从轮询索引起步，尝试在本轮找到一个可处理像素的项目
            start_idx = self._project_rr_index % n
            for step in range(n):
                idx = (start_idx + step) % n
                pkey = project_keys[idx]
                ctx = self._projects.get(pkey)
                if ctx is None:
                    continue

                # 每次仅取1个待识别像素，确保在多项目场景下交替处理
                pending = ctx.scan_state.get_pending_pixels(limit=1)
                if not pending:
                    continue

                x, y = pending[0]

                # 速率限制（同步阻塞）
                self.info_limiter.wait_blocking()

                # 读取项目图像像素颜色（作为查询参数）
                with open(ctx.project.get("image_path"), 'rb') as f:
                    img = Image.open(f).convert('RGBA')
                    px = img.load()
                    color = px[x, y]

                # 获取像素信息与标记
                success = self._fetch_pixel_info(ctx, x, y, color=color)
                if success:
                    ctx.scan_state.mark_identified(x, y)

                # 轮询前移到下一个项目
                self._project_rr_index = (idx + 1) % max(1, len(self._projects))
                did_work = True

                # 限速补偿睡眠，避免过快
                time.sleep(60 / self.rpm)
                break

            # 周期性 flush 聚合状态，减少意外中断损失
            now = time.time()
            if now - self._last_flush > self._flush_interval:
                for c in self._projects.values():
                    c.agg_state.save()
                self._last_flush = now

            if not did_work:
                # 无工作可做时轻微休眠
                time.sleep(0.5)

    def _fetch_pixel_info(self, ctx: 'ProjectContext', x: int, y: int, color: Tuple[int, int, int, int] = (0, 0, 0, 255)) -> bool:
        """获取单个像素的信息"""
        try:
            # 计算世界坐标
            abs_px = ctx.meta.px_off_x + x
            abs_py = ctx.meta.px_off_y + y
            chunk_row = ctx.meta.tl_row + abs_px // ctx.meta.pic_size
            chunk_col = ctx.meta.tl_col + abs_py // ctx.meta.pic_size
            in_x = abs_px % ctx.meta.pic_size
            in_y = abs_py % ctx.meta.pic_size

            # 调用API获取像素信息
            info = get_pixel_info(chunk_row, chunk_col, in_x, in_y, color)
            painter = info.get("paintedBy", {})
            painter_name = painter.get("name", "").strip()

            if painter_name:
                # 更新贡献者统计
                painter_id = painter.get("id", 0)
                ctx.agg_state.add_painter(painter_id, painter_name)

                alliance_name = painter.get("allianceName", "").strip() or "无阵营"
                ctx.agg_state.add_alliance(alliance_name)

                return True

        except Exception as e:
            logger.error(f"获取像素信息失败: {e}")

        return False

    def stop(self):
        """停止分析器"""
        self._stop_event.set()
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=5.0)

        # 保存所有状态
        for ctx in self._projects.values():
            ctx.agg_state.save()
            ctx.scan_state.close()
        logger.info("贡献分析器已停止并保存状态")


class ProjectContext:
    """项目上下文，管理扫描状态和聚合状态"""
    def __init__(self, project: dict, progress_report: dict, state_dir: str,
                 region_chunks: List[Tuple[int, int]], pic_size: int):
        self.project = project
        self.progress_report = progress_report

        # 解析元数据
        base = project.get("base_coord", {})
        self.meta = ProjectMeta(
            tl_row=base.get("tl_x", 0),
            tl_col=base.get("tl_y", 0),
            px_off_x=base.get("px_x", 0),
            px_off_y=base.get("px_y", 0),
            pic_size=pic_size
        )

        # 初始化状态
        project_key = self._generate_key()
        self.scan_state = ScanState(state_dir, project_key, project,
                        region_chunks=region_chunks,
                        meta=self.meta)
        self.agg_state = AggregationState(state_dir, project_key)

    def _generate_key(self) -> str:
        """生成项目键值"""
        base = self.project.get("base_coord", {})
        key_data = f"{self.project.get('image_path')}|{base.get('tl_x')}|{base.get('tl_y')}|{base.get('px_x')}|{base.get('px_y')}"
        return hashlib.sha1(key_data.encode()).hexdigest()[:12]


class ProjectMeta:
    def __init__(self, tl_row, tl_col, px_off_x, px_off_y, pic_size):
        self.tl_row = tl_row
        self.tl_col = tl_col
        self.px_off_x = px_off_x
        self.px_off_y = px_off_y
        self.pic_size = pic_size


class ScanState:
    """扫描状态管理：仅针对项目图中非透明像素，支持断点续扫与多状态。

    状态字节编码：
    0 = 目标像素（非透明）尚未在世界画出（或不可评估）
    1 = 已画出（世界像素非透明），但尚未识别贡献者
    2 = 已画出且已识别贡献者
    """
    def __init__(self, state_dir: str, project_key: str, project: dict,
                 region_chunks: List[Tuple[int, int]], meta: 'ProjectMeta'):
        self.state_dir = state_dir
        self.project_key = project_key
        self.status_path = os.path.join(state_dir, f"{project_key}.bin")
        self.coords_path = os.path.join(state_dir, f"{project_key}.coords")
        self._coords: List[Tuple[int, int]] = []  # 项目局部坐标 (x,y)
        self._coord_to_index: Dict[Tuple[int, int], int] = {}
        self._cursor = 0
        self._lock = threading.Lock()

        # 可评估区块信息
        self._chunk_set = set(region_chunks or [])
        self._rmin = min((r for r, _ in self._chunk_set), default=0)
        self._cmin = min((c for _, c in self._chunk_set), default=0)
        self._pic_size = meta.pic_size
        self._meta = meta

        # 构建/加载坐标列表（仅非透明且位于可评估区域内）
        self._ensure_coords(project)
        # 初始化/校验状态文件
        self._ensure_status_file()

    def _ensure_coords(self, project: dict):
        image_path = project.get("image_path")
        if not image_path or not os.path.exists(image_path):
            raise FileNotFoundError(f"项目图像不存在: {image_path}")

        if os.path.exists(self.coords_path):
            # 读取已有坐标
            with open(self.coords_path, 'rb') as f:
                data = f.read()
                self._coords = [(x, y) for x, y in struct.iter_unpack('<II', data)]
        else:
            # 生成坐标（仅非透明像素，按行优先顺序）
            try:
                from PIL import Image  # 延迟导入
                img = Image.open(image_path).convert('RGBA')
                px = img.load()
                coords: List[Tuple[int, int]] = []
                for y in range(img.height):
                    for x in range(img.width):
                        if px[x, y][3] < 16:
                            continue
                        # 限定在可评估区域（根据基准坐标映射到 chunk，要求落在 region_chunks 内）
                        abs_px = self._meta.px_off_x + x
                        abs_py = self._meta.px_off_y + y
                        chunk_row = self._meta.tl_row + abs_px // self._pic_size
                        chunk_col = self._meta.tl_col + abs_py // self._pic_size
                        if (chunk_row, chunk_col) not in self._chunk_set:
                            continue
                        coords.append((x, y))
                # 写入二进制坐标文件
                with open(self.coords_path, 'wb') as f:
                    for (x, y) in coords:
                        f.write(struct.pack('<II', x, y))
                self._coords = coords
            except Exception as e:
                raise RuntimeError(f"生成非透明像素坐标失败: {e}")

        # 建立索引映射
        self._coord_to_index = {coord: idx for idx, coord in enumerate(self._coords)}

    def _ensure_status_file(self):
        expected_size = len(self._coords)
        if not os.path.exists(self.status_path) or os.path.getsize(self.status_path) != expected_size:
            with open(self.status_path, 'wb') as f:
                f.write(b'\x00' * expected_size)

    def get_pending_pixels(self, limit: int) -> List[Tuple[int, int]]:
        """获取待识别的项目像素坐标（x,y）列表：状态=1 (已画未识别)"""
        if limit <= 0 or not self._coords:
            return []
        pending: List[Tuple[int, int]] = []
        total = len(self._coords)
        with self._lock:
            with open(self.status_path, 'r+b') as f:
                mm = mmap.mmap(f.fileno(), 0)
                i = self._cursor
                scanned = 0
                while len(pending) < limit and scanned < total:
                    if mm[i] == 1:  # 已画未识别
                        pending.append(self._coords[i])
                    i = (i + 1) % total
                    scanned += 1
                # 将指针推进到本次扫描终点，未扫描到的留待下次
                self._cursor = i
                mm.close()
        return pending

    def restart_from_beginning(self):
        """将扫描游标重置到第一个状态为1的位置；若不存在，则重置为0。
        不更改任何像素状态值，确保“原有进度保留”。
        """
        if not self._coords:
            self._cursor = 0
            return
        with self._lock:
            try:
                with open(self.status_path, 'r+b') as f:
                    mm = mmap.mmap(f.fileno(), 0)
                    pos = None
                    for i in range(len(self._coords)):
                        if mm[i] == 1:
                            pos = i
                            break
                    mm.close()
                self._cursor = (pos if pos is not None else 0)
            except FileNotFoundError:
                # 状态文件缺失时，重新初始化并从0开始
                self._ensure_status_file()
                self._cursor = 0

    def mark_identified(self, x: int, y: int):
        """标记像素为已识别 (状态=2)"""
        idx = self._coord_to_index.get((x, y))
        if idx is None:
            return
        with self._lock:
            with open(self.status_path, 'r+b') as f:
                mm = mmap.mmap(f.fileno(), 0)
                mm[idx] = 2
                mm.flush()
                mm.close()

    def close(self):
        # 目前使用短生命周期的mmap, 无需额外关闭
        pass

    def update_painted_states(self, stitched_image):
        """根据最新拼接图刷新 0/1 状态：
        - 若世界像素非透明且原状态为0 -> 置为1
        - 若世界像素透明且原状态为1 -> 回退为0 (允许撤销像素)
        - 状态为2 (已识别) 保持不变
        """
        if not self._coords:
            return
        if stitched_image is None:
            return
        px_world = stitched_image.load()
        earliest_new1 = None
        with self._lock:
            with open(self.status_path, 'r+b') as f:
                mm = mmap.mmap(f.fileno(), 0)
                for idx, (x, y) in enumerate(self._coords):
                    current = mm[idx]
                    if current == 2:  # 已识别不再变化
                        continue
                    # 计算世界图像中对应的像素坐标
                    abs_px = self._meta.px_off_x + x
                    abs_py = self._meta.px_off_y + y
                    chunk_row = self._meta.tl_row + abs_px // self._pic_size
                    chunk_col = self._meta.tl_col + abs_py // self._pic_size
                    if (chunk_row, chunk_col) not in self._chunk_set:
                        continue
                    in_x = abs_px % self._pic_size
                    in_y = abs_py % self._pic_size
                    sx = (chunk_row - self._rmin) * self._pic_size + in_x
                    sy = (chunk_col - self._cmin) * self._pic_size + in_y
                    if 0 <= sx < stitched_image.width and 0 <= sy < stitched_image.height:
                        world_rgba = px_world[sx, sy]
                        painted = world_rgba[3] >= 16
                        if painted and current == 0:
                            mm[idx] = 1
                            if earliest_new1 is None or idx < earliest_new1:
                                earliest_new1 = idx
                        elif (not painted) and current == 1:
                            mm[idx] = 0
                mm.flush()
                mm.close()
            # 若在指针之后的区域出现了更早位置的新 1，适当“翻回去”优先识别
            if earliest_new1 is not None and earliest_new1 < self._cursor:
                self._cursor = earliest_new1


class AggregationState:
    """聚合状态管理"""
    def __init__(self, state_dir: str, project_key: str):
        self.file_path = os.path.join(state_dir, f"{project_key}_agg.json")
        self.painters: Dict[int, Contributor] = {}
        self.alliances: Dict[str, Alliance] = {}

        self._load()

    def _load(self):
        """加载状态"""
        if os.path.exists(self.file_path):
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for p in data.get('painters', []):
                    self.painters[p['id']] = Contributor(p['id'], p['name'], p['count'])
                for a in data.get('alliances', []):
                    self.alliances[a['name']] = Alliance(a['name'], a['count'])

    def add_painter(self, painter_id: int, painter_name: str):
        """添加画手"""
        if painter_id not in self.painters:
            self.painters[painter_id] = Contributor(painter_id, painter_name, 0)
        self.painters[painter_id].count += 1

    def add_alliance(self, alliance_name: str):
        """添加阵营"""
        if alliance_name not in self.alliances:
            self.alliances[alliance_name] = Alliance(alliance_name, 0)
        self.alliances[alliance_name].count += 1

    def save(self):
        """保存状态"""
        data = {
            'painters': [{'id': p.id, 'name': p.name, 'count': p.count} for p in self.painters.values()],
            'alliances': [{'name': a.name, 'count': a.count} for a in self.alliances.values()]
        }
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)