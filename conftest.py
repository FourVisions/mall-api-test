"""pytest 公共 fixture（全局生效）。

fixture 是 pytest 的“测试前置准备”：用例函数把 fixture 名写成参数，
pytest 会自动调用它并把返回值传进用例。

这里定义 4 个 session 级 fixture（整个测试会话只执行一次）：
  admin_api / admin_token  —— 后台管理端接口对象 + 登录 token
  wx_api    / wx_token     —— 小程序端接口对象 + 登录 token

注意：admin_token 是所有用例共用的“登录态”。需要测“退出登录使 token 失效”的用例，
请自己重新 login 拿一个独立 token，不要用这个共享 token，否则会影响其他用例。
"""
import pytest

from api.admin_auth_api import AdminAuthApi
from api.admin_coupon_api import AdminCouponApi
from api.admin_goods_api import AdminCategoryApi, AdminGoodsApi
from api.admin_user_api import AdminUserApi
from api.wx_address_api import WxAddressApi
from api.wx_auth_api import WxAuthApi
from api.wx_cart_api import WxCartApi
from api.wx_catalog_api import WxCatalogApi
from api.wx_coupon_api import WxCouponApi
from api.wx_goods_api import WxGoodsApi
from api.wx_order_api import WxOrderApi
from config.config import Config
from utils.db import DB


@pytest.fixture(scope="session")
def admin_api():
    return AdminAuthApi()


@pytest.fixture(scope="session")
def admin_token(admin_api):
    body = admin_api.login(Config.ADMIN_USERNAME, Config.ADMIN_PASSWORD).json()
    assert body.get("errno") == 0, f"管理员登录失败，无法继续测试: {body}"
    return body["data"]["token"]


@pytest.fixture(scope="session")
def wx_api():
    return WxAuthApi()


@pytest.fixture(scope="session")
def wx_token(wx_api):
    body = wx_api.login(Config.WX_USERNAME, Config.WX_PASSWORD).json()
    assert body.get("errno") == 0, f"小程序用户登录失败，无法继续测试: {body}"
    return body["data"]["token"]


# ---- 各业务接口对象（无状态，直接给用例用） ----

@pytest.fixture(scope="session")
def wx_goods_api():
    return WxGoodsApi()


@pytest.fixture(scope="session")
def wx_catalog_api():
    return WxCatalogApi()


@pytest.fixture(scope="session")
def admin_goods_api():
    return AdminGoodsApi()


@pytest.fixture(scope="session")
def admin_category_api():
    return AdminCategoryApi()


@pytest.fixture(scope="session")
def admin_user_api():
    return AdminUserApi()


@pytest.fixture(scope="session")
def admin_coupon_api():
    return AdminCouponApi()


@pytest.fixture(scope="session")
def wx_address_api():
    return WxAddressApi()


@pytest.fixture(scope="session")
def wx_cart_api():
    return WxCartApi()


@pytest.fixture(scope="session")
def wx_coupon_api():
    return WxCouponApi()


@pytest.fixture(scope="session")
def wx_order_api():
    return WxOrderApi()


@pytest.fixture(scope="session")
def db():
    """数据库连接（pymysql），供数据库断言和测试数据清理使用。"""
    conn = DB()
    yield conn
    conn.close()
