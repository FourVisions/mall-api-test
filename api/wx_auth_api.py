"""小程序端（wx）认证接口封装。

对应源码：litemall-wx-api/.../wx/web/WxAuthController.java
"""
from api.base_api import WX_TOKEN_HEADER, BaseApi


class WxAuthApi(BaseApi):
    PREFIX = "/wx/auth"

    def login(self, username, password):
        """POST /wx/auth/login  JSON: {username, password}，返回 JWT token"""
        return self.request("POST", f"{self.PREFIX}/login",
                            json={"username": username, "password": password},
                            token_header=WX_TOKEN_HEADER)

    def info(self, token):
        """GET /wx/auth/info  需要 token，返回当前登录用户信息"""
        return self.request("GET", f"{self.PREFIX}/info", token=token,
                            token_header=WX_TOKEN_HEADER)

    def logout(self, token):
        """POST /wx/auth/logout  需要 token"""
        return self.request("POST", f"{self.PREFIX}/logout", token=token,
                            token_header=WX_TOKEN_HEADER)

    def profile(self, token, nickname=None, gender=None, avatar=None):
        """POST /wx/auth/profile  修改个人资料（需要 token），只传要改的字段"""
        payload = {}
        if nickname is not None:
            payload["nickname"] = nickname
        if gender is not None:
            payload["gender"] = gender
        if avatar is not None:
            payload["avatar"] = avatar
        return self.request("POST", f"{self.PREFIX}/profile", token=token,
                            token_header=WX_TOKEN_HEADER, json=payload)
