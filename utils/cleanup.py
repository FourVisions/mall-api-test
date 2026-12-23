"""测试数据清理：把测试账号 user123 在订单/购物车/地址/优惠券相关表里产生的数据清干净。

为什么需要：
  下单一类用例会往 litemall_order / litemall_order_goods / litemall_coupon_user /
  litemall_cart / litemall_address 写数据，库存 litemall_goods_product.number 也会被扣减。
  不清理的话下次跑用例库存、订单数、优惠券状态都会被上一次的结果影响，用例不再可重复。

清理策略（按顺序）：
  1. 先把该用户“未支付(101)”的订单调取消接口取消 —— 让业务代码自己把库存加回去、
     把优惠券状态退回来，而不是我们直接改库存字段；
  2. 再物理删除这些订单的 order_goods / order 行，以及 coupon_user / cart / address 行。
"""
from utils.db import DB

TEST_USER_ID = 1  # user123


def cleanup_test_user_data(db: DB, order_api=None, token=None, user_id: int = TEST_USER_ID):
    """清理测试账号的订单/优惠券/购物车/地址数据。

    :param db: DB 实例
    :param order_api: WxOrderApi 实例；传入后会先通过接口取消未支付订单以恢复库存和优惠券
    :param token: wx 用户 token（取消订单需要登录态）
    :param user_id: 要清理的用户 id，默认 user123 的 id=1
    """
    orders = db.query_all(
        "select id, order_status from litemall_order where user_id=%s", (user_id,))

    # 1. 未支付订单先走业务取消，恢复库存 / 返还优惠券
    if order_api is not None and token:
        for o in orders:
            if o["order_status"] == 101:
                order_api.cancel(token, o["id"])

    # 2. 物理删除测试产生的数据
    order_ids = [o["id"] for o in orders]
    if order_ids:
        placeholders = ",".join(["%s"] * len(order_ids))
        db.execute(f"delete from litemall_order_goods where order_id in ({placeholders})",
                   tuple(order_ids))
        db.execute("delete from litemall_order where user_id=%s", (user_id,))

    db.execute("delete from litemall_coupon_user where user_id=%s", (user_id,))
    db.execute("delete from litemall_cart where user_id=%s", (user_id,))
    db.execute("delete from litemall_address where user_id=%s", (user_id,))
