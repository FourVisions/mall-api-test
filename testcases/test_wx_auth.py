"""小程序端（wx）认证接口用例。

被测接口（源码 WxAuthController.java）：
  POST /wx/auth/login    账号密码登录（返回 JWT token）
  GET  /wx/auth/info     当前用户信息（请求头 X-Litemall-Token）
  POST /wx/auth/logout   退出登录
  POST /wx/auth/profile  修改个人资料

业务码：errno=700 账号/密码错误；401 参数不对；501 请登录；502 系统内部错误
"""
import pytest

from api.wx_auth_api import WxAuthApi
from config.config import Config

BASE = "/wx/auth"


def _login_raw(wx_api, payload):
    return wx_api.request("POST", f"{BASE}/login", json=payload)


class TestWxLoginNormal:
    """正常场景"""

    def test_login_success(self, wx_api):
        """正确账号密码登录成功：errno=0，返回 userInfo 和 token"""
        resp = wx_api.login(Config.WX_USERNAME, Config.WX_PASSWORD)
        body = resp.json()
        assert resp.status_code == 200
        assert body["errno"] == 0
        assert body["errmsg"] == "成功"
        assert body["data"]["userInfo"]["nickName"] == Config.WX_USERNAME
        assert body["data"]["token"]

    def test_login_token_is_jwt(self, wx_api):
        """小程序端 token 是 JWT：三段式 header.payload.signature，header 为 eyJ 开头"""
        token = wx_api.login(Config.WX_USERNAME, Config.WX_PASSWORD).json()["data"]["token"]
        parts = token.split(".")
        assert len(parts) == 3
        assert parts[0].startswith("eyJ")

    def test_info_with_valid_token(self, wx_api, wx_token):
        """带有效 token 查用户信息：返回 nickName/avatar/gender/mobile"""
        body = wx_api.info(wx_token).json()
        assert body["errno"] == 0
        data = body["data"]
        assert data["nickName"] == Config.WX_USERNAME
        for key in ("nickName", "avatar", "gender", "mobile"):
            assert key in data

    def test_profile_same_nickname(self, wx_api, wx_token):
        """修改资料：传与当前相同的昵称，成功且不产生脏数据"""
        body = wx_api.profile(wx_token, nickname=Config.WX_USERNAME).json()
        assert body["errno"] == 0
        assert body["errmsg"] == "成功"

    def test_logout_with_token(self, wx_api, wx_token):
        """带 token 退出登录：errno=0"""
        body = wx_api.logout(wx_token).json()
        assert body["errno"] == 0


class TestWxLoginAbnormal:
    """异常 / 边界场景"""

    def test_login_wrong_password(self, wx_api):
        """密码错误：errno=700，提示“账号密码不对”"""
        body = wx_api.login(Config.WX_USERNAME, "wrong-password").json()
        assert body["errno"] == 700
        assert body["errmsg"] == "账号密码不对"

    def test_login_username_not_exist(self, wx_api):
        """账号不存在：errno=700，提示“账号不存在”（与后台端提示语不同）"""
        body = wx_api.login("no_such_user_autotest", "123456").json()
        assert body["errno"] == 700
        assert body["errmsg"] == "账号不存在"

    def test_login_password_case_sensitive(self, wx_api):
        """密码大小写敏感"""
        body = wx_api.login(Config.WX_USERNAME, Config.WX_PASSWORD.upper()).json()
        assert body["errno"] == 700
        assert body["errmsg"] == "账号密码不对"

    def test_login_username_with_spaces(self, wx_api):
        """用户名前后带空格：不做 trim，账号不存在"""
        body = wx_api.login(f" {Config.WX_USERNAME} ", Config.WX_PASSWORD).json()
        assert body["errno"] == 700

    def test_login_sql_injection_username(self, wx_api):
        """SQL 注入字符串：不能绕过，返回 700 账号不存在"""
        body = wx_api.login("user123' or '1'='1", "anything").json()
        assert body["errno"] == 700

    def test_login_long_username(self, wx_api):
        """超长用户名（1000 字符）：返回 700，不报 5xx"""
        body = wx_api.login("a" * 1000, "123456").json()
        assert body["errno"] == 700

    @pytest.mark.parametrize("payload", [
        {},
        {"username": Config.WX_USERNAME},
        {"password": Config.WX_PASSWORD},
    ], ids=["empty_json", "no_password", "no_username"])
    def test_login_missing_params(self, wx_api, payload):
        """缺字段：errno=401 参数不对"""
        body = _login_raw(wx_api, payload).json()
        assert body["errno"] == 401
        assert body["errmsg"] == "参数不对"

    def test_login_blank_strings(self, wx_api):
        """边界：用户名密码为空字符串时，实际返回 700 账号不存在（与后台端返回 401 不一致）"""
        body = _login_raw(wx_api, {"username": "", "password": ""}).json()
        assert body["errno"] == 700
        assert body["errmsg"] == "账号不存在"

    def test_login_null_credentials(self, wx_api):
        """边界：JSON null 被当成字符串 "null" 查询，返回 700 账号不存在"""
        body = _login_raw(wx_api, {"username": None, "password": None}).json()
        assert body["errno"] == 700

    def test_login_malformed_json(self, wx_api):
        """请求体不是合法 JSON：errno=401 参数不对"""
        resp = wx_api.request("POST", f"{BASE}/login", data='{"username":',
                              headers={"Content-Type": "application/json"})
        assert resp.json()["errno"] == 401

    def test_login_with_get_method(self, wx_api):
        """GET 访问登录接口：实际返回 200 + errno=502 系统内部错误（同后台端问题）"""
        resp = wx_api.request("GET", f"{BASE}/login")
        assert resp.status_code == 200
        assert resp.json()["errno"] == 502


class TestWxAuthSession:
    """登录态相关：info / profile / logout 未登录与伪造 token"""

    def test_info_without_token(self, wx_api):
        """不带 token：直接返回 501 请登录（小程序端不重定向，这点和后台端不同）"""
        resp = wx_api.info(None)
        assert resp.status_code == 200
        assert resp.url.endswith("/wx/auth/info")
        assert len(resp.history) == 0
        assert resp.json()["errno"] == 501
        assert resp.json()["errmsg"] == "请登录"

    def test_info_with_invalid_token(self, wx_api):
        """伪造 JWT：返回 501 请登录"""
        assert wx_api.info("bad.token.here").json()["errno"] == 501

    def test_info_with_uuid_token_rejected(self, wx_api):
        """拿后台端形态（UUID）的 token 冒充小程序 token：应返回 501"""
        assert wx_api.info("1b4e28ba-2fa1-11d2-883f-0016d3cca427").json()["errno"] == 501

    def test_profile_without_token(self, wx_api):
        """未登录修改资料：返回 501"""
        assert wx_api.profile(None, nickname="x").json()["errno"] == 501

    def test_logout_without_token(self, wx_api):
        """未登录调用退出：返回 501"""
        assert wx_api.logout(None).json()["errno"] == 501

    def test_logout_does_not_invalidate_jwt(self, wx_api):
        """探索性发现：小程序端 logout 后，同一个 JWT 仍然能访问 info（无状态 JWT 未做失效）

        源码 WxAuthController.logout 仅校验 userId 后直接返回 ok，没有黑名单/失效逻辑。
        """
        token = wx_api.login(Config.WX_USERNAME, Config.WX_PASSWORD).json()["data"]["token"]
        assert wx_api.logout(token).json()["errno"] == 0
        body = wx_api.info(token).json()
        assert body["errno"] == 0
        assert body["data"]["nickName"] == Config.WX_USERNAME
