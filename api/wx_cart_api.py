"""小程序端（wx）购物车接口封装（需要 wx token）。

对应源码：WxCartController.java
"""
from api.base_api import WX_TOKEN_HEADER, BaseApi


class WxCartApi(BaseApi):
    PREFIX = "/wx/cart"

    def index(self, token):
        """GET /wx/cart/index  购物车列表（cartTotal / cartList）"""
        return self.request("GET", f"{self.PREFIX}/index", token=token,
                            token_header=WX_TOKEN_HEADER)

    def add(self, token, goods_id, product_id, number=1):
        """POST /wx/cart/add  加入购物车（已存在则累加数量），返回购物车商品总件数"""
        return self.request("POST", f"{self.PREFIX}/add", token=token,
                            token_header=WX_TOKEN_HEADER,
                            json={"goodsId": goods_id, "productId": product_id, "number": number})

    def fastadd(self, token, goods_id, product_id, number=1):
        """POST /wx/cart/fastadd  立即购买（已存在则覆盖数量），返回购物车项 id"""
        return self.request("POST", f"{self.PREFIX}/fastadd", token=token,
                            token_header=WX_TOKEN_HEADER,
                            json={"goodsId": goods_id, "productId": product_id, "number": number})

    def update(self, token, cart_id, goods_id, product_id, number):
        """POST /wx/cart/update  修改购物车商品数量"""
        return self.request("POST", f"{self.PREFIX}/update", token=token,
                            token_header=WX_TOKEN_HEADER,
                            json={"id": cart_id, "goodsId": goods_id,
                                  "productId": product_id, "number": number})

    def checked(self, token, product_ids, is_checked=1):
        """POST /wx/cart/checked  勾选/取消勾选（按货品 productIds 批量操作）"""
        return self.request("POST", f"{self.PREFIX}/checked", token=token,
                            token_header=WX_TOKEN_HEADER,
                            json={"productIds": product_ids, "isChecked": is_checked})

    def delete(self, token, product_ids):
        """POST /wx/cart/delete  删除购物车商品（按货品 productIds 批量删除）"""
        return self.request("POST", f"{self.PREFIX}/delete", token=token,
                            token_header=WX_TOKEN_HEADER, json={"productIds": product_ids})

    def goodscount(self, token):
        """GET /wx/cart/goodscount  购物车商品总件数"""
        return self.request("GET", f"{self.PREFIX}/goodscount", token=token,
                            token_header=WX_TOKEN_HEADER)

    def checkout(self, token, cart_id=0, address_id=0, coupon_id=0, user_coupon_id=0,
                 groupon_rules_id=0):
        """GET /wx/cart/checkout  结算页数据：计算运费、优惠券、应付金额"""
        params = {
            "cartId": cart_id,
            "addressId": address_id,
            "couponId": coupon_id,
            "userCouponId": user_coupon_id,
            "grouponRulesId": groupon_rules_id,
        }
        return self.request("GET", f"{self.PREFIX}/checkout", token=token,
                            token_header=WX_TOKEN_HEADER, params=params)
