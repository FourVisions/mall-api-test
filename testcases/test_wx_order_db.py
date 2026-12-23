"""小程序端下单接口用例 —— 核心：数据库断言 + 测试数据清理。

场景：user123 在“有地址 + 已领满99减10优惠券 + 购物车有 1 件 899 元商品”的条件下提交订单。
断言链路（接口 → 数据库）：
  1. litemall_order 新增 1 条订单，状态 101（未付款），收货信息与地址一致；
  2. litemall_order_goods 新增 1 条订单商品，商品/货品/数量/单价正确；
  3. litemall_goods_product.number 库存 -1；
  4. litemall_coupon_user.status 0→1，used_time/order_id 被写入（优惠券核销）；
  5. 金额一致：goods_price(899) + freight_price(0) - coupon_price(10) == order_price == actual_price(889)；
  6. 购物车对应行被软删除（deleted=1）。

清理：模块内 autouse fixture 每条用例前后调用 cleanup_test_user_data()，
      未支付订单先调取消接口恢复库存和优惠券，再物理删除测试数据。
"""
from decimal import Decimal

import pytest

from api.base_api import WX_TOKEN_HEADER
from utils.cleanup import TEST_USER_ID, cleanup_test_user_data

GOODS_ID = 1006002        # 轻奢纯棉刺绣水洗四件套
PRODUCT_ID = 7            # 对应货品，库存 100，单价 899.00
GOODS_PRICE = Decimal("899.00")
COUPON_ID = 2             # 满 99 减 10 的满减券
COUPON_DISCOUNT = Decimal("10.00")
FREIGHT_LIMIT = Decimal("88.00")  # 满 88 免运费，否则运费 8 元
FREIGHT_FEE = Decimal("8.00")

CHEAP_GOODS_ID = 1055022  # 磨砂杆直杆中性笔，4.90 元
CHEAP_PRODUCT_ID = 69
CHEAP_PRICE = Decimal("4.90")

ADDRESS_ARGS = ("autotest收货人", "13800138000", "北京市", "北京市", "东城区", "autotest测试地址")


@pytest.fixture(autouse=True)
def _clean_user_data(db, wx_order_api, wx_token):
    """每条用例前后清理 user123 的订单/优惠券/购物车/地址数据。"""
    cleanup_test_user_data(db, wx_order_api, wx_token)
    yield
    cleanup_test_user_data(db, wx_order_api, wx_token)


@pytest.fixture
def prepared_order(db, wx_token, wx_address_api, wx_cart_api, wx_coupon_api):
    """下单前置条件：地址 + 满99减10券 + 购物车 1 件 899 元商品。

    返回上下文字典，包含地址 id、优惠券 id/用户券 id、下单前库存与订单数快照。
    """
    address_id = wx_address_api.save(wx_token, *ADDRESS_ARGS).json()["data"]
    assert wx_coupon_api.receive(wx_token, COUPON_ID).json()["errno"] == 0
    user_coupon = wx_coupon_api.mylist(wx_token).json()["data"]["list"][0]
    assert wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1).json()["errno"] == 0

    return {
        "address_id": address_id,
        "coupon_id": user_coupon["cid"],
        "user_coupon_id": user_coupon["id"],
        "stock_before": db.query_one(
            "select number from litemall_goods_product where id=%s", (PRODUCT_ID,))["number"],
        "order_count_before": db.query_one(
            "select count(*) c from litemall_order where user_id=%s", (TEST_USER_ID,))["c"],
    }


def _submit_with_coupon(ctx, wx_order_api, wx_token, message="autotest订单"):
    """按前置条件提交订单（结算全部已勾选购物车商品 + 使用优惠券），返回 orderId"""
    body = wx_order_api.submit(wx_token, cart_id=0, address_id=ctx["address_id"],
                               coupon_id=ctx["coupon_id"], message=message,
                               user_coupon_id=ctx["user_coupon_id"]).json()
    assert body["errno"] == 0, f"提交订单失败: {body}"
    return body["data"]["orderId"]


def _order_row(db, order_id):
    return db.query_one(
        "select id, user_id, order_sn, order_status, consignee, mobile, address, message, "
        "goods_price, freight_price, coupon_price, order_price, actual_price "
        "from litemall_order where id=%s", (order_id,))


class TestOrderSubmitWithCouponDB:
    """正常下单（使用优惠券）：每一步都同时断言接口返回和数据库"""

    def test_submit_creates_order_row(self, prepared_order, wx_order_api, wx_token, db):
        """下单成功：接口返回 orderId/payed=False；数据库新增 1 条订单，状态 101，收货信息正确"""
        resp = wx_order_api.submit(wx_token, cart_id=0, address_id=prepared_order["address_id"],
                                   coupon_id=prepared_order["coupon_id"], message="autotest订单",
                                   user_coupon_id=prepared_order["user_coupon_id"]).json()
        assert resp["errno"] == 0
        assert resp["data"]["payed"] is False
        order_id = resp["data"]["orderId"]

        row = _order_row(db, order_id)
        assert row is not None
        assert row["user_id"] == TEST_USER_ID
        assert row["order_status"] == 101          # 101=待付款/未付款
        assert row["consignee"] == "autotest收货人"
        assert row["mobile"] == "13800138000"
        assert "autotest测试地址" in row["address"]
        assert row["message"] == "autotest订单"
        assert row["order_sn"].isdigit() and len(row["order_sn"]) == 14

        count_after = db.query_one(
            "select count(*) c from litemall_order where user_id=%s", (TEST_USER_ID,))["c"]
        assert count_after == prepared_order["order_count_before"] + 1

    def test_submit_creates_order_goods_row(self, prepared_order, wx_order_api, wx_token, db):
        """数据库 litemall_order_goods 新增 1 条：商品、货品、数量、单价正确"""
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        rows = db.query_all(
            "select goods_id, goods_name, product_id, number, price "
            "from litemall_order_goods where order_id=%s", (order_id,))
        assert len(rows) == 1
        row = rows[0]
        assert row["goods_id"] == GOODS_ID
        assert row["product_id"] == PRODUCT_ID
        assert row["number"] == 1
        assert row["price"] == GOODS_PRICE
        goods = db.query_one("select name from litemall_goods where id=%s", (GOODS_ID,))
        assert row["goods_name"] == goods["name"]

    def test_submit_deducts_stock(self, prepared_order, wx_order_api, wx_token, db):
        """下单后货品库存 -1：litemall_goods_product.number 100→99"""
        _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        stock_after = db.query_one(
            "select number from litemall_goods_product where id=%s", (PRODUCT_ID,))["number"]
        assert stock_after == prepared_order["stock_before"] - 1

    def test_submit_uses_coupon(self, prepared_order, wx_order_api, wx_token, db):
        """优惠券核销：litemall_coupon_user.status 0→1，写入 used_time 和 order_id"""
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        cu = db.query_one(
            "select status, used_time, order_id from litemall_coupon_user where id=%s",
            (prepared_order["user_coupon_id"],))
        assert cu["status"] == 1          # 1=已使用
        assert cu["used_time"] is not None
        assert cu["order_id"] == order_id

    def test_submit_amounts_consistent(self, prepared_order, wx_order_api, wx_token, db):
        """金额一致：商品金额 + 运费 - 优惠 == 订单金额 == 实付金额；且与订单商品明细一致"""
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        row = _order_row(db, order_id)
        assert row["goods_price"] == GOODS_PRICE
        assert row["freight_price"] == Decimal("0.00")       # 899 >= 88 免运费
        assert row["coupon_price"] == COUPON_DISCOUNT        # 使用满 99 减 10
        assert row["order_price"] == Decimal("889.00")
        assert row["actual_price"] == Decimal("889.00")
        # 金额公式
        assert row["goods_price"] + row["freight_price"] - row["coupon_price"] == row["order_price"]
        assert row["order_price"] == row["actual_price"]
        # 明细汇总与订单商品金额一致
        detail_total = db.query_one(
            "select sum(price * number) total from litemall_order_goods where order_id=%s",
            (order_id,))["total"]
        assert detail_total == row["goods_price"]

    def test_submit_clears_cart(self, prepared_order, wx_order_api, wx_token, wx_cart_api, db):
        """下单后购物车被清空：对应行软删除 deleted=1，接口购物车列表为空"""
        _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        active = db.query_one(
            "select count(*) c from litemall_cart where user_id=%s and deleted=0", (TEST_USER_ID,))
        assert active["c"] == 0
        deleted = db.query_one(
            "select count(*) c from litemall_cart where user_id=%s and deleted=1", (TEST_USER_ID,))
        assert deleted["c"] >= 1
        assert wx_cart_api.index(wx_token).json()["data"]["cartList"] == []
        assert wx_cart_api.goodscount(wx_token).json()["data"] == 0

    def test_order_visible_in_list_and_detail(self, prepared_order, wx_order_api, wx_token):
        """下单后接口能查到：订单列表 total+1，详情返回 orderInfo 和 orderGoods，金额/状态正确"""
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)

        list_body = wx_order_api.list_orders(wx_token).json()
        assert list_body["errno"] == 0
        assert list_body["data"]["total"] == prepared_order["order_count_before"] + 1
        assert list_body["data"]["list"][0]["id"] == order_id

        detail = wx_order_api.detail(wx_token, order_id).json()
        assert detail["errno"] == 0
        info = detail["data"]["orderInfo"]
        assert info["id"] == order_id
        assert info["actualPrice"] == 889.0
        assert info["couponPrice"] == 10.0
        assert info["freightPrice"] == 0.0
        assert info["orderStatusText"] == "未付款"
        assert len(detail["data"]["orderGoods"]) == 1
        assert detail["data"]["orderGoods"][0]["goodsId"] == GOODS_ID


class TestOrderCancelDB:
    """取消订单：库存恢复、优惠券返还、状态变更"""

    def test_cancel_restores_stock_and_status(self, prepared_order, wx_order_api, wx_token, db):
        """取消未支付订单：订单状态 101→102，货品库存恢复到下单前"""
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        body = wx_order_api.cancel(wx_token, order_id).json()
        assert body["errno"] == 0
        assert _order_row(db, order_id)["order_status"] == 102     # 102=已取消
        stock_after = db.query_one(
            "select number from litemall_goods_product where id=%s", (PRODUCT_ID,))["number"]
        assert stock_after == prepared_order["stock_before"]

    def test_cancel_refunds_coupon(self, prepared_order, wx_order_api, wx_token, db):
        """取消订单后优惠券状态退回 0（未使用），可以再次使用"""
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        assert wx_order_api.cancel(wx_token, order_id).json()["errno"] == 0
        cu = db.query_one("select status from litemall_coupon_user where id=%s",
                          (prepared_order["user_coupon_id"],))
        assert cu["status"] == 0

    def test_cancel_leaves_stale_used_time_and_order_id(self, prepared_order, wx_order_api, wx_token, db):
        """探索性发现：取消订单后优惠券 status 退回 0，但 used_time 和 order_id 没有清空

        实际行为：used_time 仍保留原使用时间、order_id 仍指向已取消订单（记录在缺陷记录中）。
        """
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        wx_order_api.cancel(wx_token, order_id)
        cu = db.query_one("select status, used_time, order_id from litemall_coupon_user where id=%s",
                          (prepared_order["user_coupon_id"],))
        assert cu["status"] == 0
        assert cu["used_time"] is not None    # 未清空（实际行为）
        assert cu["order_id"] == order_id     # 仍指向已取消订单（实际行为）

    def test_cancel_twice_rejected(self, prepared_order, wx_order_api, wx_token):
        """重复取消：第二次返回 errno=725 订单不能取消"""
        order_id = _submit_with_coupon(prepared_order, wx_order_api, wx_token)
        assert wx_order_api.cancel(wx_token, order_id).json()["errno"] == 0
        body = wx_order_api.cancel(wx_token, order_id).json()
        assert body["errno"] == 725
        assert body["errmsg"] == "订单不能取消"

    def test_cancel_not_exist(self, wx_order_api, wx_token):
        """取消不存在的订单：errno=402 参数值不对"""
        assert wx_order_api.cancel(wx_token, 999999).json()["errno"] == 402

    def test_cancel_without_token(self, wx_order_api):
        """不带 token 取消订单：errno=501 请登录"""
        assert wx_order_api.cancel(None, 1).json()["errno"] == 501

    def test_cancel_missing_order_id(self, wx_order_api, wx_token):
        """取消订单不传 orderId：errno=401 参数不对"""
        body = wx_order_api.request("POST", "/wx/order/cancel", token=wx_token,
                                    token_header=WX_TOKEN_HEADER, json={}).json()
        assert body["errno"] == 401


class TestOrderFreightAndCouponLimit:
    """运费规则与优惠券门槛（用 4.90 元中性笔验证）"""

    def test_cheap_goods_checkout_adds_freight(self, wx_token, wx_address_api, wx_cart_api):
        """结算页：4.90 元商品不满 88 元，运费 8 元，应付 12.90 元"""
        address_id = wx_address_api.save(wx_token, *ADDRESS_ARGS).json()["data"]
        assert wx_cart_api.add(wx_token, CHEAP_GOODS_ID, CHEAP_PRODUCT_ID, 1).json()["errno"] == 0
        data = wx_cart_api.checkout(wx_token, cart_id=0, address_id=address_id,
                                    coupon_id=-1, user_coupon_id=-1).json()["data"]
        assert data["goodsTotalPrice"] == 4.9
        assert data["freightPrice"] == 8
        assert data["couponPrice"] == 0
        assert data["orderTotalPrice"] == 12.9
        assert data["actualPrice"] == 12.9

    def test_cheap_goods_submit_db_amounts(self, wx_token, wx_address_api, wx_cart_api,
                                           wx_order_api, db):
        """低价商品下单（不用券）：数据库金额 goods 4.90 + freight 8.00 = actual 12.90，库存 -1"""
        address_id = wx_address_api.save(wx_token, *ADDRESS_ARGS).json()["data"]
        wx_cart_api.add(wx_token, CHEAP_GOODS_ID, CHEAP_PRODUCT_ID, 1)
        stock_before = db.query_one(
            "select number from litemall_goods_product where id=%s", (CHEAP_PRODUCT_ID,))["number"]

        resp = wx_order_api.submit(wx_token, cart_id=0, address_id=address_id,
                                   coupon_id=-1, message="autotest订单-低价").json()
        assert resp["errno"] == 0
        row = _order_row(db, resp["data"]["orderId"])
        assert row["goods_price"] == CHEAP_PRICE
        assert row["freight_price"] == FREIGHT_FEE
        assert row["coupon_price"] == Decimal("0.00")
        assert row["order_price"] == Decimal("12.90")
        assert row["actual_price"] == Decimal("12.90")
        stock_after = db.query_one(
            "select number from litemall_goods_product where id=%s", (CHEAP_PRODUCT_ID,))["number"]
        assert stock_after == stock_before - 1

    def test_coupon_below_min_not_applicable(self, wx_token, wx_address_api, wx_cart_api,
                                             wx_coupon_api):
        """满 99 减 10 的券用于 4.90 元商品：结算页自动不使用该券（couponPrice=0）"""
        address_id = wx_address_api.save(wx_token, *ADDRESS_ARGS).json()["data"]
        wx_coupon_api.receive(wx_token, COUPON_ID)
        uc = wx_coupon_api.mylist(wx_token).json()["data"]["list"][0]
        wx_cart_api.add(wx_token, CHEAP_GOODS_ID, CHEAP_PRODUCT_ID, 1)

        data = wx_cart_api.checkout(wx_token, cart_id=0, address_id=address_id,
                                    coupon_id=uc["cid"], user_coupon_id=uc["id"]).json()["data"]
        assert data["goodsTotalPrice"] == 4.9
        assert data["couponPrice"] == 0
        assert data["freightPrice"] == 8
        assert data["orderTotalPrice"] == 12.9

    def test_submit_with_coupon_below_min_rejected(self, wx_token, wx_address_api, wx_cart_api,
                                                   wx_coupon_api, wx_order_api, db):
        """强行带不满足门槛的券提交订单：errno=402 参数值不对，不生成订单、不扣库存、券不核销"""
        address_id = wx_address_api.save(wx_token, *ADDRESS_ARGS).json()["data"]
        wx_coupon_api.receive(wx_token, COUPON_ID)
        uc = wx_coupon_api.mylist(wx_token).json()["data"]["list"][0]
        wx_cart_api.add(wx_token, CHEAP_GOODS_ID, CHEAP_PRODUCT_ID, 1)
        stock_before = db.query_one(
            "select number from litemall_goods_product where id=%s", (CHEAP_PRODUCT_ID,))["number"]

        body = wx_order_api.submit(wx_token, cart_id=0, address_id=address_id,
                                   coupon_id=uc["cid"], user_coupon_id=uc["id"]).json()
        assert body["errno"] == 402
        assert body["errmsg"] == "参数值不对"
        assert db.query_one("select count(*) c from litemall_order where user_id=%s",
                            (TEST_USER_ID,))["c"] == 0
        assert db.query_one("select number from litemall_goods_product where id=%s",
                            (CHEAP_PRODUCT_ID,))["number"] == stock_before
        assert db.query_one("select status from litemall_coupon_user where id=%s",
                            (uc["id"],))["status"] == 0


class TestOrderSubmitErrors:
    """下单接口异常入参 / 权限"""

    def test_submit_without_token(self, wx_order_api):
        """不带 token 下单：errno=501 请登录"""
        body = wx_order_api.submit(None, 0, 1, -1).json()
        assert body["errno"] == 501

    def test_submit_missing_fields(self, wx_order_api, wx_token):
        """不传 cartId/addressId/couponId：errno=401 参数不对"""
        body = wx_order_api.request("POST", "/wx/order/submit", token=wx_token,
                                    token_header=WX_TOKEN_HEADER, json={}).json()
        assert body["errno"] == 401

    def test_submit_invalid_address(self, wx_cart_api, wx_order_api, wx_token):
        """收货地址不存在（addressId=999999）：errno=401 参数不对"""
        wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1)
        body = wx_order_api.submit(wx_token, cart_id=0, address_id=999999, coupon_id=-1).json()
        assert body["errno"] == 401

    def test_submit_empty_cart(self, wx_address_api, wx_order_api, wx_token):
        """购物车为空时下单：errno=402 参数值不对"""
        address_id = wx_address_api.save(wx_token, *ADDRESS_ARGS).json()["data"]
        body = wx_order_api.submit(wx_token, cart_id=0, address_id=address_id, coupon_id=-1).json()
        assert body["errno"] == 402

    def test_submit_coupon_not_owned(self, wx_address_api, wx_cart_api, wx_order_api, wx_token):
        """使用未领取的优惠券（couponId=1）下单：errno=402 参数值不对"""
        address_id = wx_address_api.save(wx_token, *ADDRESS_ARGS).json()["data"]
        wx_cart_api.add(wx_token, GOODS_ID, PRODUCT_ID, 1)
        body = wx_order_api.submit(wx_token, cart_id=0, address_id=address_id, coupon_id=1).json()
        assert body["errno"] == 402

    def test_detail_not_exist(self, wx_order_api, wx_token):
        """查不存在的订单详情：errno=720 订单不存在"""
        body = wx_order_api.detail(wx_token, 999999).json()
        assert body["errno"] == 720
        assert body["errmsg"] == "订单不存在"

    def test_detail_missing_param(self, wx_order_api, wx_token):
        """订单详情不传 orderId：errno=402，提示参数不能为 null"""
        body = wx_order_api.request("GET", "/wx/order/detail", token=wx_token,
                                    token_header=WX_TOKEN_HEADER).json()
        assert body["errno"] == 402
        assert "null" in body["errmsg"].lower()  # 文案随 JVM 语言变化，只断言关键词

    def test_list_and_detail_without_token(self, wx_order_api):
        """不带 token 查订单列表/详情：errno=501 请登录"""
        assert wx_order_api.list_orders(None).json()["errno"] == 501
        assert wx_order_api.detail(None, 1).json()["errno"] == 501
