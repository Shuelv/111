# -*- coding: utf-8 -*-
"""校园网一键上下线 — GUI 版"""
import json
import os
import re
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import ddddocr
import requests

# === 配置 ===
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
USER_INDEX_PATH = os.path.join(APP_DIR, "user_index.txt")
DEFAULT_CONFIG = {
    "username": "",
    "password": "",
    "portal_host": "172.24.13.5",
}


def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# === 配色 ===
BG = "#f0f2f5"
CARD = "#ffffff"
PRIMARY = "#4a6cf7"
PRIMARY_HOVER = "#3b5de7"
DANGER = "#e74c3c"
DANGER_HOVER = "#c0392b"
TEXT = "#2d3436"
SUB_TEXT = "#636e72"
BORDER = "#dfe6e9"
SUCCESS = "#27ae60"
FONT = ("Microsoft YaHei UI", 10)
FONT_BOLD = ("Microsoft YaHei UI", 10, "bold")
FONT_TITLE = ("Microsoft YaHei UI", 18, "bold")


# === 网络操作 ===
class CampusNet:
    def __init__(self, config):
        self.cfg = config

    def _session(self):
        s = requests.Session()
        s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        s.headers["Accept-Encoding"] = "identity"
        return s

    def _get_portal_url(self, session):
        try:
            resp = session.get("http://httpbin.org/ip", timeout=10, allow_redirects=True)
        except requests.RequestException:
            resp = session.get(f"http://{self.cfg['portal_host']}/", timeout=10, allow_redirects=True)
        m = re.search(r"location\.href='([^']+)'", resp.text)
        if m:
            return m.group(1)
        for h in resp.history:
            if self.cfg["portal_host"] in h.url:
                return h.url
        return ""

    def login(self, callback):
        try:
            s = self._session()
            callback("正在连接 Portal...")
            portal_url = self._get_portal_url(s)
            if not portal_url:
                callback("无法连接 Portal，请检查 Wi-Fi。", False)
                return
            qs = portal_url[portal_url.find("?") + 1:] if "?" in portal_url else ""

            callback("正在识别验证码...")
            s.get(portal_url, timeout=10)
            code_resp = s.get(
                f"http://{self.cfg['portal_host']}/eportal/validcode",
                params={"rnd": str(time.time())}, timeout=10,
            )
            ocr = ddddocr.DdddOcr(show_ad=False)
            validcode = ocr.classification(code_resp.content).strip()

            callback(f"正在登录（验证码: {validcode}）...")
            login_url = f"http://{self.cfg['portal_host']}/eportal/InterFace.do?method=login"
            resp = s.post(login_url, data={
                "userId": self.cfg["username"],
                "password": self.cfg["password"],
                "service": "",
                "queryString": qs,
                "operatorPwd": "",
                "operatorUserId": "",
                "validcode": validcode,
                "passwordEncrypt": "false",
            }, timeout=10)

            if "success" in resp.text:
                try:
                    data = json.loads(resp.text)
                    if data.get("userIndex"):
                        with open(USER_INDEX_PATH, "w") as f:
                            f.write(data["userIndex"])
                except Exception:
                    pass
                callback("上线成功！已连接校园网。", True)
            elif "已在线" in resp.text:
                callback("账号已在其他设备在线，请稍后重试。", False)
            else:
                callback(f"认证失败：{resp.text[:120]}", False)
        except Exception as e:
            callback(f"错误：{e}", False)

    def logout(self, callback):
        try:
            host = self.cfg["portal_host"]
            callback("正在下线，请稍候...")

            # 读取 userIndex
            user_index = ""
            try:
                with open(USER_INDEX_PATH, "r") as f:
                    user_index = f.read().strip()
            except Exception:
                pass

            if user_index:
                s = self._session()
                resp = s.post(
                    f"http://{host}/eportal/InterFace.do?method=logout",
                    data={"userIndex": user_index}, timeout=10,
                )
                callback("已下线，校园网已断开。", True)
            else:
                s = self._session()
                s.get(f"http://{host}/eportal/offline.jsp", timeout=10)
                s.post(f"http://{host}/eportal/user.do?method=offline",
                       data={"btnSumbit": "下线"}, timeout=10)
                callback("已发送下线请求。", True)
        except Exception as e:
            callback(f"错误：{e}", False)


# === 圆角按钮 ===
class RoundedButton(tk.Canvas):
    """Canvas 实现的圆角按钮，支持 hover 和 disabled 状态。"""
    def __init__(self, parent, text, color, hover_color, command, width=240, height=48):
        super().__init__(parent, width=width, height=height,
                         bg=BG, highlightthickness=0, cursor="hand2")
        self._text = text
        self._color = color
        self._hover_color = hover_color
        self._command = command
        self._enabled = True
        self._hovering = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._draw()

    def _draw(self):
        self.delete("all")
        c = self._hover_color if self._hovering and self._enabled else self._color
        if not self._enabled:
            c = "#bdc3c7"
        r = 10
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        self.create_rounded_rect(2, 2, w - 2, h - 2, r, fill=c, outline=c)
        self.create_text(w // 2, h // 2, text=self._text,
                         fill="white", font=("Microsoft YaHei UI", 14, "bold"))

    def create_rounded_rect(self, x1, y1, x2, y2, r, **kw):
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **kw)

    def _on_enter(self, _):
        if self._enabled:
            self._hovering = True
            self._draw()

    def _on_leave(self, _):
        self._hovering = False
        self._draw()

    def _on_click(self, _):
        if self._enabled:
            self._command()

    def enable(self):
        self._enabled = True
        self.config(cursor="hand2")
        self._draw()

    def disable(self):
        self._enabled = False
        self.config(cursor="")
        self._draw()


# === GUI ===
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("校园网一键上下线")
        self.root.geometry("420x420")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)
        self.cfg = load_config()
        self.net = CampusNet(self.cfg)
        self._building = True
        self._build_ui()
        self._building = False
        # 如果没配置账号，弹窗提示
        if not self.cfg.get("username") or not self.cfg.get("password"):
            self.root.after(500, self.open_settings)

    def _build_ui(self):
        # 顶部栏
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill=tk.X, padx=20, pady=(20, 5))

        tk.Label(top, text="校园网认证", font=FONT_TITLE,
                 bg=BG, fg=TEXT).pack(side=tk.LEFT)

        gear_btn = tk.Label(top, text="⚙", font=("Segoe UI Symbol", 16),
                            bg=BG, fg=SUB_TEXT, cursor="hand2")
        gear_btn.pack(side=tk.RIGHT)
        gear_btn.bind("<Button-1>", lambda e: self.open_settings())

        # 分隔线
        tk.Frame(self.root, height=1, bg=BORDER).pack(fill=tk.X, padx=20, pady=(0, 10))

        # 状态卡片
        self.status_card = tk.Frame(self.root, bg=CARD, highlightthickness=0)
        self.status_card.pack(fill=tk.X, padx=20, pady=10)

        self.status_icon = tk.Label(self.status_card, text="●", font=("Segoe UI Symbol", 10),
                                    bg=CARD, fg=SUB_TEXT)
        self.status_icon.pack(side=tk.LEFT, padx=(12, 6), pady=10)

        self.status_label = tk.Label(
            self.status_card, text="就绪", font=FONT,
            bg=CARD, fg=SUB_TEXT, anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=10)

        # 按钮区
        btn_area = tk.Frame(self.root, bg=BG)
        btn_area.pack(expand=True, pady=15)

        self.login_btn = RoundedButton(
            btn_area, "上  线", PRIMARY, PRIMARY_HOVER,
            command=self.do_login,
        )
        self.login_btn.pack(pady=8)

        self.logout_btn = RoundedButton(
            btn_area, "下  线", DANGER, DANGER_HOVER,
            command=self.do_logout,
        )
        self.logout_btn.pack(pady=8)

        # 进度条
        self.progress = ttk.Progressbar(self.root, mode="indeterminate")

        # 底部提示
        bottom = tk.Frame(self.root, bg=BG)
        bottom.pack(fill=tk.X, padx=20, pady=(0, 15))
        tk.Label(bottom, text="需连接 Campus-Stu Wi-Fi",
                 font=("Microsoft YaHei UI", 8), bg=BG, fg="#b2bec3").pack()

    def set_ui_state(self, busy, status_text="", success=None):
        if busy:
            self.login_btn.disable()
            self.logout_btn.disable()
            self.progress.pack(fill=tk.X, padx=20, pady=(0, 5))
            self.progress.start()
            color = SUB_TEXT
        else:
            self.login_btn.enable()
            self.logout_btn.enable()
            self.progress.stop()
            self.progress.pack_forget()
            if success is True:
                color = SUCCESS
            elif success is False:
                color = DANGER
            else:
                color = SUB_TEXT
        self.status_label.config(text=status_text or "就绪", fg=color)
        self.status_icon.config(fg=color)

    def _on_result(self, msg, success=None):
        self.root.after(0, lambda: self.set_ui_state(False, msg, success))

    def do_login(self):
        if not self.cfg.get("username") or not self.cfg.get("password"):
            messagebox.showwarning("提示", "请先在设置中填写账号和密码。")
            self.open_settings()
            return
        self.set_ui_state(True, "正在上线...")
        threading.Thread(
            target=lambda: self.net.login(self._on_result), daemon=True,
        ).start()

    def do_logout(self):
        if not messagebox.askyesno("确认", "确定要断开校园网吗？"):
            return
        self.set_ui_state(True, "正在下线，请稍候...")
        threading.Thread(
            target=lambda: self.net.logout(self._on_result), daemon=True,
        ).start()

    def open_settings(self):
        SettingsDialog(self.root, self.cfg, self._on_saved)

    def _on_saved(self, new_cfg):
        self.cfg = new_cfg
        save_config(new_cfg)
        self.net = CampusNet(new_cfg)
        self.set_ui_state(False, "设置已保存", True)


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, cfg, callback):
        super().__init__(parent)
        self.cfg = dict(cfg)
        self.callback = callback
        self.title("设置")
        self.geometry("360x280")
        self.resizable(False, False)
        self.configure(bg=BG)
        self.transient(parent)
        self.grab_set()

        # 标题栏
        header = tk.Frame(self, bg=BG)
        header.pack(fill=tk.X, padx=15, pady=(15, 10))
        tk.Label(header, text="设置", font=FONT_TITLE, bg=BG, fg=TEXT).pack(side=tk.LEFT)

        # 表单卡片
        card = tk.Frame(self, bg=CARD)
        card.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))

        fields = [
            ("账号", "username"),
            ("密码", "password"),
            ("Portal 地址", "portal_host"),
        ]
        self.entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(card, text=label, font=FONT, bg=CARD, fg=TEXT).grid(
                row=i, column=0, sticky=tk.W, padx=(15, 5), pady=10)
            show = "•" if key == "password" else None
            e = tk.Entry(card, font=FONT, width=26, show=show,
                         relief=tk.SOLID, borderwidth=1)
            e.insert(0, cfg.get(key, ""))
            e.grid(row=i, column=1, padx=(5, 15), pady=10)
            if key == "password":
                e.config(fg="#888")
            self.entries[key] = e

        # 按钮
        btn_frame = tk.Frame(self, bg=BG)
        btn_frame.pack(pady=(5, 15))

        clear_btn = tk.Button(btn_frame, text="清除", font=FONT, width=8,
                              bg="#ff7675", fg="white", relief=tk.FLAT,
                              command=self.clear, cursor="hand2")
        clear_btn.pack(side=tk.LEFT, padx=8)

        cancel = tk.Button(btn_frame, text="取消", font=FONT, width=8,
                           bg=CARD, fg=TEXT, relief=tk.SOLID, borderwidth=1,
                           command=self.destroy, cursor="hand2")
        cancel.pack(side=tk.LEFT, padx=8)

        save = tk.Button(btn_frame, text="保存", font=FONT_BOLD, width=8,
                         bg=PRIMARY, fg="white", relief=tk.FLAT,
                         command=self.save, cursor="hand2")
        save.pack(side=tk.LEFT, padx=8)

    def save(self):
        for key, entry in self.entries.items():
            val = entry.get().strip()
            self.cfg[key] = val
        self.callback(self.cfg)
        self.destroy()

    def clear(self):
        if not messagebox.askyesno("确认", "确定要清除所有保存的配置吗？", parent=self):
            return
        self.cfg = dict(DEFAULT_CONFIG)
        self.callback(self.cfg)
        self.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
