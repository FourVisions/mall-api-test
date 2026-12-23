"""后台管理端优惠券接口封装（需要后台 token）。

对应源码：AdminCouponController.java
"""
from api.base_api import BaseApi


class AdminCouponApi(BaseApi):
    PREFIX = "/admin/coupon"

    def list_coupons(self, token, **params):
        """GET /admin/coupon/list  优惠券列表，支持 name/type/status/page/limit/sort/order"""
        return self.request("GET", f"{self.PREFIX}/list", token=token, params=params)

    def list_user_coupons(self, token, **params):
        """GET /admin/coupon/listuser  用户领取的优惠券记录，支持 userId/couponId/status"""
        return self.request("GET", f"{self.PREFIX}/listuser", token=token, params=params)
