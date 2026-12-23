"""pytest 公共 fixture（全局生效）。

fixture 是 pytest 的“测试前置准备”：用例函数把 fixture 名写成参数，
pytest 会自动调用它并把返回值传进用例。

这里定义 4 个 session 级 fixture（整个测试会话只执行一次）：
  admin_api / admin_token  —— 后台管理端接口对象 + 登录 token
  wx_api    / wx_token     —— 小程序端接口对象 + 登录 token

注意：admin_token 是所有用例共用的“登录态”。需要测“退出登录使 token 失效”的用例，
请自己重新 login 拿一个独立 token，不要用这个共享 token，否则会影响其他用例。
"""
import pytest

from api.admin_auth_api import AdminAuthApi
from api.wx_auth_api import WxAuthApi
from config.config import Config


@pytest.fixture(scope="session")
def admin_api():
    return AdminAuthApi()


@pytest.fixture(scope="session")
def admin_token(admin_api):
    body = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD).json()
    assert body.get("errno") == 0, f"管理员登录失败，无法继续测试: {body}"
    return body["data"]["token"]


@pytest.fixture(scope="session")
def wx_api():
    return WxAuthApi()


@pytest.fixture(scope="session")
def wx_token(wx_api):
    body = wx_api.login(Config.WX_USERNAME, Config.WX_PASSWORD).json()
    assert body.get("errno") == 0, f"小程序用户登录失败，无法继续测试: {body}"
    return body["data"]["token"]
