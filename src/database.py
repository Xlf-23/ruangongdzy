"""SQLite database layer for the campus second-hand marketplace demo.

Only Python standard library is used so the project can run without extra
package installation. All write operations use parameterized SQL.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "campus_market.db"

CATEGORIES = ("教材书籍", "电子产品", "宿舍生活", "运动户外", "其他")
CONDITIONS = ("全新", "九成新", "八成新", "七成新", "有使用痕迹")
ITEM_STATUS = ("在售", "已售", "下架")
ORDER_STATUS = ("意向中", "已成交", "已取消")


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def connection() -> sqlite3.Connection:
    """Transaction context that also closes the connection on Windows."""
    conn = get_conn()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000
    ).hex()
    return salt, digest


def verify_password(password: str, salt: str, expected: str) -> bool:
    _, actual = hash_password(password, salt)
    return secrets.compare_digest(actual, expected)


def init_db(seed: bool = True) -> None:
    with connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                display_name TEXT NOT NULL,
                campus TEXT NOT NULL DEFAULT '星海大学',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                condition TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT '在售',
                views INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, item_id),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS inquiries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                buyer_id INTEGER NOT NULL,
                seller_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                reply TEXT,
                created_at TEXT NOT NULL,
                replied_at TEXT,
                FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE CASCADE,
                FOREIGN KEY(buyer_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(seller_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                buyer_id INTEGER NOT NULL,
                seller_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT '意向中',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(item_id, buyer_id),
                FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE CASCADE,
                FOREIGN KEY(buyer_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(seller_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_items_status ON items(status);
            CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
            CREATE INDEX IF NOT EXISTS idx_items_owner ON items(owner_id);
            CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id);
            CREATE INDEX IF NOT EXISTS idx_inquiries_seller ON inquiries(seller_id);
            """
        )
        if seed and conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            _seed(conn)


def _seed(conn: sqlite3.Connection) -> None:
    """Insert deterministic demo data for the course demo."""
    stamp = now()
    demo_users = [
        ("xiaolin", "小林", "计算机学院", "123456"),
        ("azhe", "阿哲", "经济管理学院", "123456"),
        ("nana", "娜娜", "外国语学院", "123456"),
    ]
    user_ids: dict[str, int] = {}
    for username, display, campus, password in demo_users:
        salt, digest = hash_password(password)
        cur = conn.execute(
            "INSERT INTO users(username, password_hash, salt, display_name, campus, created_at) "
            "VALUES(?,?,?,?,?,?)",
            (username, digest, salt, display, campus, stamp),
        )
        user_ids[username] = cur.lastrowid

    demo_items = [
        ("xiaolin", "高等数学（同济第七版）上下册", "教材书籍", 35.0, "八成新", "教材几乎无笔记，封面有轻微折痕，适合大一新生。", 86),
        ("xiaolin", "iPad 9 64G 深空灰 + 手写笔", "电子产品", 1150.0, "九成新", "考研结束闲置，屏幕无划痕，电池健康 92%，送保护壳和类纸膜。", 132),
        ("azhe", "宿舍小冰箱 50L", "宿舍生活", 180.0, "八成新", "搬宿舍低价出，制冷正常，噪音小，可送到宿舍楼下。", 74),
        ("azhe", "尤尼克斯羽毛球拍双拍套装", "运动户外", 120.0, "九成新", "买来只打过两次，含球包和三只羽毛球。", 51),
        ("nana", "英语六级真题+词汇书套装", "教材书籍", 20.0, "七成新", "真题做了两遍，部分有荧光笔标记，不影响使用。", 63),
        ("nana", "简约台灯（可调节色温）", "宿舍生活", 45.0, "全新", "买重复了，未拆封，支持三档色温，宿舍学习很实用。", 39),
        ("xiaolin", "机械键盘 87 键 茶轴", "电子产品", 230.0, "八成新", "个人手感不喜欢，键帽已清洁，附原包装盒。", 97),
        ("azhe", "折叠自行车 20 寸", "运动户外", 320.0, "有使用痕迹", "校内通勤神器，车况正常，链条刚上过油，价格可小刀。", 118),
    ]
    item_ids: list[int] = []
    for owner, title, category, price, condition, desc, views in demo_items:
        cur = conn.execute(
            "INSERT INTO items(owner_id,title,description,category,price,condition,status,views,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,'在售',?,?,?)",
            (user_ids[owner], title, desc, category, price, condition, views, stamp, stamp),
        )
        item_ids.append(cur.lastrowid)

    # A few realistic interactions make the demo screens meaningful.
    conn.execute(
        "INSERT INTO favorites(user_id,item_id,created_at) VALUES(?,?,?)",
        (user_ids["xiaolin"], item_ids[2], stamp),
    )
    conn.execute(
        "INSERT INTO inquiries(item_id,buyer_id,seller_id,content,reply,created_at,replied_at) "
        "VALUES(?,?,?,?,?,?,?)",
        (
            item_ids[1], user_ids["azhe"], user_ids["xiaolin"],
            "手写笔的笔尖还有替换装吗？", "有一支备用笔尖，可以一起给你。", stamp, stamp,
        ),
    )
    conn.execute(
        "INSERT INTO orders(item_id,buyer_id,seller_id,status,created_at,updated_at) "
        "VALUES(?,?,?,'意向中',?,?)",
        (item_ids[5], user_ids["xiaolin"], user_ids["nana"], stamp, stamp),
    )
    conn.commit()
