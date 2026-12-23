"""数据库工具层：pymysql 封装，供数据库断言和测试数据清理使用。

用法：
    db = DB()
    stock = db.query_one("select number from litemall_goods_product where id=%s", (7,))["number"]
    rows = db.query_all("select id from litemall_cart where user_id=%s", (1,))
    affected = db.execute("delete from litemall_cart where id=%s", (cart_id,))

注意：
  - 连接参数全部来自 config/.env，不在代码里写死密码；
  - SQL 参数一律用 %s 占位，由 pymysql 负责转义，不要拼接字符串；
  - autocommit=True，每条 execute 立即生效（测试清理需要）。
"""
import pymysql
from pymysql.cursors import DictCursor

from config.config import Config


class DB:
    def __init__(self):
        self.conn = pymysql.connect(**Config.db_config(), cursorclass=DictCursor, autocommit=True)

    def _ensure_connected(self):
        # 连接断了就重新建一个（pymysql 的 ping(reconnect=True) 已废弃）
        if not self.conn.open:
            self.conn = pymysql.connect(**Config.db_config(), cursorclass=DictCursor,
                                        autocommit=True)

    def query_one(self, sql: str, params=None):
        """查询单行，返回 dict；没有数据返回 None"""
        self._ensure_connected()
        with self.conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()

    def query_all(self, sql: str, params=None):
        """查询多行，返回 list[dict]"""
        self._ensure_connected()
        with self.conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def execute(self, sql: str, params=None) -> int:
        """执行增/删/改，返回受影响行数"""
        self._ensure_connected()
        with self.conn.cursor() as cur:
            affected = cur.execute(sql, params)
            return affected

    def close(self):
        self.conn.close()
