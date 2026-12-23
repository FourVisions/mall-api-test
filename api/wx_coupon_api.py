"""小程序端（wx）优惠券接口封装。

对应源码：WxCouponController.java
"""
from api.base_api import WX_TOKEN_HEADER, BaseApi


class WxCouponApi(BaseApi):
    PREFIX = "/wx/coupon"

    def list_coupons(self, token=None, **params):
        """GET /wx/coupon/list  可领取的优惠券列表（登录后可看到是否已领）"""
        return self.request("GET", f"{self.PREFIX}/list", token=token,
                            token_header=WX_TOKEN_HEADER, params=params)

    def mylist(self, token, status=None, **params):
        """GET /wx/coupon/mylist  我的优惠券（返回项 id=用户券id，cid=优惠券id）"""
        if status is not None:
            params["status"] = status
        return self.request("GET", f"{self.PREFIX}/mylist", token=token,
                            token_header=WX_TOKEN_HEADER, params=params)

    def selectlist(self, token, cart_id=0, groupon_rules_id=0):
        """GET /wx/coupon/selectlist  当前购物车可用的优惠券"""
        return self.request("GET", f"{self.PREFIX}/selectlist", token=token,
                            token_header=WX_TOKEN_HEADER,
                            params={"cartId": cart_id, "grouponRulesId": groupon_rules_id})

    def receive(self, token, coupon_id):
        """POST /wx/coupon/receive  JSON: {couponId: xxx}  领取优惠券"""
        return self.request("POST", f"{self.PREFIX}/receive", token=token,
                            token_header=WX_TOKEN_HEADER, json={"couponId": coupon_id})

    def exchange(self, token, code):
        """POST /wx/coupon/exchange  JSON: {code: xxx}  兑换码兑换优惠券"""
        return self.request("POST", f"{self.PREFIX}/exchange", token=token,
                            token_header=WX_TOKEN_HEADER, json={"code": code})
