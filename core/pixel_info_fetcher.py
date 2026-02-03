import requests
import os
import json
import time
from typing import Tuple
from threading import Lock
import asyncio
import sys

# 尝试多种导入方式
logger = None
try:
    # 方式1：作为包导入
    from wplace_tracker.core.logger import logger
except ModuleNotFoundError:
    try:
        # 方式2：从当前目录导入
        from .logger import logger
    except (ModuleNotFoundError, ImportError):
        try:
            # 方式3：从父目录导入
            _here = os.path.abspath(__file__)
            _core_dir = os.path.dirname(_here)
            _pkg_dir = os.path.dirname(_core_dir)
            if _pkg_dir not in sys.path:
                sys.path.insert(0, _pkg_dir)
            from core.logger import logger
        except (ModuleNotFoundError, ImportError):
            # 方式4：创建简单的logger
            import logging
            logging.basicConfig(level=logging.INFO)
            logger = logging.getLogger(__name__)

# 延迟导入 aiohttp，防止部分环境下 import 卡死
_AIOHTTP_AVAILABLE = False
aiohttp = None
_ssl = None

def _try_import_aiohttp():
    global aiohttp, _ssl, _AIOHTTP_AVAILABLE
    if _AIOHTTP_AVAILABLE:
        return True
    try:
        import aiohttp
        import ssl as _ssl
        _AIOHTTP_AVAILABLE = True
        return True
    except Exception:
        return False

try:
    import cloudscraper
    _CLOUDSCRAPER_AVAILABLE = True
except Exception:
    _CLOUDSCRAPER_AVAILABLE = False

# 会话统一：优先 cloudscraper，可通过环境变量 WPLACE_NO_CLOUDSCRAPER=1 禁用
if _CLOUDSCRAPER_AVAILABLE and os.environ.get("WPLACE_NO_CLOUDSCRAPER") not in ("1", "true", "True"):
    _session = cloudscraper.create_scraper(
        browser={
            'browser': 'chrome',
            'platform': 'windows',
            'mobile': False
        }
    )
else:
    _session = requests.Session()

def get_pixel_info(cx: int, cy: int, x: int, y: int, color: Tuple[int, int, int, int]) -> dict:
    """获取像素信息，带 Cloudflare 挑战与 403 自适应降速与重试。

    支持两种 HTTP 客户端：
    - requests/cloudscraper（默认优先 cloudscraper）
    - aiohttp（设置环境变量 WPLACE_USE_AIOHTTP=1）
    """
    url = f"https://backend.wplace.live/s0/pixel/{cx}/{cy}?x={x}&y={y}"

    # 尝试按需导入 aiohttp
    if os.environ.get("WPLACE_USE_AIOHTTP") in ("1", "true", "True"):
        _try_import_aiohttp()

    # 可切换为 aiohttp
    use_aiohttp = os.environ.get("WPLACE_USE_AIOHTTP") in ("1", "true", "True") and _AIOHTTP_AVAILABLE

    # 强制原配置 rpm：默认只尝试一次，重试交给外部 RateLimiter/调度
    attempts = int(os.environ.get("WPLACE_INFO_ATTEMPTS", "1") or "1")
    if attempts < 1:
        attempts = 1
    data = {}
    last_exc = None
    for i in range(attempts):
        ua = _USER_AGENTS[i % len(_USER_AGENTS)] if i > 0 else None
        headers = _build_headers(ua)
        try:
            if use_aiohttp:
                async def _fetch_once():
                    ssl_ctx = _ssl.create_default_context()
                    timeout = aiohttp.ClientTimeout(total=12)
                    conn = aiohttp.TCPConnector(ssl=ssl_ctx)
                    async with aiohttp.ClientSession(timeout=timeout, connector=conn) as sess:
                        async with sess.get(url, headers=headers) as r:
                            status = r.status
                            text = await r.text()
                            if status == 403 or ("text/html" in r.headers.get('Content-Type','') and "Just a moment" in text[:1000]):
                                return status, text, r.headers
                            if r.headers.get('Content-Type','').startswith('application/json'):
                                return status, await r.json(content_type=None), r.headers
                            return status, text, r.headers

                status, payload, hdrs = asyncio.run(_fetch_once())
            else:
                # requests/cloudscraper 路径
                with _session_lock:
                    resp = _session.get(url, timeout=15, headers=headers)
                status = resp.status_code
                if status == 403 or _is_cf_challenge(resp):
                    payload, hdrs = resp.text, resp.headers
                else:
                    ct = resp.headers.get('Content-Type','')
                    if ct.startswith('application/json'):
                        payload, hdrs = resp.json(), resp.headers
                    else:
                        payload, hdrs = resp.text, resp.headers

            if status == 403 or (isinstance(payload, str) and "Just a moment" in payload[:1000]):
                _record_403()
                logger.warning(f"[pixel-info] 403/CF challenge (attempt {i+1}) url={url} rate={_current_403_rate()} resp_len={len(payload) if isinstance(payload,str) else 0}")
                _adaptive_sleep(0.4, i)
                continue
            if isinstance(payload, dict):
                data = payload
                break
            else:
                last_exc = RuntimeError(f"Unexpected content-type: {hdrs.get('Content-Type')}")
                _adaptive_sleep(0.3, i)
                continue
        except Exception as e:
            last_exc = e
            _adaptive_sleep(0.3, i)
            continue

    if not data:
        if last_exc:
            # 在重试多次之后仍无数据，抛出最后异常；上层可接住并做降速
            raise last_exc
        # 返回空结构
        return _empty_result(cx, cy, x, y, color)
    
    time.sleep(3)

    return _to_result(cx, cy, x, y, color, data)

# 与 get_wplace_chunk_info.py 对齐的 UA 列表
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0"
]

# 与 get_wplace_chunk_info.py 对齐的基础请求头（去除 HTTP/2 伪首部，保留常规字段）
_BASE_HEADERS = {
    "User-Agent": _USER_AGENTS[0],
    "Accept": "*/*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://backend.wplace.live/",
    "Origin": "https://backend.wplace.live",
    "Cookie": "cf_clearance=NNKBGt2tHSqI5fvEM1.xE6O70ZXj.AK1Ks3wbrqTBwE-1756216168-1.2.1.1-sFpv2ta4hQCD9ujOLf31HxtcOQNEtxv2lRB1zTYM2PC1wqKMgJAcrloR6hk1DpDJMqQPAuYOjqnnwVYdizyxNn9AuzmqK9ogdQ2s5ZYjzIZzKPLt.aZx7oAGQScxA_7WOqwH3ykMqep4oYq8TnuhB0IbCneoli719CT54.iNpbBzR0LHuJlJcsOR1humc02KYpebMHYRkiT_1lOAXL8ceCaUSKw0ZNMJeOsPXHvoSDA; j=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySWQiOjEwNjIxMjIxLCJzZXNzaW9uSWQiOiJCS1ZLT0hHWVplcVdYdkxVMGM4UXRuNGh0QWJIeHBPanFiZHA2UWxtS2Q4PSIsImlzcyI6IndwbGFjZSIsImV4cCI6MTc2Mzg2NTIwMCwiaWF0IjoxNzYyNTY5MjAwfQ.3AEtioVMjderJ1dWXBR8xFl8s8cNKzSO3j1lfhzdlxg; _cfuvid=yq_KZ2y2_osbA0tbSVDV_LByxlAyuODVnOQD91GaKfE-1762569200.2497046-1.0.1.1-OEjxQdYND0Q6zppIsEKW2oQ9TsbFk7P_E3N9ppVZFpg",  # 占位，实际值从环境变量注入
    "Sec-Ch-Ua": "\"Microsoft Edge\";v=\"142\", \"Chromium\";v=\"142\", \"Not:A-Brand\";v=\"99\"",
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": "\"Windows\""
}

def _build_headers(ua_override: str | None = None) -> dict:
    headers = dict(_BASE_HEADERS)
    if ua_override:
        headers["User-Agent"] = ua_override
    # 支持从环境变量注入 Cookie（增强点，不影响兼容）
    env_cookie = os.environ.get("WPLACE_COOKIE")
    if env_cookie:
        headers["Cookie"] = env_cookie
    # 允许通过环境变量追加/覆盖 (值应为 JSON 对象字符串)
    extra = os.environ.get("WPLACE_EXTRA_HEADERS")
    if extra:
        try:
            obj = json.loads(extra)
            if isinstance(obj, dict):
                for k, v in obj.items():
                    # 仍然过滤掉以 ':' 开头的非法首部，避免 requests 报错
                    if isinstance(k, str) and not k.startswith(":"):
                        headers[str(k)] = str(v)
        except Exception:
            pass
    return headers

_session_lock = Lock()
_CF_FAIL_WINDOW = 30  # 秒内统计403
_fail_times: list[float] = []  # 记录403时间戳
_dynamic_rpm = 0  # 占位：强制以外部 RateLimiter 为准，不在此处自调速
_last_prefetch = 0.0

def _is_cf_challenge(resp: requests.Response) -> bool:
    ct = resp.headers.get("Content-Type", "")
    if "text/html" in ct and "Just a moment" in resp.text[:1000]:
        return True
    return False

def _record_403():
    now = time.time()
    _fail_times.append(now)
    # 清理过期记录
    cutoff = now - _CF_FAIL_WINDOW
    while _fail_times and _fail_times[0] < cutoff:
        _fail_times.pop(0)

def _current_403_rate() -> int:
    return len(_fail_times)

def _adaptive_sleep(base: float, attempt: int):
    """为了强制遵守外部 RPM，这里不进行内部等待。"""
    return

def _to_result(cx: int, cy: int, x: int, y: int, color: Tuple[int, int, int, int], data: dict) -> dict:

    def _rgba_to_hex(c: Tuple[int, int, int, int] | Tuple[int, int, int]) -> str:   
        """将 (r,g,b[,a]) 转为 "#RRGGBB"，异常时回退白色。"""
        try:
            r, g, b = int(c[0]), int(c[1]), int(c[2])
            r = 0 if r < 0 else 255 if r > 255 else r
            g = 0 if g < 0 else 255 if g > 255 else g
            b = 0 if b < 0 else 255 if b > 255 else b
            return f"#{r:02X}{g:02X}{b:02X}"
        except Exception:
            return "#FFFFFF"
    painted_by = (data or {}).get("paintedBy", {})
    region = (data or {}).get("region", {})
    result = {
        "cx": cx,
        "cy": cy,
        "x": x,
        "y": y,
        "color": color,
        "paintedBy": painted_by,
        "region": region,
        "id": painted_by.get("id", 0),
        "name": painted_by.get("name", ""),
        "allianceId": painted_by.get("allianceId", 0),
        "allianceName": painted_by.get("allianceName", ""),
        "equippedFlag": painted_by.get("equippedFlag", 0),
        "regionId": region.get("regionId", 0),
        "cityId": region.get("cityId", 0),
        "regionName": region.get("regionName", ""),
        "number": region.get("number", 0),
        "countryId": region.get("countryId", 0),
    }
    # 可选：映射国家名
    try:
        countries_json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "wplace_countries.json")
        country_id = result.get("countryId", 0)
        if os.path.exists(countries_json_path) and country_id:
            with open(countries_json_path, "r", encoding="utf-8") as f:
                countries_data = json.load(f) or {}
                by_id = countries_data.get("byId", {})
                if str(country_id) in by_id:
                    country_name = by_id[str(country_id)].get("name", "")
                    result["countryName"] = country_name
                    region = dict(result.get("region") or {})
                    region["countryName"] = country_name
                    result["region"] = region
    except Exception:
        pass
    # 精简日志
    if result.get('name'):
        _hex = _rgba_to_hex(result.get('color', (0, 0, 0, 0)))
        logger.info(f"[pixel-info] {logger.color_to_ANSI(fcolor=_hex,text='██')} ({cx},{cy},{x},{y}) {result.get('name')} [{result.get('allianceName','')}] ")
    else:
        logger.info(f"[pixel-info] no painter ({cx},{cy},{x},{y})")
    return result

def _empty_result(cx: int, cy: int, x: int, y: int, color: Tuple[int, int, int, int]) -> dict:
    return _to_result(cx, cy, x, y, color, {})

def test_get_pixel_info():
    cx, cy, x, y = 100, 100, 10, 10
    color = (255, 0, 0, 255)
    try:
        result = get_pixel_info(cx, cy, x, y, color)
    except Exception as e:
        logger.error("[pixel-info] 测试寄了: %s" % e)