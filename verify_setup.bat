@echo off
chcp 65001 >nul
echo ========================================
echo      WPlace Tracker 环境验证
echo ========================================
echo.

echo [1] 检查当前目录
echo   当前目录: %CD%
echo.

echo [2] 检查必要目录
if exist "cli\" (
    echo   ✓ cli目录存在
) else (
    echo   ✗ cli目录不存在
)

if exist "config\" (
    echo   ✓ config目录存在
) else (
    echo   ✗ config目录不存在
)

if exist "core\" (
    echo   ✓ core目录存在
) else (
    echo   ✗ core目录不存在
)

if exist "utils\" (
    echo   ✓ utils目录存在
) else (
    echo   ✗ utils目录不存在
)

echo.

echo [3] 检查必要文件
if exist "cli\main.py" (
    echo   ✓ 主程序文件存在
) else (
    echo   ✗ 主程序文件不存在
)

if exist "requirements.txt" (
    echo   ✓ 依赖文件存在
) else (
    echo   ✗ 依赖文件不存在
)

if exist "start.bat" (
    echo   ✓ Windows启动脚本存在
) else (
    echo   ✗ Windows启动脚本不存在
)

if exist "README.md" (
    echo   ✓ 文档存在
) else (
    echo   ✗ 文档不存在
)

echo.

echo [4] 检查Python
where python >nul 2>nul
if %errorlevel% equ 0 (
    python --version
    echo   ✓ Python已安装
) else (
    echo   ✗ Python未找到
    echo   请安装Python 3.10+并添加到PATH
)

echo.

echo [5] 检查虚拟环境
if exist "venv" (
    echo   ✓ 虚拟环境存在
) else (
    echo   ⚠ 虚拟环境不存在（首次运行时会自动创建）
)

echo.

echo ========================================
if exist "cli\main.py" (
    echo 验证完成！环境看起来正常。
    echo.
    echo 下一步：
    echo   1. 运行 start.bat --once 测试
    echo   2. 或运行 python config_generator.py 生成配置
) else (
    echo 验证失败！请确保在正确的目录。
    echo 应该在：d:\programs\wplace_tracker\wplace_tracker\wplace_tracker\
)
echo ========================================
echo.

pause