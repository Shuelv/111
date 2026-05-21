# -*- coding: utf-8 -*-
"""校园网一键上下线

用法：
    python campus.py login    上线
    python campus.py logout   下线
    python campus.py status   查看状态

凭据：环境变量 CAMPUS_USER / CAMPUS_PWD，或脚本内默认值。
"""
import sys

USERNAME = "231498070542"
PASSWORD = "260173"


def main():
    if len(sys.argv) < 2:
        print("用法: python campus.py <login|logout|status>")
        sys.exit(1)

    cmd = sys.argv[1].lower()

    if cmd == "status":
        from campus_net import create_session
        s = create_session()
        try:
            r = s.get("http://www.baidu.com", timeout=5, allow_redirects=False)
            print("状态：已上线" if r.status_code < 400 else f"状态：HTTP {r.status_code}")
        except Exception:
            print("状态：未认证或网络不通")

    elif cmd == "login":
        from login import login
        ok = login(USERNAME, PASSWORD)
        sys.exit(0 if ok else 1)

    elif cmd == "logout":
        from logout import logout
        ok = logout()
        sys.exit(0 if ok else 1)

    else:
        print(f"未知命令: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
