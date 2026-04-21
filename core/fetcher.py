import requests
import time
from PIL import Image
from typing import TypedDict, Optional, List, Tuple, Dict
from io import BytesIO
import os
import csv
import json
import random
import threading
import hashlib
import mmap
from dataclasses import dataclass, asdict
from pathlib import Path

from wplace_tracker.config.colors import ColorPalette
from wplace_tracker.utils.rate_limiter import RateLimiter
from wplace_tracker.utils.file_manager import FileManager
from wplace_tracker.core.progress_tracker import ProjectProgressTracker
from wplace_tracker.core.contrib_analyzer import ContributorAnalyzer
from wplace_tracker.core.logger import logger


@dataclass
class ChunkCoord:
    row: int
    col: int

@dataclass  
class RegionConfig:
    name: str
    chunks: List[ChunkCoord]
    description: str = ""
    projects: List[dict] = None

    def __post_init__(self):
        if self.projects is None:
            self.projects = []


class WPlaceFetcher:
    """重构后的wplace区块抓取器"""
    
    BASE_URL = "https://backend.wplace.live/files/s0/tiles/{chunk_row}/{chunk_col}.png"
    MAX_WORLD_CX = 2047
    MAX_WORLD_CY = 2047
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or "wplace_chunk_track_config.json"
        self.pic_size = 1000
        self.wait_time = 20 * 60  # 20分钟
        
        # 速率限制器
        self.image_limiter = RateLimiter(rpm=30)
        self.info_limiter = RateLimiter(rpm=180)
        
        # 文件管理器
        self.file_manager = FileManager()
        
        # 颜色配置
        self.color_palette = ColorPalette()
        
        # 进度跟踪器
        self.progress_tracker = ProjectProgressTracker(self.color_palette)

        # 贡献分析器（强制沿用原配置的 info_rpm）
        self.contributor_analyzer = ContributorAnalyzer(info_limiter=self.info_limiter)
        
        # 运行时状态
        self.regions: List[RegionConfig] = []
        self.current_chunks: List[ChunkCoord] = []
        self.stitched_image: Optional[Image.Image] = None
        
        # 线程控制
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        self._load_config()
        
    def _load_config(self):
        """加载配置文件"""
        try:
            if not os.path.exists(self.config_path):
                logger.warning(f"配置文件不存在: {self.config_path}")
                return
                
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                self.config_data = config
                
            # 加载全局配置
            self.wait_time = config.get('wait_minutes', 20) * 60
            self.pic_size = config.get('pic_size', 1000)
            
            rpm = config.get('rpm')
            if rpm:
                self.image_limiter.set_rpm(rpm)
                
            info_rpm = config.get('info_rpm') 
            if info_rpm:
                self.info_limiter.set_rpm(info_rpm)

            # 将项目配置里的相对路径转为基于配置文件的绝对路径
            config_dir = os.path.dirname(os.path.abspath(self.config_path))
            for region_cfg in config.get('regions', []):
                for proj_cfg in region_cfg.get('projects', []):
                    if 'save_dir' in proj_cfg and not os.path.isabs(proj_cfg['save_dir']):
                        proj_cfg['save_dir'] = os.path.join(config_dir, proj_cfg['save_dir'])
                    if 'image_path' in proj_cfg and not os.path.isabs(proj_cfg['image_path']):
                        proj_cfg['image_path'] = os.path.join(config_dir, proj_cfg['image_path'])
                
            # 加载区域配置
            self.regions = self._parse_regions(config.get('regions', []))
            
        except Exception as e:
            logger.error(f"加载配置失败: {e}")

    def _save_config(self):
        """保存配置"""
        if not hasattr(self, 'config_data') or not self.config_data:
            return
        try:
            # regions 的引用在 _parse_regions 中直接是从 config_data 过来
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            
    def _parse_regions(self, regions_config: List[dict]) -> List[RegionConfig]:
        """解析区域配置"""
        regions = []
        
        for region_cfg in regions_config:
            try:
                name = region_cfg.get('name', 'unknown')
                chunks = []
                
                # 解析区块坐标
                if 'chunks' in region_cfg:
                    for chunk in region_cfg['chunks']:
                        if len(chunk) >= 2:
                            chunks.append(ChunkCoord(row=chunk[0], col=chunk[1]))
                elif 'rect' in region_cfg:
                    chunks = self._parse_rect_region(region_cfg['rect'])
                    
                if chunks:
                    region = RegionConfig(
                        name=name,
                        chunks=chunks,
                        description=region_cfg.get('desc', ''),
                        projects=region_cfg.get('projects', [])
                    )
                    regions.append(region)
                    
            except Exception as e:
                logger.error(f"解析区域配置失败 {region_cfg.get('name', 'unknown')}: {e}")
                
        return regions
        
    def _parse_rect_region(self, rect_config: dict) -> List[ChunkCoord]:
        """解析矩形区域配置"""
        chunks = []
        try:
            row_range = rect_config['row']
            col_range = rect_config['col']
            
            for row in range(row_range[0], row_range[1] + 1):
                for col in range(col_range[0], col_range[1] + 1):
                    chunks.append(ChunkCoord(row=row, col=col))
                    
        except Exception as e:
            logger.error(f"解析矩形区域失败: {e}")
            
        return chunks
        
    async def fetch_region(self, region: RegionConfig) -> Optional[Image.Image]:
        """抓取指定区域的图像"""
        logger.info(f"开始抓取区域: {region.name} (区块数: {len(region.chunks)})")
        
        self.current_chunks = region.chunks
        images = []
        
        for chunk in region.chunks:
            image = await self._fetch_single_chunk(chunk)
            if image:
                images.append((chunk, image))
                
        if not images:
            logger.warning(f"区域 {region.name} 没有成功抓取任何区块")
            return None
            
        self.stitched_image = self._stitch_images(images)
        return self.stitched_image
        
    async def _fetch_single_chunk(self, chunk: ChunkCoord) -> Optional[Image.Image]:
        """抓取单个区块图像（将阻塞请求放入线程池，便于 Ctrl+C 及时生效）"""
        import asyncio
        url = self.BASE_URL.format(chunk_row=chunk.row, chunk_col=chunk.col)

        async def _request_once():
            loop = asyncio.get_running_loop()
            # 在线程中执行阻塞 requests.get，设定较短超时
            return await loop.run_in_executor(None, lambda: requests.get(url, timeout=10))

        for attempt in range(3):
            try:
                # 速率限制（异步）
                await self.image_limiter.wait_if_needed()

                resp = await _request_once()
                if resp.status_code == 200:
                    image = Image.open(BytesIO(resp.content))
                    logger.success(f"成功获取区块 ({chunk.row}, {chunk.col})")
                    return image
                else:
                    logger.warning(f"区块 ({chunk.row}, {chunk.col}) 请求失败: {resp.status_code}")

            except asyncio.CancelledError:
                # 支持任务被取消（例如 Ctrl+C）
                raise
            except Exception as e:
                logger.error(f"获取区块 ({chunk.row}, {chunk.col}) 失败 (尝试 {attempt + 1}/3): {e}")

            if attempt < 2:
                import asyncio as _a
                await _a.sleep(1)

        logger.error(f"区块 ({chunk.row}, {chunk.col}) 抓取失败")
        return None
        
    def _stitch_images(self, chunk_images: List[Tuple[ChunkCoord, Image.Image]]) -> Image.Image:
        """拼接多个区块图像"""
        if not chunk_images:
            raise ValueError("没有图像可拼接")
            
        # 计算画布大小
        rows = [chunk.row for (chunk, _img) in chunk_images]
        cols = [chunk.col for (chunk, _img) in chunk_images]
        
        min_row, max_row = min(rows), max(rows)
        min_col, max_col = min(cols), max(cols)
        
        canvas_width = (max_col - min_col + 1) * self.pic_size
        canvas_height = (max_row - min_row + 1) * self.pic_size
        
        # 创建画布
        canvas = Image.new('RGBA', (canvas_height, canvas_width), (0, 0, 0, 0)) # height是宽度，width是高度我不小心写反了
        
        # 粘贴各个区块
        for (chunk, image) in chunk_images:
            y_offset = (chunk.col - min_col) * self.pic_size
            x_offset = (chunk.row - min_row) * self.pic_size
            
            rgba_image = image.convert('RGBA')
            canvas.paste(rgba_image, (x_offset, y_offset), rgba_image)
            
        return canvas
        
    def analyze_progress(self, region: RegionConfig, stitched_image: Image.Image, output_dir: str = "images"):
        """分析项目进度"""
        if not region.projects:
            return
            
        for project in region.projects:
            try:
                progress_report = self.progress_tracker.analyze_project(
                    project,
                    stitched_image,
                    [(c.row, c.col) for c in region.chunks],
                    self.pic_size,
                )
                
                if progress_report:
                    self._print_progress_report(region.name, progress_report)
                    # 保存匹配图（仅显示已匹配像素，背景透明）
                    try:
                        self._save_match_image(region, project, progress_report, output_dir)
                    except Exception as _e:
                        logger.warning(f"保存匹配图失败: {project.get('name','unknown')} - {_e}")

                    # 保存CSV统计信息
                    try:
                        self._save_progress_csv(region, project, progress_report, output_dir)
                    except Exception as _e:
                        logger.warning(f"保存进度统计CSV失败: {_e}")

                    # 启动/更新贡献分析：只在可评估区域内、仅非透明像素；
                    # 状态按 0(未画)/1(已画未识别)/2(已识别) 管理，且每次拼接后刷新 0/1。
                    if project.get('stats', {}).get('contributors'):
                        self.contributor_analyzer.start_or_update(
                            project=project,
                            progress_report=asdict(progress_report),
                            region_chunks=[(c.row, c.col) for c in region.chunks],
                            pic_size=self.pic_size,
                            stitched_image=stitched_image,
                        )
                        
            except Exception as e:
                logger.error(f"分析项目进度失败 {project.get('name', 'unknown')}: {e}")
                
    def _print_progress_report(self, region_name: str, report):
        """打印进度报告（支持 ProgressReport 对象）"""
        name = getattr(report, 'name', None) or (report.get('name') if isinstance(report, dict) else '')
        total_target = getattr(report, 'total_target', None) if not isinstance(report, dict) else report.get('total_target')
        total_evaluable = getattr(report, 'total_evaluable', None) if not isinstance(report, dict) else report.get('total_evaluable')
        matched = getattr(report, 'matched', None) if not isinstance(report, dict) else report.get('matched')
        percent = getattr(report, 'percent', None) if not isinstance(report, dict) else report.get('percent')
        
        # 查找对应项目的 saved_images 数量
        saved_groups = 0
        for region in getattr(self, 'regions', []): # 查找保存图片数
            for proj in region.projects:
                if proj.get('name') == name:
                    saved_groups = proj.get('stats', {}).get('saved_images', 0)
                    break

        logger.info(f"\n[进度] 区域[{region_name}] 项目[{name}]")
        logger.info(f"  目标像素: {total_target}, 可评估: {total_evaluable}")
        logger.info(f"  匹配像素: {matched}, 完成度: {percent:.2f}%")
        logger.info(f"  保存记录: {saved_groups} 组 (总览与匹配图)")

        # 颜色统计
        cs = getattr(report, 'color_stats', None) if not isinstance(report, dict) else report.get('color_stats')
        if cs:
            logger.info("  颜色统计:")
            for color_stat in cs:
                pct = color_stat.get('percent', 0)
                msg = (
                    f"    {color_stat['color']}: {color_stat['matched']}/{color_stat['target']} (" 
                    f"{pct:.2f}%))" if isinstance(pct, (int,float)) else 
                    f"    {color_stat['color']}: {color_stat['matched']}/{color_stat['target']}"
                )
                logger.info(msg)
        
        # 接近完成：输出剩余像素坐标与颜色
        remaining_count = getattr(report, 'remaining_count', None) if not isinstance(report, dict) else report.get('remaining_count')
        remaining_pixels = getattr(report, 'remaining_pixels', None) if not isinstance(report, dict) else report.get('remaining_pixels')
        if isinstance(remaining_count, int) and remaining_count > 0 and remaining_pixels:
            ratio = (remaining_count / (total_evaluable or 1)) * 100
            logger.info(f"  剩余未涂: {remaining_count} 个 (~{ratio:.3f}%) —— 位置与颜色如下：")
            # 限制输出，防止意外刷屏（理论不超过50）
            for idx, p in enumerate(remaining_pixels[:200]):
                logger.info(f"    - (x={p['x']}, y={p['y']}), 颜色={p['color']}")
                      
    def save_stitched_image(self, region: RegionConfig, output_dir: str = "images"):
        """保存拼接后的图像"""
        if not self.stitched_image:
            logger.warning("没有图像可保存")
            return None

        # 清理文件名非法字符
        safe_region = ''.join(c for c in region.name if c.isalnum() or c in ('-', '_')) or 'region'
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        filename = f"Wplace_check_{safe_region}_{timestamp}.png"
        
        # 统一将输出目录定位到包根的上一级（项目根）下的指定目录
        base_dir = os.path.dirname(os.path.abspath(__file__))
        # 结构: output_dir/RegionName/
        out_dir = os.path.normpath(os.path.join(base_dir, '..', output_dir, safe_region))
        
        os.makedirs(out_dir, exist_ok=True)
        filepath = os.path.join(out_dir, filename)
        self.stitched_image.save(filepath, 'PNG')
        logger.success(f"图像已保存: {filepath}")

        # 删除超过上限的区域原图
        max_images = region.projects[0].get('stats', {}).get('max_saved_images', 5) if region.projects else 5
        if max_images > 0:
            import glob
            pattern = os.path.join(out_dir, f'Wplace_check_{safe_region}_*.png')
            history_files = sorted(glob.glob(pattern))
            while len(history_files) > max_images:
                oldest = history_files.pop(0)
                try:
                    os.remove(oldest)
                    logger.debug(f"清理旧总览图: {oldest}")
                except Exception as e:
                    logger.warning(f"无法删除旧图 {oldest}: {e}")

        return filepath

    def _save_match_image(self, region: RegionConfig, project: dict, progress_report, output_dir: str = "images"):
        """保存项目匹配图像（progress_report.match_image）。

        命名: match_<region>_<projectName>_<timestamp>.png
        内容: 仅已匹配的像素使用原色，其余透明。
        """
        match_img = getattr(progress_report, 'match_image', None)
        if match_img is None:
            return
        # 项目名
        proj_name = project.get('name') or getattr(progress_report, 'name', 'project')
        # 清理文件名非法字符
        safe_proj = ''.join(c for c in proj_name if c.isalnum() or c in ('-', '_')) or 'project'
        safe_region = ''.join(c for c in region.name if c.isalnum() or c in ('-', '_')) or 'region'
        timestamp = time.strftime('%Y%m%d-%H%M%S')
        
        # 确定输出目录：优先使用项目配置的 save_dir
        save_dir = project.get('save_dir')
        if save_dir:
            out_dir = save_dir
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            # 结构: output_dir/RegionName/ProjectName/
            out_dir = os.path.normpath(os.path.join(base_dir, '..', output_dir, safe_region, safe_proj))
            
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f'Wplace_match_{safe_region}_{safe_proj}_{timestamp}.png')
        match_img.save(out_path, 'PNG')
        logger.success(f"匹配图保存: {out_path}")
        
        # 删除超过上限的历史匹配图
        max_images = project.get('stats', {}).get('max_saved_images', 5)
        history_files = []
        if max_images > 0:
            import glob
            # 查找同特征的文件
            pattern = os.path.join(out_dir, f'Wplace_match_{safe_region}_{safe_proj}_*.png')
            history_files = sorted(glob.glob(pattern))
            while len(history_files) > max_images:
                oldest = history_files.pop(0)
                try:
                    os.remove(oldest)
                    logger.debug(f"清理旧匹配图: {oldest}")
                except Exception as e:
                    logger.warning(f"无法删除旧匹配图 {oldest}: {e}")
                    
        # 统计信息不再存入 config，而是直接使用剩余文件数
        saved_images = len(history_files) if max_images > 0 else 0
        stats = project.setdefault('stats', {})
        stats['saved_images'] = saved_images
        
    def _save_progress_csv(self, region: RegionConfig, project: dict, progress_report, output_dir: str = "images"):
        """保存项目进度统计信息到 CSV 文件"""
        name = getattr(progress_report, 'name', None) or (project.get('name') if isinstance(project, dict) else 'project')
        safe_proj = ''.join(c for c in name if c.isalnum() or c in ('-', '_')) or 'project'
        safe_region = ''.join(c for c in region.name if c.isalnum() or c in ('-', '_')) or 'region'
        
        # 确定输出目录：优先使用项目配置的 save_dir
        save_dir = project.get('save_dir')
        if save_dir:
            out_dir = save_dir
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            out_dir = os.path.normpath(os.path.join(base_dir, '..', output_dir, safe_region, safe_proj))
            
        os.makedirs(out_dir, exist_ok=True)
        csv_path = os.path.join(out_dir, f'progress_stats.csv')
        
        file_exists = os.path.exists(csv_path)
        timestamp = time.strftime('%Y%m%d-%H%M%S')
        total_target = getattr(progress_report, 'total_target', 0)
        total_evaluable = getattr(progress_report, 'total_evaluable', 0)
        matched = getattr(progress_report, 'matched', 0)
        percent = getattr(progress_report, 'percent', 0.0)
        color_stats = getattr(progress_report, 'color_stats', [])
        
        # 将颜色统计格式化为 "颜色名:已匹配/目标(百分比)|..." 字符串
        color_str = ""
        if color_stats:
            parts = []
            for sc in color_stats:
                pct = sc.get('percent', 0)
                parts.append(f"{sc['color']}:{sc['matched']}/{sc['target']}({pct:.1f}%)")
            color_str = "|".join(parts)
        
        try:
            with open(csv_path, mode='a', encoding='utf-8-sig', newline='') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(['记录时间(Timestamp)', '区域(Region)', '项目(Project)', '目标像素(Target)', '可评估像素(Evaluable)', '匹配像素(Matched)', '完成度% (Percent)', '颜色统计(Color Stats)'])
                writer.writerow([timestamp, region.name, name, total_target, total_evaluable, matched, f"{percent:.4f}", color_str])
        except Exception as e:
            logger.error(f"保存进度统计CSV失败: {e}")
            raise

    async def run_continuous_monitoring(self, output_dir: str = "images", iterations: Optional[int] = None):
        """持续监控模式"""
        count = 0
        import asyncio

        try:
            while not self._stop_event.is_set():
                if iterations and count >= iterations:
                    break

                logger.info(f"\n=== 第 {count + 1} 次抓取开始 ===")

                # 每轮抓取开始时，将贡献分析扫描从头开始（仅重置游标，原有进度保留）
                try:
                    self.contributor_analyzer.reset_scan_cursors()
                except Exception as _e:
                    logger.warning(f"重置贡献扫描游标失败: {_e}")

                for region in self.regions:
                    try:
                        stitched_image = await self.fetch_region(region)
                        if stitched_image:
                            self.analyze_progress(region, stitched_image, output_dir)
                            self.save_stitched_image(region, output_dir)
                    except asyncio.CancelledError:
                        raise
                    except Exception as e:
                        logger.error(f"处理区域 {region.name} 失败: {e}")

                count += 1

                if iterations and count >= iterations:
                    break

                if not self._stop_event.is_set():
                    wait_seconds = int(self.wait_time)
                    logger.info(f"等待 {wait_seconds // 60} 分钟后继续...")
                    # 使用异步 sleep，小步检查，便于响应 Ctrl+C
                    for _ in range(wait_seconds):
                        if self._stop_event.is_set():
                            break
                        await asyncio.sleep(1)

        finally:
            self.stop()
            
    def stop(self):
        """停止监控"""
        self._stop_event.set()
        self.contributor_analyzer.stop()
        
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=5.0)