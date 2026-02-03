#!/bin/bash
# WPlace Tracker Linux/macOS 启动脚本

set -e  # 遇到错误时退出

echo "========================================"
echo "      WPlace Tracker 启动脚本"
echo "========================================"
echo ""

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到Python3，请先安装Python 3.10+"
    echo "Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "macOS: brew install python"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "[信息] 创建虚拟环境..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "[错误] 创建虚拟环境失败"
        exit 1
    fi
else
    echo "[信息] 使用现有虚拟环境"
fi

# 激活虚拟环境
echo "[信息] 激活虚拟环境..."
source venv/bin/activate
if [ $? -ne 0 ]; then
    echo "[错误] 激活虚拟环境失败"
    exit 1
fi

# 检查requirements.txt
if [ ! -f "requirements.txt" ]; then
    echo "[信息] 创建默认requirements.txt..."
    cat > requirements.txt << EOF
requests>=2.31.0
Pillow>=10.0.0
aiohttp>=3.9.0
EOF
fi

# 安装依赖
echo "[信息] 安装依赖..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "[警告] 依赖安装失败，尝试继续运行..."
fi

# 显示帮助信息
echo ""
echo "========================================"
echo "         可用参数:"
echo "========================================"
echo "--once        : 只执行一次抓取"
echo "--iterations N: 执行N次抓取"
echo "--config PATH : 指定配置文件"
echo "--output DIR  : 指定输出目录"
echo "--rpm N       : 设置请求速率限制"
echo ""
echo "示例:"
echo "  ./run.sh --once"
echo "  ./run.sh --config wplace_chunk_track_config.json --rpm 20"
echo "  ./run.sh --output images --iterations 3"
echo "========================================"
echo ""

# 构建参数
ARGS=""
while [[ $# -gt 0 ]]; do
    case $1 in
        --once)
            ARGS="$ARGS --once"
            shift
            ;;
        --iterations)
            ARGS="$ARGS --iterations $2"
            shift 2
            ;;
        --config)
            ARGS="$ARGS --config $2"
            shift 2
            ;;
        --output)
            ARGS="$ARGS --output $2"
            shift 2
            ;;
        --rpm)
            ARGS="$ARGS --rpm $2"
            shift 2
            ;;
        *)
            echo "[警告] 未知参数: $1"
            shift
            ;;
    esac
done

# 运行程序
echo "[信息] 启动WPlace Tracker..."
echo "参数: $ARGS"
echo ""

# 在包目录中直接运行cli/main.py
python cli/main.py $ARGS

EXIT_CODE=$?

# 显示退出信息
echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "[信息] 程序正常退出"
elif [ $EXIT_CODE -eq 130 ]; then
    echo "[信息] 用户中断 (Ctrl+C)"
else
    echo "[错误] 程序异常退出，代码: $EXIT_CODE"
fi

exit $EXIT_CODE
