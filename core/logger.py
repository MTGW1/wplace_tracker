import os
import sys
import time
import json
import traceback
import inspect
import threading
import datetime
import pathlib
from typing import Optional



class Logger:

    def __init__(self):
        self.log_file_path = pathlib.Path("tomatos.log")
        self.log_file_path.touch(exist_ok=True)
        self.level_color = {
            "debug":   ("#808080", ""),    # 灰色
            "info":    ("#FFFFFF", ""),    # 白色
            "success": ("#7BCA7B", ""),    # 绿色
            "warning": ("#DEC520", ""),    # 黄色
            "error":   ("#F06723", ""),    # 橙色
            "critical":("#FF2A00", ""),    # 红色
            "trace":   ("#717171", ""),    # 浅灰色
            # HTTP 状态码
            "web_redirect":     ("", "#808080"), # 橙色
            "web_success":      ("", "#6EAC6E"), # 绿色
            "web_client_error": ("", "#A9961A"), # 黄色
            "web_server_error": ("", "#CD2605"), # 红色
            "web_retry":        ("", "#CA581F"), # 橙色
        }
        self.http_status_levels = {
            range(300, 400): "web_redirect",
            range(200, 300): "web_success",
            range(400, 500): "web_client_error",
            range(500, 600): "web_server_error",
        }
        self.time_color = "#64D7D7" # 青色
        self.caller_color = "#AE6CC6" # 函数名颜色
        self.module_color = "#D4B401" # 文件/模块名颜色
        self.lineno_color = "#FF69B4" # 行号颜色

        pass

    @staticmethod
    def color_to_ANSI(fcolor: str = "#FFFFFF", bcolor: str = "", style: str = 'normal', text: str = '') -> str:
        style_code = {
            'normal': '0',
            'bold': '1',
            'underline': '4',
            'blink': '5',
            'invert': '7',
            'removed': '9'
        }.get(style, '0')

        def hex_to_rgb(hex_color: str):
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        ansi_code = ''
        if style_code:
            ansi_code += f'\033[{style_code}m'
        if fcolor:
            r, g, b = hex_to_rgb(fcolor)
            ansi_code += f'\033[38;2;{r};{g};{b}m'
        if bcolor:
            r, g, b = hex_to_rgb(bcolor)
            ansi_code += f'\033[48;2;{r};{g};{b}m'
        ansi_code += text + '\033[0m'
        return ansi_code

    def _log(self, level: str, message: str):
        level_copy = level
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        frame = inspect.currentframe()
        outer_frames = inspect.getouterframes(frame)
        caller_frame = outer_frames[2]
        filename = os.path.basename(caller_frame.filename).rstrip('.py')
        caller = caller_frame.function
        lineno = caller_frame.lineno
        # 控制台输出
        is_num_level = isinstance(level, int)
        if is_num_level:
            for r in self.http_status_levels:
                if level in r:
                    level_copy = self.http_status_levels[r]
                    break
            else:
                level_copy = "info"
        fcolor, bcolor = self.level_color.get(level_copy, ("#FFFFFF", ""))
        # 如果level是数字，强制白字
        if is_num_level:
            fcolor = "#FFFFFF"
        time_str = self.color_to_ANSI(self.time_color, "", "normal", f"{now}")
        # 居中显示level（宽度12，居中填充）
        level_display = str(level)
        level_display = level_display.center(12)
        level_str = self.color_to_ANSI(fcolor, bcolor, 'bold', level_display)
        # 分别对 文件名 / 函数名 / 行号 着色
        file_part = self.color_to_ANSI(self.module_color, '', 'normal', filename)
        func_part = self.color_to_ANSI(self.caller_color, '', 'normal', caller)
        line_part = self.color_to_ANSI(self.lineno_color, '', 'normal', str(lineno))
        caller_str = f"{file_part}:{func_part}:{line_part}"
        print(f"{time_str} | {level_str} | {caller_str} | {message}")
        if level in ["error", "critical", "trace"]:
            tb = traceback.format_exc()
            if tb and tb != 'NoneType: None\n':
                print(self.color_to_ANSI("#565656", "", "normal", "============================================"))
                print(self.color_to_ANSI("#B7B7B7", "", "normal", tb.strip()))
                print(self.color_to_ANSI("#565656", "", "normal", "============================================"))

    # 写的依托
    def debug(self, message: str):
        self._log("debug", message)
    def info(self, message: str):
        self._log("info", message)
    def success(self, message: str):
        self._log("success", message)
    def warning(self, message: str):
        self._log("warning", message)
    def error(self, message: str):
        self._log("error", message)
    def critical(self, message: str):
        self._log("critical", message)
    def trace(self, message: str):
        self._log("trace", message)
    def http_status(self, status_code: int, message: str):
        self._log(status_code, message)

logger = Logger()

class ChatLogger:
    def __init__(self):
        self.usr_hash_color = "#FFA500" # 橙色
        self.chan_path_color = "#00FF00" # 绿色
        self.usr_name_color = "#1E90FF" # 道奇蓝
        self.timestamp_color = "#64D7D7" # 青色
        self.msg_color = "#FFFFFF" # 白色
        self.uac_prefix_map = {
            "owner": "⭐",
            "admin": "🔧",
            "system": "* ",
        }

    def log_message(self, usr_hash: str, chan_path: str, usr_name: str, message: str):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        usr_hash = str(usr_hash).center(12)
        usr_hash_str = Logger.color_to_ANSI(self.usr_hash_color, "", "normal", usr_hash)
        chan_path_str = Logger.color_to_ANSI(self.chan_path_color, "", "normal", chan_path)
        usr_name_str = Logger.color_to_ANSI(self.usr_name_color, "", "normal", usr_name)
        timestamp_str = Logger.color_to_ANSI(self.timestamp_color, "", "normal", timestamp)
        msg_str = Logger.color_to_ANSI(self.msg_color, "", "normal", message)
        # uac_prefix = self.uac_prefix_map.get(uac_level, "") 
        print(f"{timestamp_str} | {usr_hash_str} | {chan_path_str} : {usr_name_str}: {msg_str}")
        pass
chat_logger = ChatLogger()

def test_logger():
    logger.debug("This is a debug message.")
    logger.info("This is an info message.")
    logger.success("This is a success message.")
    logger.warning("This is a warning message.")
    logger.error("This is an error message.")
    logger.critical("This is a critical message.")
    logger.trace("This is a trace message.")
    try:
        raise ValueError("前途一片黑暗啊(悲)")
    except Exception:
        logger.trace("捕获到一个异常")
    logger.http_status(200, "This is a 200 OK message.")
    logger.http_status(301, "This is a 301 Redirect message.")
    logger.http_status(404, "This is a 404 Not Found message.")
    logger.http_status(500, "This is a 500 Internal Server Error message.")

    chat_logger.log_message("user_hash", "channel/path", "UserName", "Hello, world!")


if __name__ == "__main__":
    test_logger()
