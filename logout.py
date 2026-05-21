# -*- coding: utf-8 -*-
"""校园网下线 — Portal 直接断开（无需验证码）"""
import sys
from campus_net import create_session, portal_get, is_online, OFFLINE_PAGE, OFFLINE_ACTION


def logout() -> bool:
    """POST 到 Portal 的 offline 接口断开当前会话。"""
    s = create_session()

    print("[1/2] 访问下线页面...")
    resp = portal_get(s, OFFLINE_PAGE, timeout=10)
    if resp.status_code != 200:
        print(f"  无法访问下线页面 (HTTP {resp.status_code})，当前可能不在线。")
        return False

    print("[2/2] 提交下线请求...")
    resp = s.post(OFFLINE_ACTION, data={"btnSumbit": "下线"}, timeout=15)
    resp.encoding = "gbk"

    if "下线" in resp.text:
        print("  下线请求已提交。")

    # 确认是否已断网
    if not is_online(s):
        print("  已下线（外网不通）！")
        return True

    print("  提示：仍能访问外网，可能下线未生效，请手动检查。")
    return True


def main():
    print("=" * 50)
    print("  校园网一键下线")
    print("=" * 50)

    confirm = input("确认下线？按任意键继续，Ctrl+C 取消...")
    if confirm == "":
        pass  # allowed

    success = logout()
    if success:
        print("\n下线完成！")
    else:
        print("\n下线失败。")
        sys.exit(1)


if __name__ == "__main__":
    main()
