# -*- coding: utf-8 -*-
"""校园网一键上下线 — 核心模块"""
import requests
import re
import urllib.parse

PORTAL_HOST = "172.24.13.5"
PORTAL_BASE = f"http://{PORTAL_HOST}"
LOGIN_URL = f"{PORTAL_BASE}/eportal/InterFace.do?method=login"
CAPTCHA_URL = f"{PORTAL_BASE}/eportal/validcode"
PROBE_URL = "http://www.baidu.com"


def create_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept-Encoding": "identity",
    })
    return s


def get_portal_params(session: requests.Session) -> str:
    """访问外网触发 Portal 拦截，返回登录页 URL 完整 query string。"""
    resp = session.get("http://httpbin.org/ip", timeout=10, allow_redirects=True)
    # 从 JS 重定向脚本中提取 portal URL
    m = re.search(r"location\.href='([^']+)'", resp.text)
    if m:
        return m.group(1)
    # 或从 HTTP 重定向中提取
    for h in resp.history:
        if PORTAL_HOST in h.url:
            return h.url
    return ""


def download_captcha(session: requests.Session) -> bytes:
    import time
    resp = session.get(CAPTCHA_URL, params={"rnd": str(time.time())}, timeout=10)
    return resp.content
