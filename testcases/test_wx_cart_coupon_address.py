"""小程序端收货地址 / 优惠券 / 购物车接口用例（带数据库断言与数据清理）。

每个用例执行前后都会自动清理 user123 的地址/优惠券/购物车/订单数据，
保证用例可重复运行、不污染测试库。
"""
import pytest

from api.base_api import WX_TOKEN_HEADER
from utils.cleanup import TEST_USER_ID, cleanup_test_user_data

GOODS_ID = 1006002        # 在售商品：轻奢纯棉刺绣水洗四件套，价格 899
PRODUCT_ID = 7            # 该商品的货品（库存 100）
OFFSALE_GOODS_ID = 1006010  # 已下架商品


@pytest.fixture(autouse=True)
def _clean_user_data(db, wx_order_api, wx_token):
    """每条用例前后清理 user123 的测试数据。"""
    cleanup_test_user_data(db, wx_order_api, wx_token)
    yield
    cleanup_test_user_data(db, wx_order_api, wx_token)


def _save_address(wx_address_api, wx_token, name="autotest收货人", tel="13800138000"):
    body = wx_address_api.save(wx_token, name, tel, "北京市", "北京市", "东城区",
                               "autotest测试地址", True).json()
    assert body["errno"] == 0, f"创建测试地址失败: {body}"
    return body["data"]


class TestWxAddress:
    """收货地址：增删改查 + 参数校验"""

    def test_save_success_and_db(self, wx_address_api, wx_token, db):
        """新增地址成功：接口返回地址 id，数据库 litemall_address 新增对应记录"""
        address_id = _save_address(wx_address_api, wx_token)
        row = db.query_one(
            "select user_id, name, tel, province, city, county, address_detail, "
            "area_code, is_default, deleted from litemall_address where id=%s", (address_id,))
        assert row is not None
        assert row["user_id"] == TEST_USER_ID
        assert row["name"] == "autotest收货人"
        assert row["tel"] == "13800138000"
        assert row["address_detail"] == "autotest测试地址"
        assert row["area_code"] == "110101"
        assert row["is_default"] == 1
        assert row["deleted"] == 0

    def test_list(self, wx_address_api, wx_token):
        """地址列表包含新建的地址"""
        address_id = _save_address(wx_address_api, wx_token)
        body = wx_address_api.list(wx_token).json()
        assert body["errno"] == 0
        assert body["data"]["total"] == 1
        assert body["data"]["list"][0]["id"] == address_id

    def test_detail(self, wx_address_api, wx_token):
        """地址详情返回正确内容"""
        address_id = _save_address(wx_address_api, wx_token)
        body = wx_address_api.detail(wx_token, address_id).json()
        assert body["errno"] == 0
        assert body["data"]["name"] == "autotest收货人"

    def test_update_and_db(self, wx_address_api, wx_token, db):
        """更新地址：传入已有 id，数据库对应记录被修改"""
        address_id = _save_address(wx_address_api, wx_token)
        body = wx_address_api.save(wx_token, "autotest收货人2", "13900139000",
                                   "北京市", "北京市", "东城区", "autotest测试地址2",
                                   True, address_id=address_id).json()
        assert body["errno"] == 0
        row = db.query_one("select name, tel, address_detail from litemall_address where id=%s",
                           (address_id,))
        assert row["name"] == "autotest收货人2"
        assert row["tel"] == "13900139000"
        assert row["address_detail"] == "autotest测试地址2"

    def test_update_not_exist(self, wx_address_api, wx_token):
        """更新不存在的地址 id：errno=402 参数值不对"""
        body = wx_address_api.save(wx_token, "x", "13800138000", "北京市", "北京市",
                                   "东城区", "x", True, address_id=999999).json()
        assert body["errno"] == 402

    def test_delete_soft_delete_in_db(self, wx_address_api, wx_token, db):
        """删除地址：数据库里是软删除（deleted=1），列表不再返回"""
        address_id = _save_address(wx_address_api, wx_token)
        body = wx_address_api.delete(wx_token, address_id).json()
        assert body["errno"] == 0
        row = db.query_one("select deleted from litemall_address where id=%s", (address_id,))
        assert row["deleted"] == 1
        assert wx_address_api.list(wx_token).json()["data"]["total"] == 0

    def test_save_invalid_tel(self, wx_address_api, wx_token, db):
        """手机号格式不合法（123）：errno=401 参数不对，数据库不新增"""
        body = wx_address_api.save(wx_token, "x", "123", "北京市", "北京市", "东城区",
                                   "x", True).json()
        assert body["errno"] == 401
        assert body["errmsg"] == "参数不对"
        assert db.query_one("select count(*) c from litemall_address where user_id=%s",
                            (TEST_USER_ID,))["c"] == 0

    def test_save_missing_fields(self, wx_address_api, wx_token):
        """缺少必填字段：errno=401 参数不对"""
        body = wx_address_api.request("POST", "/wx/address/save", token=wx_token,
                                      token_header=WX_TOKEN_HEADER,
                                      json={"name": "x"}).json()
        assert body["errno"] == 401

    def test_detail_not_exist(self, wx_address_api, wx_token):
        """查询不存在的地址：errno=402 参数值不对"""
        assert wx_address_api.detail(wx_token, 999999).json()["errno"] == 402

    def test_list_without_token(self, wx_address_api):
        """不带 token 查地址列表：errno=501 请登录"""
        assert wx_address_api.list(None).json()["errno"] == 501


class TestWxCoupon:
    """优惠券：可领列表、领取、数据库落库"""

    def test_coupon_list(self, wx_coupon_api):
        """可领取优惠券列表：不登录也能查看，包含满减券"""
        body = wx_coupon_api.list_coupons().json()
        assert body["errno"] == 0
        coupons = body["data"]["list"]
        assert len(coupons) >= 2
        assert all({"id", "name", "discount", "min"} <= set(c) for c in coupons)

    def test_mylist_empty_initially(self, wx_coupon_api, wx_token):
        """初始状态下我的优惠券为空"""
        body = wx_coupon_api.mylist(wx_token).json()
        assert body["errno"] == 0
        assert body["data"]["total"] == 0

    def test_receive_success_and_db(self, wx_coupon_api, wx_token, db):
        """领取满 99 减 10 优惠券：接口成功，litemall_coupon_user 新增 status=0 的记录"""
        body = wx_coupon_api.receive(wx_token, 2).json()
        assert body["errno"] == 0
        rows = db.query_all("select id, user_id, coupon_id, status, used_time, order_id, "
                            "start_time, end_time from litemall_coupon_user where user_id=%s",
                            (TEST_USER_ID,))
        assert len(rows) == 1
        row = rows[0]
        assert row["coupon_id"] == 2
        assert row["status"] == 0          # 0=未使用
        assert row["used_time"] is None
        assert row["order_id"] is None
        # time_type=0（按天数）：有效期 = 领取时间 + 10 天
        assert (row["end_time"] - row["start_time"]).days == 10

    def test_receive_then_mylist(self, wx_coupon_api, wx_token, db):
        """领取后我的优惠券列表出现 1 张：id 是用户券 id，cid 是优惠券 id"""
        wx_coupon_api.receive(wx_token, 2)
        row = db.query_one("select id from litemall_coupon_user where user_id=%s", (TEST_USER_ID,))
        body = wx_coupon_api.mylist(wx_token).json()
        assert body["data"]["total"] == 1
        item = body["data"]["list"][0]
        assert item["id"] == row["id"]
        assert item["cid"] == 2
        assert item["discount"] == 10.0
        assert item["min"] == 99.0

    def test_receive_twice_rejected(self, wx_coupon_api, wx_token, db):
        """同一张券每人限领 1 张：第二次领取 errno=740 优惠券已经领取过，数据库仍只有 1 条"""
        assert wx_coupon_api.receive(wx_token, 2).json()["errno"] == 0
        body = wx_coupon_api.receive(wx_token, 2).json()
        assert body["errno"] == 740
        assert body["errmsg"] == "优惠券已经领取过"
        assert db.query_one("select count(*) c from litemall_coupon_user where user_id=%s",
                            (TEST_USER_ID,))["c"] == 1

    def test_receive_register_type_rejected(self, wx_coupon_api, wx_token, db):
        """新用户券（type=1）不能手动领取：errno=741 新用户优惠券自动发送"""
        body = wx_coupon_api.receive(wx_token, 3).json()
        assert body["errno"] == 741
        assert body["errmsg"] == "新用户优惠券自动发送"
        assert db.query_one("select count(*) c from litemall_coupon_user where user_id=%s",
                            (TEST_USER_ID,))["c"] == 0

    def test_receive_code_type_rejected(self, wx_coupon_api, wx_token):
        """可兑换券（type=2）不能直接领取：errno=741 优惠券只能兑换"""
        body = wx_coupon_api.receive(wx_token, 8).json()
        assert body["errno"] == 741
        assert body["errmsg"] == "优惠券只能兑换"

    def test_receive_not_exist(self, wx_coupon_api, wx_token):
        """不存在的优惠券 id：errno=402 参数值不对"""
        assert wx_coupon_api.receive(wx_token, 999).json()["errno"] == 402

    def test_receive_missing_coupon_id(self, wx_coupon_api, wx_token):
        """不传 couponId：errno=401 参数不对"""
        body = wx_coupon_api.request("POST", "/wx/coupon/receive", token=wx_token,
                                     token_header=WX_TOKEN_HEADER, json={}).json()
        assert body["errno"] == 401

    def test_receive_without_token(self, wx_coupon_api):
        """不带 token 领券：errno=501 请登录"""
        assert wx_coupon_api.receive(None, 2).json()["errno"] == 501


class TestWxCart:
    """购物车：加入、累加、修改、勾选、删除、库存边界"""

    def test_add_success_and_db(self, wx_cart_api, wx_token, db):
        """加入购物车成功：返回件数 1；数据库 litemall_cart 新增记录，价格取货品价格 899"""
        body = wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1).json()
        assert body["errno"] == 0
        assert body["data"] == 1  # 购物车商品总件数
        row = db.query_one("select user_id, goods_id, product_id, number, checked, price, deleted "
                           "from litemall_cart where user_id=%s", (TEST_USER_ID,))
        assert row["goods_id"] == GOODS_ID
        assert row["product_id"] == PRODUCT_ID
        assert row["number"] == 1
        assert row["checked"] == 1
        assert row["price"] == 899
        assert row["deleted"] == 0

    def test_add_same_product_accumulates(self, wx_cart_api, wx_token, db):
        """重复加入同一货品：数量累加（1+1=2），不会产生两条购物车记录"""
        wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1)
        body = wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1).json()
        assert body["errno"] == 0
        assert body["data"] == 2
        rows = db.query_all("select number from litemall_cart where user_id=%s and deleted=0",
                            (TEST_USER_ID,))
        assert len(rows) == 1
        assert rows[0]["number"] == 2

    def test_add_number_zero(self, wx_cart_api, wx_token):
        """数量为 0：errno=401 参数不对"""
        body = wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 0).json()
        assert body["errno"] == 401

    def test_add_negative_number(self, wx_cart_api, wx_token):
        """数量为负数：errno=401 参数不对"""
        body = wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, -1).json()
        assert body["errno"] == 401

    def test_add_missing_fields(self, wx_cart_api, wx_token):
        """探索性发现：完全不传字段时实际返回 502 系统内部错误（源码先调用 number.intValue() 空指针）"""
        body = wx_cart_api.request("POST", "/wx/cart/add", token=wx_token,
                                   token_header=WX_TOKEN_HEADER, json={}).json()
        assert body["errno"] == 502

    def test_add_missing_number(self, wx_cart_api, wx_token):
        """只传 goodsId/productId 不传 number：同样触发 502（参数校验顺序问题）"""
        body = wx_cart_api.request("POST", "/wx/cart/add", token=wx_token,
                                   token_header=WX_TOKEN_HEADER,
                                   json={"goodsId": GOODS_ID, "productId": PRODUCT_ID}).json()
        assert body["errno"] == 502

    def test_add_offsale_goods(self, wx_cart_api, wx_token):
        """加入已下架商品：errno=710 商品已下架"""
        body = wx_cart_api.add(wx_token, OFFSALE_GOODS_ID, PRODUCT_ID, 1).json()
        assert body["errno"] == 710
        assert body["errmsg"] == "商品已下架"

    def test_add_insufficient_stock(self, wx_cart_api, wx_token, db):
        """购买数量超过库存（101 > 100）：errno=711 库存不足，数据库不新增购物车"""
        body = wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 101).json()
        assert body["errno"] == 711
        assert body["errmsg"] == "库存不足"
        assert db.query_one("select count(*) c from litemall_cart where user_id=%s",
                            (TEST_USER_ID,))["c"] == 0

    def test_update_number_and_db(self, wx_cart_api, wx_token, db):
        """修改购物车数量为 3：数据库 number 更新为 3"""
        wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1)
        row = db.query_one("select id from litemall_cart where user_id=%s and deleted=0",
                           (TEST_USER_ID,))
        body = wx_cart_api.update(wx_token, row["id"], GOODS_ID, PRODUCT_ID, 3).json()
        assert body["errno"] == 0
        assert db.query_one("select number from litemall_cart where id=%s",
                            (row["id"],))["number"] == 3

    def test_checked_toggle_and_db(self, wx_cart_api, wx_token, db):
        """取消勾选：数据库 checked 变为 0；重新勾选变回 1"""
        wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 2)
        assert wx_cart_api.checked(wx_token, [PRODUCT_ID], 0).json()["errno"] == 0
        assert db.query_one("select checked from litemall_cart where user_id=%s",
                            (TEST_USER_ID,))["checked"] == 0
        assert wx_cart_api.checked(wx_token, [PRODUCT_ID], 1).json()["errno"] == 0
        assert db.query_one("select checked from litemall_cart where user_id=%s",
                            (TEST_USER_ID,))["checked"] == 1

    def test_delete_soft_delete_in_db(self, wx_cart_api, wx_token, db):
        """删除购物车商品：数据库软删除 deleted=1，购物车列表为空、件数为 0"""
        wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1)
        body = wx_cart_api.delete(wx_token, [PRODUCT_ID]).json()
        assert body["errno"] == 0
        assert db.query_one("select deleted from litemall_cart where user_id=%s",
                            (TEST_USER_ID,))["deleted"] == 1
        assert wx_cart_api.index(wx_token).json()["data"]["cartList"] == []
        assert wx_cart_api.goodscount(wx_token).json()["data"] == 0

    def test_index_and_goodscount(self, wx_cart_api, wx_token):
        """购物车列表与总件数：加入 2 件后 cartTotal.goodsCount=2"""
        wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 2)
        index = wx_cart_api.index(wx_token).json()["data"]
        assert index["cartTotal"]["goodsCount"] == 2
        assert index["cartTotal"]["checkedGoodsCount"] == 2
        assert index["cartTotal"]["goodsAmount"] == 1798.0
        assert wx_cart_api.goodscount(wx_token).json()["data"] == 2

    def test_no_token_behavior(self, wx_cart_api):
        """不带 token：index/add 返回 501；goodscount 特殊，按设计返回 errno=0、data=0"""
        assert wx_cart_api.index(None).json()["errno"] == 501
        assert wx_cart_api.add(None, GOODS_ID, PRODUCT_ID, 1).json()["errno"] == 501
        body = wx_cart_api.goodscount(None).json()
        assert body["errno"] == 0
        assert body["data"] == 0
