"""后台管理端商品 / 分类 / 优惠券 / 用户接口用例（需要后台 token，只读）。

种子数据：后台商品 239 条（含下架），商品 1006002 存在且已上架；
后台分类 9 条；优惠券 4 张；用户 user123（id=1）。
"""
import pytest

GOODS_ID = 1006002


class TestAdminGoods:
    """后台商品列表与详情"""

    def test_list_default(self, admin_goods_api, admin_token):
        """后台商品列表：默认每页 10 条、第 1 页"""
        body = admin_goods_api.list_goods(admin_token).json()
        assert body["errno"] == 0
        data = body["data"]
        assert data["page"] == 1
        assert data["limit"] == 10
        assert len(data["list"]) == 10
        assert data["total"] > 0

    def test_list_pagination(self, admin_goods_api, admin_token):
        """分页：page=2&limit=5 返回第 2 页 5 条"""
        data = admin_goods_api.list_goods(admin_token, page=2, limit=5).json()["data"]
        assert data["page"] == 2
        assert data["limit"] == 5
        assert len(data["list"]) == 5

    def test_list_filter_by_goods_sn(self, admin_goods_api, admin_token):
        """按商品编号 goodsSn=1006002 精确筛选：返回 1 条"""
        data = admin_goods_api.list_goods(admin_token, goodsSn=str(GOODS_ID)).json()["data"]
        assert data["total"] == 1
        assert data["list"][0]["id"] == GOODS_ID

    def test_list_filter_by_name_no_match(self, admin_goods_api, admin_token):
        """按名称筛选不存在的关键字：返回空列表"""
        data = admin_goods_api.list_goods(admin_token, name="autotest不存在商品xyz").json()["data"]
        assert data["total"] == 0
        assert data["list"] == []

    def test_list_without_token(self, admin_goods_api):
        """不带 token 访问后台商品列表：返回 501 请登录"""
        body = admin_goods_api.list_goods(None).json()
        assert body["errno"] == 501
        assert body["errmsg"] == "请登录"

    def test_list_with_wx_token_rejected(self, admin_goods_api, wx_token):
        """拿小程序端 token 访问后台商品列表：返回 501"""
        body = admin_goods_api.list_goods(wx_token).json()
        assert body["errno"] == 501

    def test_detail_success(self, admin_goods_api, admin_token):
        """后台商品详情：返回 goods/categoryIds/attributes/specifications/products"""
        body = admin_goods_api.detail(admin_token, GOODS_ID).json()
        assert body["errno"] == 0
        data = body["data"]
        assert data["goods"]["id"] == GOODS_ID
        assert len(data["categoryIds"]) >= 1
        assert len(data["products"]) > 0
        assert isinstance(data["attributes"], list)
        assert isinstance(data["specifications"], list)

    def test_detail_not_exist(self, admin_goods_api, admin_token):
        """不存在的商品 id=999999：实际返回 502 系统内部错误（探索性发现）"""
        body = admin_goods_api.detail(admin_token, 999999).json()
        assert body["errno"] == 502

    def test_detail_non_numeric_id(self, admin_goods_api, admin_token):
        """id=abc：errno=402 参数值不对"""
        body = admin_goods_api.detail(admin_token, "abc").json()
        assert body["errno"] == 402
        assert body["errmsg"] == "参数值不对"

    def test_detail_missing_id(self, admin_goods_api, admin_token):
        """不传 id：errno=402，提示参数不能为 null"""
        body = admin_goods_api.request("GET", "/admin/goods/detail", token=admin_token).json()
        assert body["errno"] == 402
        assert "null" in body["errmsg"].lower()  # 文案随 JVM 语言变化：中文“不能为null”/英文“must not be null”

    def test_cat_and_brand(self, admin_goods_api, admin_token):
        """分类和品牌下拉数据：返回非空的 categoryList 和 brandList"""
        body = admin_goods_api.cat_and_brand(admin_token).json()
        assert body["errno"] == 0
        assert len(body["data"]["categoryList"]) > 0
        assert len(body["data"]["brandList"]) > 0

    def test_cat_and_brand_without_token(self, admin_goods_api):
        """不带 token 获取分类品牌下拉：返回 501"""
        assert admin_goods_api.cat_and_brand(None).json()["errno"] == 501


class TestAdminCategoryAndCoupon:
    """后台分类 / 优惠券 / 用户列表"""

    def test_category_list(self, admin_category_api, admin_token):
        """后台分类列表：返回 9 条一级分类"""
        body = admin_category_api.list_categories(admin_token).json()
        assert body["errno"] == 0
        assert body["data"]["total"] == 9
        assert len(body["data"]["list"]) == 9

    def test_category_list_without_token(self, admin_category_api):
        """不带 token 查分类列表：返回 501"""
        assert admin_category_api.list_categories(None).json()["errno"] == 501

    def test_coupon_list(self, admin_coupon_api, admin_token):
        """优惠券列表：返回 4 张种子优惠券，包含满减券和新用户券"""
        body = admin_coupon_api.list_coupons(admin_token).json()
        assert body["errno"] == 0
        data = body["data"]
        assert data["total"] == 4
        types = {c["type"] for c in data["list"]}
        assert 0 in types  # 满减券
        assert 1 in types  # 新用户券

    def test_coupon_list_filter_by_type(self, admin_coupon_api, admin_token):
        """按类型筛选优惠券：type=1 只返回新用户券"""
        data = admin_coupon_api.list_coupons(admin_token, type=1).json()["data"]
        assert data["total"] >= 1
        assert all(c["type"] == 1 for c in data["list"])

    def test_coupon_list_without_token(self, admin_coupon_api):
        """不带 token 查优惠券：返回 501"""
        assert admin_coupon_api.list_coupons(None).json()["errno"] == 501


class TestAdminUser:
    """后台用户管理"""

    def test_user_list(self, admin_user_api, admin_token):
        """用户列表：包含种子用户 user123"""
        body = admin_user_api.list_users(admin_token, username="user123").json()
        assert body["errno"] == 0
        assert body["data"]["total"] >= 1
        assert body["data"]["list"][0]["username"] == "user123"

    def test_user_list_without_token(self, admin_user_api):
        """不带 token 查用户列表：返回 501"""
        assert admin_user_api.list_users(None).json()["errno"] == 501

    def test_user_detail(self, admin_user_api, admin_token):
        """用户详情：返回 id=1 的 user123 基本信息"""
        body = admin_user_api.detail(admin_token, 1).json()
        assert body["errno"] == 0
        assert body["data"]["username"] == "user123"

    def test_user_detail_exposes_password_hash(self, admin_user_api, admin_token):
        """探索性发现：用户详情接口的返回数据里包含 bcrypt 密码哈希（password 字段）

        记录在缺陷记录中：后台接口把密码哈希返回给前端，存在泄露风险。
        """
        data = admin_user_api.detail(admin_token, 1).json()["data"]
        assert "password" in data
        assert data["password"].startswith("$2a$")
