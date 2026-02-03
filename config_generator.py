#!/usr/bin/env python3
"""
WPlace Tracker 配置文件生成工具
帮助用户快速创建配置文件
"""

import json
import os
from typing import List, Tuple, Dict, Any


def generate_simple_config() -> Dict[str, Any]:
    """生成简单配置文件"""
    config = {
        "wait_minutes": 60,
        "rpm": 30,
        "info_rpm": 20,
        "pic_size": 1000,
        "regions": []
    }
    
    print("=" * 50)
    print("WPlace Tracker 配置文件生成工具")
    print("=" * 50)
    
    # 添加区域
    while True:
        print("\n" + "-" * 30)
        print("添加监控区域")
        print("-" * 30)
        
        name = input("区域名称（回车跳过）: ").strip()
        if not name:
            break
            
        desc = input("区域描述: ").strip()
        
        print("\n选择区域类型:")
        print("1. 离散区块列表")
        print("2. 矩形区域")
        choice = input("请选择 (1/2): ").strip()
        
        region = {
            "name": name,
            "desc": desc
        }
        
        if choice == "1":
            # 离散区块
            chunks = []
            print("\n输入区块坐标（格式: 行 列），空行结束:")
            while True:
                coord = input("坐标 (行 列): ").strip()
                if not coord:
                    break
                try:
                    row, col = map(int, coord.split())
                    chunks.append([row, col])
                except ValueError:
                    print("格式错误，请使用 '行 列' 格式")
            
            if chunks:
                region["chunks"] = chunks
            else:
                print("未添加任何区块，跳过此区域")
                continue
                
        elif choice == "2":
            # 矩形区域
            try:
                start_row = int(input("起始行: ").strip())
                end_row = int(input("结束行: ").strip())
                start_col = int(input("起始列: ").strip())
                end_col = int(input("结束列: ").strip())
                
                region["rect"] = {
                    "row": [start_row, end_row],
                    "col": [start_col, end_col]
                }
            except ValueError:
                print("输入错误，跳过此区域")
                continue
        else:
            print("无效选择，跳过此区域")
            continue
        
        # 添加项目配置
        add_project = input("为此区域添加项目配置？ (y/N): ").strip().lower()
        if add_project == 'y':
            projects = []
            while True:
                print("\n添加项目:")
                project_name = input("项目名称（回车跳过）: ").strip()
                if not project_name:
                    break
                    
                save_dir = input(f"保存目录 [默认: images/{project_name}]: ").strip()
                if not save_dir:
                    save_dir = f"images/{project_name}"
                
                project = {
                    "name": project_name,
                    "save_dir": save_dir,
                    "image_path": "",
                    "base_coord": {
                        "tl_x": 0,
                        "tl_y": 0,
                        "px_x": 0,
                        "px_y": 0
                    },
                    "stats": {
                        "colors": False,
                        "contributors": False,
                        "max_queries": 1000
                    }
                }
                
                # 配置分析选项
                enable_colors = input("启用颜色分析？ (y/N): ").strip().lower()
                if enable_colors == 'y':
                    project["stats"]["colors"] = True
                
                enable_contributors = input("启用贡献者分析？ (y/N): ").strip().lower()
                if enable_contributors == 'y':
                    project["stats"]["contributors"] = True
                
                projects.append(project)
            
            if projects:
                region["projects"] = projects
        
        config["regions"].append(region)
        
        more = input("\n添加更多区域？ (y/N): ").strip().lower()
        if more != 'y':
            break
    
    return config


def generate_quick_config() -> Dict[str, Any]:
    """生成快速配置（用于测试）"""
    return {
        "wait_minutes": 30,
        "rpm": 10,
        "info_rpm": 5,
        "pic_size": 1000,
        "regions": [
            {
                "name": "测试区域",
                "desc": "快速测试配置",
                "chunks": [
                    [1000, 1000],
                    [1001, 1000],
                    [1000, 1001]
                ]
            }
        ]
    }


def save_config(config: Dict[str, Any], filename: str = "my_config.json") -> None:
    """保存配置文件"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    print(f"\n✓ 配置文件已保存: {filename}")
    print(f"文件大小: {os.path.getsize(filename)} 字节")


def main():
    """主函数"""
    print("WPlace Tracker 配置文件生成工具")
    print("=" * 50)
    
    print("\n选择生成模式:")
    print("1. 交互式生成（推荐）")
    print("2. 快速测试配置")
    print("3. 查看示例配置")
    
    choice = input("\n请选择 (1/2/3): ").strip()
    
    if choice == "1":
        config = generate_simple_config()
    elif choice == "2":
        config = generate_quick_config()
    elif choice == "3":
        print("\n示例配置文件已保存为: example_config.json")
        print("请直接编辑该文件或复制其中的配置")
        return
    else:
        print("无效选择，使用交互式生成")
        config = generate_simple_config()
    
    if not config["regions"]:
        print("\n⚠ 未添加任何区域，生成空配置文件")
    
    # 保存配置
    filename = input("\n保存文件名 [默认: my_config.json]: ").strip()
    if not filename:
        filename = "my_config.json"
    
    if not filename.endswith('.json'):
        filename += '.json'
    
    save_config(config, filename)
    
    # 显示使用说明
    print("\n" + "=" * 50)
    print("使用说明:")
    print("=" * 50)
    print(f"1. 运行程序: start.bat --config {filename}")
    print(f"2. 或: python -m wplace_tracker.cli.main --config {filename}")
    print("\n建议首次运行时添加 --once 参数进行测试:")
    print(f"  start.bat --config {filename} --once")
    print("\n配置文件位置:", os.path.abspath(filename))
    
    # 显示配置摘要
    print("\n配置摘要:")
    print(f"- 等待时间: {config['wait_minutes']} 分钟")
    print(f"- 请求速率: {config['rpm']} RPM")
    print(f"- 区域数量: {len(config['regions'])}")
    
    total_chunks = 0
    for region in config["regions"]:
        if "chunks" in region:
            total_chunks += len(region["chunks"])
        elif "rect" in region:
            rect = region["rect"]
            rows = rect["row"][1] - rect["row"][0] + 1
            cols = rect["col"][1] - rect["col"][0] + 1
            total_chunks += rows * cols
    
    print(f"- 总区块数: {total_chunks}")
    
    if total_chunks > 100:
        print("\n⚠ 警告: 区块数量较多，建议:")
        print(f"  1. 降低 RPM 值（当前: {config['rpm']}）")
        print(f"  2. 增加等待时间（当前: {config['wait_minutes']} 分钟）")
        print(f"  3. 使用 --rpm 5 参数运行")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n错误: {e}")
    finally:
        input("\n按回车键退出...")