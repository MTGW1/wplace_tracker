#!/bin/bash

# ==============================================================================
# WPlace Tracker - 后台静默运行控制脚本
# ==============================================================================

# 配置信息
APP_NAME="WPlace_Tracker"
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
MAIN_FILE="$SCRIPT_DIR/cli/main.py"
LOG_FILE="$SCRIPT_DIR/tracker.log"
PID_FILE="$SCRIPT_DIR/tracker.pid"

# 尝试寻找虚拟环境中的 python (上一级目录的venv或者脚本目录的venv)
if [ -f "/root/venv/bin/python3.12" ]; then
    PYTHON_CMD="/root/venv/bin/python3.12"
elif [ -f "$SCRIPT_DIR/../venv/bin/python3.12" ]; then
    PYTHON_CMD="$SCRIPT_DIR/../venv/bin/python3.12"
elif [ -f "$SCRIPT_DIR/venv/bin/python3.12" ]; then
    PYTHON_CMD="$SCRIPT_DIR/venv/bin/python3.12"
else
    PYTHON_CMD="python3"
fi

MAX_LOG_SIZE=$((100 * 1024 * 1024)) # 最大日志大小 100MB

# 检查日志大小并轮转
check_log_size() {
    if [ -f "$LOG_FILE" ]; then
        file_size=$(stat -c%s "$LOG_FILE" 2>/dev/null || stat -f%s "$LOG_FILE" 2>/dev/null)
        if [ "$file_size" -ge "$MAX_LOG_SIZE" ]; then
            echo "日志超过 100MB，正在轮转备份..."
            mv "$LOG_FILE" "${LOG_FILE}.old"
            touch "$LOG_FILE"
        fi
    fi
}

start() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        echo "$APP_NAME 已经在运行中 (PID: $(cat $PID_FILE))."
        return 1
    fi

    check_log_size

    echo "正在启动 $APP_NAME ..."
    # 使用 nohup 在后台静默运行，并忽略挂断信号
    # PYTHONUNBUFFERED=1 确保 Python 不缓存输出，直接写入日志
    PYTHONUNBUFFERED=1 nohup $PYTHON_CMD -u "$MAIN_FILE" >> "$LOG_FILE" 2>&1 &
    PID=$!
    echo $PID > "$PID_FILE"
    echo "$APP_NAME 已启动 (PID: $PID). 日志正在写入 $LOG_FILE"
}

stop() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        PID=$(cat "$PID_FILE")
        echo "正在停止 $APP_NAME (PID: $PID)..."
        # 发送SIGINT信号以触发安全退出逻辑
        kill -2 $PID
        
        # 等待进程退出
        for i in {1..10}; do
            if kill -0 $PID 2>/dev/null; then
                sleep 1
            else
                break
            fi
        done
        
        # 如果还在运行则强制杀死
        if kill -0 $PID 2>/dev/null; then
            echo "正常退出超时，正在强制停止..."
            kill -9 $PID
        fi
        
        rm -f "$PID_FILE"
        echo "$APP_NAME 已停止."
    else
        echo "$APP_NAME 未在运行."
        rm -f "$PID_FILE"
    fi
}

status() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        echo "$APP_NAME 正在后台运行 (PID: $(cat $PID_FILE))."
    else
        echo "$APP_NAME 未在运行."
    fi
}

log() {
    if [ -f "$LOG_FILE" ]; then
        echo "实时跟踪日志输出 (按 Ctrl+C 退出):"
        tail -f "$LOG_FILE"
    else
        echo "日志文件不存在: $LOG_FILE"
    fi
}

case "$1" in
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        stop
        sleep 2
        start
        ;;
    status)
        status
        ;;
    log)
        log
        ;;
    *)
        echo "用法: $0 {start|stop|restart|status|log}"
        exit 1
        ;;
esac

exit 0