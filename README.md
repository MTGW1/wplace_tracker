# WPlace Tracker

> *你说的对，但是《Wplace》是由圣遗物工作组自主研发的一款全新开放世界绘画游戏。游戏发生在一个被称作「谷歌地图」的知名地图软件的副本，在这里，被巴西人选中的玩家将被授予「像素点」，导引水滴之力。你将扮演一位名为「玩家」的普通角色，在漫长的绘画过程中遇见各种物种多样、性格迥异的其他玩家，和他们一起互相绘画，发现游离在世间的牛鬼蛇神——同时，逐步发掘「巴西人的浮木」不存在的真相。*

一个用于监控和抓取 WPlace 区块图像的自动化工具。

## 功能特性

- **自动抓取**：定时抓取指定区块的图像
- **进度跟踪**：记录每个区块的抓取进度和状态
- **颜色分析**：分析图像颜色分布和变化
- **贡献者分析**：识别区块的主要贡献者
- **速率控制**：可配置的请求速率限制
- **自动保存**：按项目分类保存图像

## 快速开始

### 方法一：使用启动脚本（推荐）

```bash
# Windows
start.bat

# Linux/macOS
./run.sh

# PowerShell（高级选项）
pwsh ./launch.ps1
```

### 方法二：手动运行

1. **安装依赖**
```bash
pip install -r requirements.txt
```

2. **运行程序**
```bash
# 基本用法（在包目录中）
python cli/main.py

# 查看帮助
python cli/main.py --help

# 或使用模块方式（从项目根目录）
cd ..
python -m wplace_tracker.cli.main --help
```

## 配置文件说明

配置文件用于定义要监控的区块。可以使用 `config_generator.py` 工具生成配置文件。

### 基本结构
```json
{
  "wait_minutes": 60,        // 抓取间隔（分钟）
  "rpm": 30,                 // 图像请求速率（每分钟请求数）
  "regions": [               // 区域列表
    {
      "name": "区域名称",
      "chunks": [            // 离散区块坐标
        [1713, 788],
        [1714, 788]
      ]
    }
  ]
}
```

## 项目结构

```
wplace_tracker/
├── cli/                    # 命令行接口
│   └── main.py            # 主入口
├── config/                # 配置相关
├── core/                  # 核心功能
├── utils/                 # 工具类
├── images/               # 图像输出目录
├── state/                # 状态保存目录
├── scripts/              # 辅助脚本
├── start.bat            # Windows启动脚本
├── run.sh               # Linux/macOS启动脚本
├── launch.ps1           # PowerShell启动脚本
├── config_generator.py  # 配置文件生成工具
├── example_config.json  # 示例配置文件
├── requirements.txt     # Python依赖
└── README.md           # 本文档
```

## 使用示例

### 示例1：生成配置文件
```bash
python config_generator.py
```

### 示例2：测试运行
```bash
start.bat --config example_config.json --once
```

### 示例3：正式监控
```bash
start.bat --config my_config.json
```

## 常见问题

### Q1: PowerShell 脚本无法执行
```powershell
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Q2: Python 未找到
- 请从 [python.org](https://www.python.org/downloads/) 安装 Python 3.10+
- 安装时勾选 "Add Python to PATH"

### Q3: 请求被限制
- 降低 RPM 值：`--rpm 10`
- 增加等待时间：修改配置文件中的 `wait_minutes`

## 许可证

本项目仅供学习和研究使用，请遵守相关网站的使用条款。
