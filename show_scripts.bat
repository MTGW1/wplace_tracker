@echo off
chcp 65001 >nul
echo ========================================
echo      WPlace Tracker 可用脚本
echo      （当前位置：包目录）
echo ========================================
echo.

echo [当前目录]
echo   %CD%
echo.

echo [1] 主启动脚本
echo   start.bat              - Windows一键启动（推荐）
echo   run.sh                 - Linux/macOS启动
echo   launch.ps1             - PowerShell高级启动
echo.

echo [2] 配置工具
echo   config_generator.py    - 交互式配置文件生成
echo   example_config.json    - 示例配置文件
echo   wplace_chunk_track_config.json - 主配置文件
echo.

echo [3] 文档
echo   README.md             - 完整文档
echo   QUICKSTART.md         - 5分钟快速开始
echo   INSTALL.md            - 安装指南
echo   USAGE_SUMMARY.md      - 使用摘要
echo   DIRECTORY_STRUCTURE.md - 目录结构说明
echo.

echo [4] 常用命令
echo   start.bat --once      - 测试运行
echo   start.bat --rpm 10    - 限速运行
echo   python config_generator.py - 生成配置
echo   python cli\main.py --help - 查看帮助
echo.

echo [5] 目录结构
echo   cli\                  - 命令行接口
echo   config\               - 配置模块
echo   core\                 - 核心功能
echo   utils\                - 工具模块
echo   images\               - 图像输出
echo   state\                - 状态保存
echo.

echo ========================================
echo 使用说明：
echo   1. 确保在此目录运行脚本
echo   2. 首次使用：start.bat --once 测试
echo   3. 生成配置：python config_generator.py
echo   4. 正式运行：start.bat --config my_config.json
echo ========================================
echo.

echo 提示：所有文件已放在正确位置，直接使用即可。
pause