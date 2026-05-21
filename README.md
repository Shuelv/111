# 校园网一键上下线

适用于锐捷 RG-SAM+ Portal 认证的校园网自动登录/注销工具。

## 使用方式

### GUI（推荐）

```bash
pip install -r requirements.txt
python campus_gui.py
```

打包为 EXE：

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name CampusNet --collect-all ddddocr --collect-all onnxruntime --collect-all opencv-python campus_gui.py
```

### 命令行

```bash
python campus.py login     # 上线
python campus.py logout    # 下线
python campus.py status    # 查看状态
```

## 配置

首次运行自动弹出设置窗口，填写账号密码和 Portal 地址后保存。也可手动创建 `config.json`：

```json
{
  "username": "",
  "password": "",
  "portal_host": "172.24.13.5"
}
```

## 原理

- **上线**：触发 Portal 拦截 → 获取验证码 → OCR 识别 → POST 登录接口
- **下线**：使用登录时返回的 userIndex → POST 注销接口

## 已知限制

- Portal 会话有一小时左右的缓存，同账号下线后需等待才能重新上线
- 仅测试过锐捷 RG-SAM+ 系统，其他 Portal 可能需调整接口参数
