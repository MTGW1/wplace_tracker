@echo off
chcp 65001 >nul
echo ========================================
echo        WPlace Tracker 启动脚本
echo ========================================
echo.

REM 检查Python是否安装
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到Python，请先安装Python 3.10+
    echo 下载地址: https://www.python.org/downloads/
    echo 安装时请勾选 "Add Python to PATH"
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist "venv" (
    echo [信息] 创建虚拟环境...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [错误] 创建虚拟环境失败
        pause
        exit /b 1
    )
) else (
    echo [信息] 使用现有虚拟环境
)

REM 激活虚拟环境
echo [信息] 激活虚拟环境...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [错误] 激活虚拟环境失败
    pause
    exit /b 1
)

REM 检查requirements.txt
if not exist "requirements.txt" (
    echo [信息] 创建默认requirements.txt...
    echo requests>=2.31.0 > requirements.txt
    echo Pillow>=10.0.0 >> requirements.txt
    echo aiohttp>=3.9.0 >> requirements.txt
)

REM 安装依赖
echo [信息] 安装依赖...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [警告] 依赖安装失败，尝试继续运行...
)

REM 显示帮助信息
echo.
echo ========================================
echo         可用参数:
echo ========================================
echo --once        : 只执行一次抓取
echo --iterations N: 执行N次抓取
echo --config PATH : 指定配置文件
echo --output DIR  : 指定输出目录
echo --rpm N       : 设置请求速率限制
echo.
echo 示例:
echo   start.bat --once
echo   start.bat --config wplace_chunk_track_config.json --rpm 20
echo   start.bat --output images --iterations 3
echo ========================================
echo.

REM 构建参数
set ARGS=
if "%1"=="--once" (
    set ARGS=--once
    shift
)

if "%1"=="--iterations" (
    set ARGS=%ARGS% --iterations %2
    shift
    shift
)

if "%1"=="--config" (
    set ARGS=%ARGS% --config %2
    shift
    shift
)

if "%1"=="--output" (
    set ARGS=%ARGS% --output %2
    shift
    shift
)

if "%1"=="--rpm" (
    set ARGS=%ARGS% --rpm %2
    shift
    shift
)

REM 运行程序
echo [信息] 启动WPlace Tracker...
echo 参数: %ARGS%
echo.

REM 在包目录中直接运行cli/main.py
python cli\main.py %ARGS%

REM 保存退出代码
set EXIT_CODE=%errorlevel%

REM 显示退出信息
echo.
if %EXIT_CODE% equ 0 (
    echo [信息] 程序正常退出
) else if %EXIT_CODE% equ 130 (
    echo [信息] 用户中断 (Ctrl+C)
) else (
    echo [错误] 程序异常退出，代码: %EXIT_CODE%
)

REM 暂停以便查看输出
pause
exit /b %EXIT_CODE%
