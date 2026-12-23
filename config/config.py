"""配置层：统一从项目根目录的 .env 读取配置。

其他层不直接读 os.environ，一律通过 Config 取值，
这样配置项改名或换环境时只需要改这一个文件。
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录（config/ 的上一级），保证在任意目录下运行 pytest 都能找到 .env
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class Config:
    # 被测系统
    BASE_URL = os.getenv("BASE_URL", "http://localhost:8080").rstrip("/")

    # 后台管理员账号
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

    # 小程序端用户账号
    WX_USERNAME = os.getenv("WX_USERNAME", "")
    WX_PASSWORD = os.getenv("WX_PASSWORD", "")

    # 数据库
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "litemall")

    # 请求超时时间（秒）
    TIMEOUT = 10

    @classmethod
    def db_config(cls) -> dict:
        """给 pymysql.connect(**Config.db_config()) 用的连接参数。"""
        return {
            "host": cls.DB_HOST,
            "port": cls.DB_PORT,
            "user": cls.DB_USER,
            "password": cls.DB_PASSWORD,
            "database": cls.DB_NAME,
            "charset": "utf8mb4",
        }
