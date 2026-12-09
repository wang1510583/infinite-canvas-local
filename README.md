# Infinite Canvas 本地版

基于 [hero8152 的 Infinite Canvas](https://github.com/hero8152/Infinite-Canvas) 修改，包含本机启动脚本、Codex 原生生图和 API 设置密码验证。原项目许可见 [app/LICENSE](app/LICENSE)。

## Windows 安装

在仓库根目录打开 PowerShell，使用 Python 3.12 创建虚拟环境并安装依赖。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
```

首次启动前生成 API 设置页的密码配置。以下命令会提示输入密码，并将密码摘要保存到本机。已有配置时会保留原文件。

```powershell
if (-not (Test-Path -LiteralPath .settings-auth.json)) {
@'
import getpass
import hashlib
import json
import secrets
from pathlib import Path

password = getpass.getpass("API settings password: ")
if not 1 <= len(password) <= 128:
    raise SystemExit("Use a password between 1 and 128 characters.")
salt = secrets.token_bytes(32)
iterations = 600_000
password_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
with Path(".settings-auth.json").open("x", encoding="utf-8") as config:
    json.dump({"salt": salt.hex(), "iterations": iterations, "password_hash": password_hash.hex()}, config)
'@ | .\.venv\Scripts\python.exe -
}
```

双击 `启动.bat` 后打开 [本机画布](http://127.0.0.1:8013/)，双击 `停止.bat` 停止服务。生图平台可以在 API 设置页配置。Codex 原生生图需要在本机安装并登录 Codex CLI。

API 配置、画布和个人素材保存在本机。部署细节见 [部署说明](部署说明.md)。
