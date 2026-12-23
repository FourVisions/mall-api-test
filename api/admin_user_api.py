"""后台管理端用户管理接口封装（需要后台 token）。

对应源码：AdminUserController.java
"""
from api.base_api import BaseApi


class AdminUserApi(BaseApi):
    PREFIX = "/admin/user"

    def list_users(self, token, **params):
        """GET /admin/user/list  用户列表，支持 username/mobile/page/limit/sort/order"""
        return self.request("GET", f"{self.PREFIX}/list", token=token, params=params)

    def detail(self, token, user_id):
        """GET /admin/user/detail?id=  用户详情"""
        return self.request("GET", f"{self.PREFIX}/detail", token=token,
                            params={"id": user_id})
