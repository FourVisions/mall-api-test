"""接口层基类：统一拼 URL、统一超时、统一加 token 请求头。

约定：这一层只负责“发请求、返回 response”，不做业务断言。
"""
import logging

import requests

from config.config import Config

logger = logging.getLogger(__name__)

# litemall 的两套 token 请求头（来自源码）
ADMIN_TOKEN_HEADER = "X-Litemall-Admin-Token"
WX_TOKEN_HEADER = "X-Litemall-Token"


class BaseApi:
    def __init__(self, base_url: str = None):
        self.base_url = (base_url or Config.BASE_URL).rstrip("/")
        self.session = requests.Session()

    def request(self, method: str, path: str, token: str = None,
                token_header: str = ADMIN_TOKEN_HEADER, **kwargs) -> requests.Response:
        """发一个 HTTP 请求并返回 requests.Response。

        :param method: GET / POST / PUT / DELETE
        :param path: 接口路径，例如 /admin/auth/login
        :param token: 登录拿到的 token，没传就不带 token 头
        :param token_header: token 放在哪个请求头里（后台 / 小程序端不同）
        :param kwargs: 透传给 requests 的参数，如 json=... / params=... / headers=...
        """
        url = f"{self.base_url}{path}"
        headers = dict(kwargs.pop("headers", None) or {})
        if token:
            headers[token_header] = token
        kwargs.setdefault("timeout", Config.TIMEOUT)

        logger.debug("请求 %s %s headers=%s kwargs=%s", method, url, headers, kwargs)
        resp = self.session.request(method, url, headers=headers, **kwargs)
        logger.debug("响应 %s %s", resp.status_code, resp.text[:300])
        return resp
