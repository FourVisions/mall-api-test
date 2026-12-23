"""后台管理端（admin）认证接口封装。

对应源码：litemall-admin-api/.../admin/web/AdminAuthController.java
"""
from api.base_api import ADMIN_TOKEN_HEADER, BaseApi


class AdminAuthApi(BaseApi):
    PREFIX = "/admin/auth"

    def login(self, username, password):
        """POST /admin/auth/login  JSON: {username, password}"""
        return self.request("POST", f"{self.PREFIX}/login",
                            json={"username": username, "password": password})

    def info(self, token):
        """GET /admin/auth/info  需要 token，返回管理员信息/角色/权限"""
        return self.request("GET", f"{self.PREFIX}/info", token=token)

    def logout(self, token):
        """POST /admin/auth/logout  需要 token"""
        return self.request("POST", f"{self.PREFIX}/logout", token=token)

    def kaptcha(self):
        """GET /admin/auth/kaptcha  获取验证码（Base64 图片）"""
        return self.request("GET", f"{self.PREFIX}/kaptcha")
