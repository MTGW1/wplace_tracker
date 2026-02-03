import time
import random
from typing import Optional

class RateLimiter:
    """速率限制器"""
    
    def __init__(self, rpm: Optional[int] = None):
        self.rpm = rpm
        self._min_interval = 0.0
        self._last_request_time = 0.0
        
        if rpm:
            self.set_rpm(rpm)
            
    def set_rpm(self, rpm: Optional[int]):
        """设置每分钟请求数限制"""
        self.rpm = rpm
        if rpm and rpm > 0:
            self._min_interval = 60.0 / rpm
        else:
            self._min_interval = 0.0
            
    async def wait_if_needed(self):
        """异步接口：若需要则等待到下一次可发送时间（用于 async 场景）。"""
        if not self.rpm or self._min_interval <= 0:
            return

        now = time.monotonic()
        if self._last_request_time > 0:
            elapsed = now - self._last_request_time
            if elapsed < self._min_interval:
                wait_time = self._min_interval - elapsed + random.uniform(0, 0.05)
                if wait_time > 0:
                    # 使用异步 sleep，避免阻塞事件循环
                    import asyncio
                    await asyncio.sleep(wait_time)

        self._last_request_time = time.monotonic()

    def wait_blocking(self):
        """同步接口：在非 async/线程环境中调用，功能同上。"""
        if not self.rpm or self._min_interval <= 0:
            return

        now = time.monotonic()
        if self._last_request_time > 0:
            elapsed = now - self._last_request_time
            if elapsed < self._min_interval:
                wait_time = self._min_interval - elapsed + random.uniform(0, 0.05)
                if wait_time > 0:
                    time.sleep(wait_time)

        self._last_request_time = time.monotonic()