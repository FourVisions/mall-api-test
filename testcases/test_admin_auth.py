"""后台管理端认证接口用例。

被测接口（源码 AdminAuthController.java）：
  POST /admin/auth/login     登录
  GET  /admin/auth/info      当前管理员信息（需 token）
  POST /admin/auth/logout    退出登录（需 token）
  GET  /admin/auth/kaptcha   获取验证码

响应规范（ResponseUtil.java）：
  errno=0 成功；401 参数不对；501 请登录；502 系统内部错误；605 管理员账号或密码不正确
"""
import uuid

import pytest

from api.admin_auth_api import AdminAuthApi
from config.config import Config

BASE = "/admin/auth"


def _login_raw(admin_api, payload):
    """绕过封装直接发原始 JSON（用于测缺字段/错类型等异常入参）。"""
    return admin_api.request("POST", f"{BASE}/login", json=payload)


class TestAdminLoginNormal:
    """正常场景：正确账号密码登录"""

    def test_login_success(self, admin_api):
        """正确账号密码登录成功：errno=0，返回 token 和 adminInfo"""
        resp = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD)
        body = resp.json()
        assert resp.status_code == 200
        assert body["errno"] == 0
        assert body["errmsg"] == "成功"
        assert body["data"]["adminInfo"]["nickName"] == Config.ADMIN_USERNAME
        assert body["data"]["adminInfo"]["avatar"].startswith("http")
        assert body["data"]["token"]

    def test_login_token_is_uuid(self, admin_api):
        """后台 token 是 36 位 UUID 字符串"""
        token = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD).json()["data"]["token"]
        assert isinstance(token, str)
        assert len(token) == 36
        uuid.UUID(token)  # 解析失败会抛 ValueError

    def test_login_twice_returns_different_token(self):
        """两个独立客户端分别登录：生成不同 token（各自独立的会话）

        注意：同一个 requests.Session 会带上 JSESSIONID Cookie，第二次登录复用同一会话，
        返回的 token 相同——所以这里新建两个 AdminAuthApi 实例模拟两个独立客户端。
        """
        t1 = AdminAuthApi().login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD).json()["data"]["token"]
        t2 = AdminAuthApi().login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD).json()["data"]["token"]
        assert t1 != t2

    def test_login_ignores_extra_fields(self, admin_api):
        """多余字段不影响登录（后端只取 username/password）"""
        resp = _login_raw(admin_api, {"username": Config.ADMIN_USERNAME,
                                      "password": Config.ADMIN_PASSWORD,
                                      "extra": "unexpected"})
        assert resp.json()["errno"] == 0

    def test_kaptcha_returns_base64_image(self, admin_api):
        """获取验证码：返回 data:image/jpeg;base64 开头的数据"""
        resp = admin_api.kaptcha()
        body = resp.json()
        assert resp.status_code == 200
        assert body["errno"] == 0
        assert body["data"].startswith("data:image/jpeg;base64,")
        assert len(body["data"]) > 100


class TestAdminLoginAbnormal:
    """异常 / 边界场景：错误密码、不存在用户、缺失参数、非法格式"""

    def test_login_wrong_password(self, admin_api):
        """密码错误：HTTP 200 但业务码 errno=605，密码错误时 data 是验证码图片"""
        resp = admin_api.login(Config.ADMIN_USERNAME, "wrong-password")
        body = resp.json()
        assert resp.status_code == 200
        assert body["errno"] == 605
        assert body["errmsg"] == "用户帐号或密码不正确"
        assert body["data"].startswith("data:image/jpeg;base64,")

    def test_login_username_not_exist(self, admin_api):
        """用户名不存在：errno=605，提示语与密码错误相同（不暴露账号是否存在）"""
        resp = admin_api.login("no_such_user_autotest", Config.ADMIN_PASSWORD)
        body = resp.json()
        assert body["errno"] == 605
        assert body["errmsg"] == "用户帐号或密码不正确"

    def test_login_password_case_sensitive(self, admin_api):
        """密码大小写敏感：ADMIN123 不能登录"""
        resp = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD.upper())
        assert resp.json()["errno"] == 605

    def test_login_username_with_spaces(self, admin_api):
        """用户名前后带空格：不做 trim，登录失败"""
        resp = admin_api.login(f" {Config.ADMIN_USERNAME} ", Config.ADMIN_PASSWORD)
        assert resp.json()["errno"] == 605

    def test_login_sql_injection_username(self, admin_api):
        """SQL 注入字符串作为用户名：不能绕过登录，返回 605 而非系统错误"""
        resp = admin_api.login("admin123' or '1'='1", "anything")
        body = resp.json()
        assert body["errno"] == 605
        assert body["errmsg"] == "用户帐号或密码不正确"

    def test_login_long_username(self, admin_api):
        """超长用户名（1000 字符）：优雅失败，不报 5xx"""
        resp = admin_api.login("a" * 1000, Config.ADMIN_PASSWORD)
        assert resp.status_code == 200
        assert resp.json()["errno"] == 605

    @pytest.mark.parametrize("payload", [
        {},                                                   # 空 JSON
        {"username": Config.ADMIN_USERNAME},                  # 缺 password
        {"password": Config.ADMIN_PASSWORD},                  # 缺 username
        {"username": "", "password": ""},                     # 空字符串
        {"username": "", "password": Config.ADMIN_PASSWORD},  # 用户名为空
        {"username": Config.ADMIN_USERNAME, "password": ""},  # 密码为空
    ], ids=["empty_json", "no_password", "no_username",
            "both_empty", "blank_username", "blank_password"])
    def test_login_missing_or_empty_params(self, admin_api, payload):
        """缺字段或空字符串：errno=401 参数不对"""
        resp = _login_raw(admin_api, payload)
        body = resp.json()
        assert resp.status_code == 200
        assert body["errno"] == 401
        assert body["errmsg"] == "参数不对"

    def test_login_malformed_json(self, admin_api):
        """请求体不是合法 JSON：errno=401 参数不对"""
        resp = admin_api.request("POST", f"{BASE}/login",
                                 data='{"username": "admin123"',
                                 headers={"Content-Type": "application/json"})
        assert resp.json()["errno"] == 401

    def test_login_null_credentials(self, admin_api):
        """边界：字段值为 JSON null 时，实际返回 605（null 被当成字符串 "null" 参与查询）

        这是一个探索性发现：不是 401 参数不对，而是走了账号不存在的分支。
        """
        resp = _login_raw(admin_api, {"username": None, "password": None})
        assert resp.json()["errno"] == 605

    def test_login_with_get_method(self, admin_api):
        """用 GET 访问登录接口（方法不允许）：实际返回 200 + errno=502 系统内部错误

        发现点：HTTP 状态码不是 405，而是被全局异常处理器包装成 502，记录为待确认问题。
        """
        resp = admin_api.request("GET", f"{BASE}/login")
        assert resp.status_code == 200
        assert resp.json()["errno"] == 502


class TestAdminAuthSession:
    """登录态相关：info / logout / 未登录访问"""

    def test_info_with_valid_token(self, admin_api, admin_token):
        """带有效 token 查管理员信息：返回 name、roles、perms"""
        body = admin_api.info(admin_token).json()
        assert body["errno"] == 0
        assert body["data"]["name"] == Config.ADMIN_USERNAME
        assert isinstance(body["data"]["roles"], list)
        assert isinstance(body["data"]["perms"], list)

    def test_info_without_token(self):
        """不带 token 且无 Cookie：302 重定向到 /admin/auth/401，最终返回 501 请登录

        注意：要用一个全新的 AdminAuthApi（干净 Cookie），否则会带上之前登录留下的
        JSESSIONID Cookie，请求会被当成已登录（见 test_info_with_cookie_only）。
        """
        resp = AdminAuthApi().info(None)
        assert resp.status_code == 200
        assert len(resp.history) >= 1 and resp.history[0].status_code == 302
        assert resp.url.endswith("/admin/auth/401")
        assert resp.json()["errno"] == 501
        assert resp.json()["errmsg"] == "请登录"

    def test_info_with_cookie_only(self, admin_api, admin_token):
        """探索性发现：只带登录时种下的 JSESSIONID Cookie、不带 token 头，也能查 info 成功

        源码 AdminWebSessionManager.getSessionId() 在 header 为空时回退到父类（读 Cookie）。
        实际结果 errno=0，登录态可由 Cookie 维持。
        """
        assert admin_token
        resp = admin_api.info(None)
        assert resp.status_code == 200
        assert resp.json()["errno"] == 0
        assert resp.json()["data"]["name"] == Config.ADMIN_USERNAME

    def test_info_with_invalid_token(self, admin_api):
        """伪造 token：返回 501 请登录"""
        resp = admin_api.info("this-token-does-not-exist")
        assert resp.json()["errno"] == 501

    def test_info_with_wx_token_rejected(self, admin_api, wx_token):
        """拿小程序端 token 冒充后台 token：应被拒绝（501）"""
        resp = admin_api.info(wx_token)
        assert resp.json()["errno"] == 501

    def test_logout_without_token(self, admin_api):
        """未登录调用退出：返回 501 请登录"""
        resp = admin_api.logout(None)
        assert resp.json()["errno"] == 501

    def test_logout_invalidates_token(self, admin_api):
        """退出登录后，同一个 token 再查 info 应返回 501（用独立新 token，不影响共享 fixture）"""
        fresh_token = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD).json()["data"]["token"]
        assert admin_api.logout(fresh_token).json()["errno"] == 0
        assert admin_api.info(fresh_token).json()["errno"] == 501

    def test_logout_twice(self, admin_api):
        """重复退出：第二次返回 501 请登录"""
        fresh_token = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD).json()["data"]["token"]
        assert admin_api.logout(fresh_token).json()["errno"] == 0
        assert admin_api.logout(fresh_token).json()["errno"] == 501
