"""冒烟脚本：手动检查接口层能否正常登录并拿到 token。

用法（在 mall_api_test 目录下）：python scripts/smoke_api.py
"""
import sys
from pathlib import Path

# 让脚本能 import 到项目根目录下的 api / config 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api.admin_auth_api import AdminAuthApi  # noqa: E402
from api.wx_auth_api import WxAuthApi  # noqa: E402
from config.config import Config  # noqa: E402

admin_api = AdminAuthApi()
r = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD)
body = r.json()
print("admin login:", r.status_code, "errno=", body.get("errno"), "errmsg=", body.get("errmsg"))
admin_token = body.get("data", {}).get("token")
print("admin token:", admin_token)

r_info = admin_api.info(admin_token)
print("admin info :", r_info.status_code, r_info.json().get("errno"),
      "name=", r_info.json().get("data", {}).get("name"))

wx_api = WxAuthApi()
r2 = wx_api.login(Config.WX_USERNAME, Config.WX_PASSWORD)
body2 = r2.json()
print("wx login   :", r2.status_code, "errno=", body2.get("errno"), "errmsg=", body2.get("errmsg"))
print("wx token   :", (body2.get("data", {}).get("token") or "")[:30], "...")
