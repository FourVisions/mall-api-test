"""后台管理端商品 / 分类接口封装（需要后台 token）。

对应源码：AdminGoodsController.java、AdminCategoryController.java
"""
from api.base_api import BaseApi


class AdminGoodsApi(BaseApi):
    PREFIX = "/admin/goods"

    def list_goods(self, token, **params):
        """GET /admin/goods/list  后台商品列表，支持 goodsId/goodsSn/name/page/limit/sort/order"""
        return self.request("GET", f"{self.PREFIX}/list", token=token, params=params)

    def detail(self, token, goods_id):
        """GET /admin/goods/detail?id=  商品详情（含属性、规格、货品）"""
        return self.request("GET", f"{self.PREFIX}/detail", token=token,
                            params={"id": goods_id})

    def cat_and_brand(self, token):
        """GET /admin/goods/catAndBrand  商品分类和品牌下拉数据"""
        return self.request("GET", f"{self.PREFIX}/catAndBrand", token=token)


class AdminCategoryApi(BaseApi):
    PREFIX = "/admin/category"

    def list_categories(self, token, **params):
        """GET /admin/category/list  后台分类列表"""
        return self.request("GET", f"{self.PREFIX}/list", token=token, params=params)
