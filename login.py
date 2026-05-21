# -*- coding: utf-8 -*-
"""校园网上线 — Portal 认证"""
import sys
import ddddocr
from campus_net import (
    create_session, get_portal_params, download_captcha, LOGIN_URL
)


def login(user_id: str, password: str) -> bool:
    s = create_session()

    print("[1/3] 获取 Portal 参数...")
    portal_url = get_portal_params(s)
    qs = portal_url[portal_url.find("?") + 1:] if "?" in portal_url else ""
    print(f"  OK")

    print("[2/3] 识别验证码...")
    s.get(portal_url, timeout=10)
    img = download_captcha(s)
    ocr = ddddocr.DdddOcr(show_ad=False)
    validcode = ocr.classification(img).strip()
    print(f"  验证码: {validcode}")

    print("[3/3] 登录...")
    resp = s.post(LOGIN_URL, data={
        "userId": user_id,
        "password": password,
        "service": "",
        "queryString": qs,
        "operatorPwd": "",
        "operatorUserId": "",
        "validcode": validcode,
        "passwordEncrypt": "false",
    }, timeout=10)

    if "success" in resp.text:
        print("  登录成功！")
        return True
    elif "已在线" in resp.text or "already online" in resp.text.lower():
        print("  账号已在线（Portal 会话未过期），稍后重试。")
        return False
    else:
        print(f"  结果: {resp.text[:200]}")
        return "success" in resp.text


def main():
    import os
    user = os.environ.get("CAMPUS_USER", "231498070542")
    pwd = os.environ.get("CAMPUS_PWD", "260173")

    print("=" * 40)
    print("  校园网一键上线")
    print("=" * 40)

    ok = login(user, pwd)
    if ok:
        print("\n上线成功！")
    else:
        print("\n上线失败。")
        sys.exit(1)


if __name__ == "__main__":
    main()
