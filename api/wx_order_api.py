"""小程序端（wx）订单接口封装（需要 wx token）。

对应源码：WxOrderController.java、WxOrderService.java
"""
from api.base_api import WX_TOKEN_HEADER, BaseApi


class WxOrderApi(BaseApi):
    PREFIX = "/wx/order"

    def list_orders(self, token, **params):
        """GET /wx/order/list  我的订单列表（showType/page/limit/sort/order）"""
        return self.request("GET", f"{self.PREFIX}/list", token=token,
                            token_header=WX_TOKEN_HEADER, params=params)

    def detail(self, token, order_id):
        """GET /wx/order/detail?orderId=  订单详情"""
        return self.request("GET", f"{self.PREFIX}/detail", token=token,
                            token_header=WX_TOKEN_HEADER, params={"orderId": order_id})

    def submit(self, token, cart_id, address_id, coupon_id, message="",
               user_coupon_id=None, groupon_rules_id=None, groupon_link_id=None):
        """POST /wx/order/submit  提交订单

        cartId=0 表示结算所有已勾选的购物车商品；couponId=-1 表示不使用优惠券；
        使用优惠券时 couponId 传优惠券 id，userCouponId 传用户券 id。
        返回 data: {orderId, payed, grouponLinkId}
        """
        payload = {
            "cartId": cart_id,
            "addressId": address_id,
            "couponId": coupon_id,
            "message": message,
        }
        if user_coupon_id is not None:
            payload["userCouponId"] = user_coupon_id
        if groupon_rules_id is not None:
            payload["grouponRulesId"] = groupon_rules_id
        if groupon_link_id is not None:
            payload["grouponLinkId"] = groupon_link_id
        return self.request("POST", f"{self.PREFIX}/submit", token=token,
                            token_header=WX_TOKEN_HEADER, json=payload)

    def cancel(self, token, order_id):
        """POST /wx/order/cancel  JSON: {orderId: xxx}  取消订单"""
        return self.request("POST", f"{self.PREFIX}/cancel", token=token,
                            token_header=WX_TOKEN_HEADER, json={"orderId": order_id})

    def confirm(self, token, order_id):
        """POST /wx/order/confirm  JSON: {orderId: xxx}  确认收货"""
        return self.request("POST", f"{self.PREFIX}/confirm", token=token,
                            token_header=WX_TOKEN_HEADER, json={"orderId": order_id})

    def delete(self, token, order_id):
        """POST /wx/order/delete  JSON: {orderId: xxx}  删除订单"""
        return self.request("POST", f"{self.PREFIX}/delete", token=token,
                            token_header=WX_TOKEN_HEADER, json={"orderId": order_id})
