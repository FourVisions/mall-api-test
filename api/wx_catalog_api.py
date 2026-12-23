"""小程序端（wx）首页目录接口封装（无需 token）。

对应源码：WxCatalogController.java
"""
from api.base_api import WX_TOKEN_HEADER, BaseApi


class WxCatalogApi(BaseApi):
    PREFIX = "/wx/catalog"

    def index(self, category_id=None):
        """GET /wx/catalog/index  首页目录（默认第一个一级分类）"""
        params = {"id": category_id} if category_id is not None else None
        return self.request("GET", f"{self.PREFIX}/index", params=params,
                            token_header=WX_TOKEN_HEADER)

    def current(self, category_id):
        """GET /wx/catalog/current?id=  当前分类及子分类"""
        return self.request("GET", f"{self.PREFIX}/current", params={"id": category_id},
                            token_header=WX_TOKEN_HEADER)

    def all_catalog(self):
        """GET /wx/catalog/all  所有分类"""
        return self.request("GET", f"{self.PREFIX}/all", token_header=WX_TOKEN_HEADER)

    def first_category(self):
        """GET /wx/catalog/getfirstcategory  一级分类列表"""
        return self.request("GET", f"{self.PREFIX}/getfirstcategory", token_header=WX_TOKEN_HEADER)

    def second_category(self, category_id):
        """GET /wx/catalog/getsecondcategory?id=  二级分类列表"""
        return self.request("GET", f"{self.PREFIX}/getsecondcategory", params={"id": category_id},
                            token_header=WX_TOKEN_HEADER)
