"""小程序端商品接口用例（公开接口，只读）。

用例中依赖的种子数据（来自 litemall_data.sql，重新导入库后保持一致）：
  商品 1006002「轻奢纯棉刺绣水洗四件套」在售且有货品
  分类 1008002「布艺软装」有 39 个在售商品；它的父分类是 1005000「居家」
  品牌 1001000 下有 19 个商品
"""
import math

import pytest

GOODS_ID = 1006002
CAT_L1 = 1005000
CAT_L2 = 1008002
BRAND_ID = 1001000


class TestWxGoodsList:
    """商品总数 / 列表 / 搜索 / 筛选 / 分页"""

    def test_goods_count(self, wx_goods_api):
        """在售商品总数：errno=0，返回正整数"""
        body = wx_goods_api.count().json()
        assert body["errno"] == 0
        assert isinstance(body["data"], int)
        assert body["data"] > 0

    def test_list_default(self, wx_goods_api):
        """默认列表：每页 10 条，第 1 页，pages=ceil(total/limit)"""
        data = wx_goods_api.list_goods().json()["data"]
        assert data["page"] == 1
        assert data["limit"] == 10
        assert len(data["list"]) == 10
        assert data["pages"] == math.ceil(data["total"] / data["limit"])
        assert isinstance(data["filterCategoryList"], list)

    def test_list_item_fields(self, wx_goods_api):
        """列表项包含 id/name/brief/picUrl/isNew/isHot/counterPrice/retailPrice"""
        item = wx_goods_api.list_goods(limit=1).json()["data"]["list"][0]
        for key in ("id", "name", "brief", "picUrl", "isNew", "isHot",
                    "counterPrice", "retailPrice"):
            assert key in item

    def test_list_pagination(self, wx_goods_api):
        """分页：page=2&limit=5 返回第 2 页 5 条，且与第 1 页不重复"""
        p1 = wx_goods_api.list_goods(page=1, limit=5).json()["data"]
        p2 = wx_goods_api.list_goods(page=2, limit=5).json()["data"]
        assert p2["page"] == 2
        assert len(p2["list"]) == 5
        ids1 = {g["id"] for g in p1["list"]}
        ids2 = {g["id"] for g in p2["list"]}
        assert ids1.isdisjoint(ids2)

    def test_list_page_beyond_last_is_clamped(self, wx_goods_api):
        """边界：页码超出总页数时，PageHelper(reasonable=true) 自动回到最后一页

        page=999 实际返回 page=pages（最后一页）且有数据，而不是空列表。
        """
        data = wx_goods_api.list_goods(page=999, limit=10).json()["data"]
        assert data["pages"] == math.ceil(data["total"] / 10)
        assert data["page"] == data["pages"]
        assert len(data["list"]) > 0

    def test_list_search_hit(self, wx_goods_api):
        """关键字搜索命中：keyword=棉 有结果"""
        data = wx_goods_api.list_goods(keyword="棉", limit=3).json()["data"]
        assert data["total"] > 0
        assert 1 <= len(data["list"]) <= 3

    def test_list_search_no_match(self, wx_goods_api):
        """关键字搜索无结果：total=0，list 为空"""
        data = wx_goods_api.list_goods(keyword="autotest不存在的商品xyz").json()["data"]
        assert data["total"] == 0
        assert data["list"] == []

    def test_list_is_new(self, wx_goods_api):
        """新品筛选 isNew=1：返回的商品 isNew 均为 True"""
        data = wx_goods_api.list_goods(isNew=1, limit=3).json()["data"]
        assert data["total"] > 0
        assert all(g["isNew"] is True for g in data["list"])

    def test_list_is_hot(self, wx_goods_api):
        """热卖筛选 isHot=1：返回的商品 isHot 均为 True"""
        data = wx_goods_api.list_goods(isHot=1, limit=3).json()["data"]
        assert data["total"] > 0
        assert all(g["isHot"] is True for g in data["list"])

    def test_list_filter_by_category(self, wx_goods_api):
        """按二级分类筛选：categoryId=1008002 有商品"""
        data = wx_goods_api.list_goods(categoryId=CAT_L2, limit=3).json()["data"]
        assert data["total"] > 0
        assert len(data["list"]) == 3

    def test_list_filter_by_nonexistent_category(self, wx_goods_api):
        """不存在的分类 id：正常返回空列表，不报错"""
        data = wx_goods_api.list_goods(categoryId=99999999).json()["data"]
        assert data["total"] == 0
        assert data["list"] == []

    def test_list_filter_by_brand(self, wx_goods_api):
        """按品牌筛选：brandId=1001000 有商品"""
        data = wx_goods_api.list_goods(brandId=BRAND_ID, limit=3).json()["data"]
        assert data["total"] > 0
        assert len(data["list"]) == 3

    def test_list_invalid_sort(self, wx_goods_api):
        """非法排序字段 sort=hack：errno=402，提示排序字段不支持"""
        body = wx_goods_api.list_goods(sort="hack").json()
        assert body["errno"] == 402
        assert "排序字段不支持" in body["errmsg"]

    def test_list_invalid_order(self, wx_goods_api):
        """非法排序方式 order=evil：errno=402，提示排序类型不支持"""
        body = wx_goods_api.list_goods(sort="add_time", order="evil").json()
        assert body["errno"] == 402
        assert "排序类型不支持" in body["errmsg"]

    def test_list_negative_limit(self, wx_goods_api):
        """边界：limit=-1 时返回空列表、page=0（实际行为，未做参数校验拒绝）"""
        data = wx_goods_api.list_goods(limit=-1).json()["data"]
        assert data["list"] == []
        assert data["page"] == 0

    def test_list_large_limit_returns_all(self, wx_goods_api):
        """边界：limit=1000 一次返回全部在售商品（未做上限截断）"""
        data = wx_goods_api.list_goods(limit=1000).json()["data"]
        assert len(data["list"]) == data["total"]


class TestWxGoodsDetail:
    """商品详情 / 同类推荐 / 商品分类"""

    def test_detail_success(self, wx_goods_api):
        """商品详情：返回商品信息、货品、规格、属性、常见问题、评论"""
        body = wx_goods_api.detail(GOODS_ID).json()
        assert body["errno"] == 0
        data = body["data"]
        assert data["info"]["id"] == GOODS_ID
        assert data["info"]["name"]
        assert len(data["productList"]) > 0
        for key in ("specificationList", "attribute", "issue", "comment", "brand"):
            assert key in data

    def test_detail_with_token_has_collect_flag(self, wx_goods_api, wx_token):
        """带用户 token 查详情：返回 userHasCollect 字段且为 0/1"""
        data = wx_goods_api.detail(GOODS_ID, token=wx_token).json()["data"]
        assert data["userHasCollect"] in (0, 1)

    def test_detail_not_exist(self, wx_goods_api):
        """商品不存在（id=999999）：实际返回 502 系统内部错误（探索性发现，应为业务错误码）"""
        body = wx_goods_api.detail(999999).json()
        assert body["errno"] == 502
        assert body["errmsg"] == "系统内部错误"

    def test_detail_non_numeric_id(self, wx_goods_api):
        """id 非数字（abc）：errno=402 参数值不对"""
        body = wx_goods_api.detail("abc").json()
        assert body["errno"] == 402
        assert body["errmsg"] == "参数值不对"

    def test_detail_missing_id(self, wx_goods_api):
        """不传 id：errno=402，提示参数不能为 null"""
        body = wx_goods_api.request("GET", "/wx/goods/detail").json()
        assert body["errno"] == 402
        assert "null" in body["errmsg"].lower()  # 文案随 JVM 语言变化，只断言关键词

    def test_related_success(self, wx_goods_api):
        """同类推荐：返回总数 > 0，默认每页 6 条"""
        body = wx_goods_api.related(GOODS_ID).json()
        assert body["errno"] == 0
        assert body["data"]["total"] > 0
        assert len(body["data"]["list"]) <= 6

    def test_related_not_exist(self, wx_goods_api):
        """不存在的商品查同类推荐：errno=402 参数值不对"""
        body = wx_goods_api.related(999999).json()
        assert body["errno"] == 402
        assert body["errmsg"] == "参数值不对"

    def test_related_missing_id(self, wx_goods_api):
        """不传 id 查同类推荐：errno=402"""
        body = wx_goods_api.request("GET", "/wx/goods/related").json()
        assert body["errno"] == 402

    def test_category_l2(self, wx_goods_api):
        """二级分类 1008002：返回当前分类、父分类和同级分类"""
        data = wx_goods_api.category(CAT_L2).json()["data"]
        assert data["currentCategory"]["id"] == CAT_L2
        assert data["parentCategory"]["id"] == CAT_L1
        assert len(data["brotherCategory"]) > 1

    def test_category_l1_returns_parent(self, wx_goods_api):
        """一级分类 1005000：currentCategory 是它的子分类，parentCategory 是自身（实际行为）"""
        data = wx_goods_api.category(CAT_L1).json()["data"]
        assert data["parentCategory"]["id"] == CAT_L1
        assert data["currentCategory"]["pid"] == CAT_L1
        assert len(data["brotherCategory"]) > 0

    def test_category_not_exist(self, wx_goods_api):
        """不存在的分类 id=999999：实际返回 502 系统内部错误（探索性发现）"""
        body = wx_goods_api.category(999999).json()
        assert body["errno"] == 502

    def test_category_missing_id(self, wx_goods_api):
        """不传 id 查分类：errno=402"""
        body = wx_goods_api.request("GET", "/wx/goods/category").json()
        assert body["errno"] == 402
