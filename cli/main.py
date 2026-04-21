#!/usr/bin/env python3
import argparse
import asyncio
import sys
import os

# 建议使用模块方式运行：python -m wplace_tracker.cli.main
# 若直接执行脚本，补充包根路径支持绝对导入
pkg_parent = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if pkg_parent not in sys.path:
    sys.path.insert(0, pkg_parent)

from wplace_tracker.core.fetcher import WPlaceFetcher
from wplace_tracker.core.logger import logger

def main():
    parser = argparse.ArgumentParser(description="WPlace区块监控工具")
    parser.add_argument("--once", action="store_true", help="仅执行一次")
    parser.add_argument("--iterations", type=int, help="执行次数")
    parser.add_argument("--config", type=str, help="配置文件路径")
    parser.add_argument("--output", type=str, default="images", help="输出目录")
    parser.add_argument("--rpm", type=int, help="请求速率限制")
    
    args = parser.parse_args()
    if not args.config:
        # 查找上级目录中的默认配置文件
        dir_path = os.path.dirname(os.path.abspath(__file__))
        default_config = os.path.join(dir_path, "wplace_chunk_track_config.json")
        parent_config = os.path.join(os.path.dirname(dir_path), "wplace_chunk_track_config.json")
        
        if os.path.isfile(default_config):
            args.config = default_config
        elif os.path.isfile(parent_config):
            args.config = parent_config
            
        if args.config:
            logger.info(f"使用默认配置文件: {args.config}")
    
    # 创建抓取器
    fetcher = WPlaceFetcher(args.config)
    
    # 设置RPM
    if args.rpm:
        fetcher.image_limiter.set_rpm(args.rpm)
        
    # 运行
    try:
        iterations = 1 if args.once else args.iterations
        asyncio.run(fetcher.run_continuous_monitoring(args.output, iterations))
    except KeyboardInterrupt:
        # 尽量优雅退出：通知后台线程停止并保存状态
        logger.info("\n收到 Ctrl+C，正在安全退出…")
        try:
            fetcher.stop()
        except Exception:
            pass
        return 130
    except Exception as e:
        logger.error(f"程序运行出错: {e}")
        return 1
        
    return 0

if __name__ == "__main__":
    sys.exit(main())