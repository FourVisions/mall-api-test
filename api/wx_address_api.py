"""小程序端（wx）收货地址接口封装（需要 wx token）。

对应源码：WxAddressController.java
"""
from api.base_api import WX_TOKEN_HEADER, BaseApi


class WxAddressApi(BaseApi):
    PREFIX = "/wx/address"

    def list(self, token):
        """GET /wx/address/list  当前用户的收货地址列表"""
        return self.request("GET", f"{self.PREFIX}/list", token=token,
                            token_header=WX_TOKEN_HEADER)

    def detail(self, token, address_id):
        """GET /wx/address/detail?id=  收货地址详情"""
        return self.request("GET", f"{self.PREFIX}/detail", token=token,
                            token_header=WX_TOKEN_HEADER, params={"id": address_id})

    def save(self, token, name, tel, province, city, county, address_detail,
             is_default=True, address_id=None, area_code="110101"):
        """POST /wx/address/save  新增（不传 address_id）或更新（传 address_id）收货地址

        后端校验要求 name/tel/province/city/county/areaCode/addressDetail/isDefault 都非空，
        tel 需匹配手机号格式。
        """
        payload = {
            "name": name,
            "tel": tel,
            "province": province,
            "city": city,
            "county": county,
            "areaCode": area_code,
            "addressDetail": address_detail,
            "isDefault": is_default,
        }
        if address_id is not None:
            payload["id"] = address_id
        return self.request("POST", f"{self.PREFIX}/save", token=token,
                            token_header=WX_TOKEN_HEADER, json=payload)

    def delete(self, token, address_id):
        """POST /wx/address/delete  JSON: {id: xxx}"""
        return self.request("POST", f"{self.PREFIX}/delete", token=token,
                            token_header=WX_TOKEN_HEADER, json={"id": address_id})
