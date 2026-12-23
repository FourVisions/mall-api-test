"""小程序端（wx）商品接口封装（公开接口，无需 token）。

对应源码：WxGoodsController.java
"""
from api.base_api import WX_TOKEN_HEADER, BaseApi


class WxGoodsApi(BaseApi):
    PREFIX = "/wx/goods"

    def count(self):
        """GET /wx/goods/count  在售商品总数"""
        return self.request("GET", f"{self.PREFIX}/count", token_header=WX_TOKEN_HEADER)

    def list_goods(self, **params):
        """GET /wx/goods/list  商品列表/搜索，支持的查询参数：
        categoryId, brandId, keyword, isNew, isHot, page, limit, sort, order
        """
        return self.request("GET", f"{self.PREFIX}/list", params=params,
                            token_header=WX_TOKEN_HEADER)

    def detail(self, goods_id, token=None):
        """GET /wx/goods/detail?id=  商品详情（带 token 时会返回 userHasCollect）"""
        return self.request("GET", f"{self.PREFIX}/detail", params={"id": goods_id},
                            token=token, token_header=WX_TOKEN_HEADER)

    def related(self, goods_id):
        """GET /wx/goods/related?id=  同类推荐商品"""
        return self.request("GET", f"{self.PREFIX}/related", params={"id": goods_id},
                            token_header=WX_TOKEN_HEADER)

    def category(self, category_id):
        """GET /wx/goods/category?id=  分类及其子分类、同级分类"""
        return self.request("GET", f"{self.PREFIX}/category", params={"id": category_id},
                            token_header=WX_TOKEN_HEADER)
