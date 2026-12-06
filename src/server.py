"""Campus second-hand marketplace - standard-library HTTP API server.

Run:  python src/server.py --port 8000
Open: http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import re
import sqlite3
import traceback
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import database as db

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
MAX_BODY = 1024 * 1024
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")


class APIError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class MarketHandler(BaseHTTPRequestHandler):
    server_version = "CampusMarketDemo/1.0"

    # ---------- infrastructure ----------
    def log_message(self, fmt: str, *args: Any) -> None:
        print("[HTTP] %s - %s" % (self.address_string(), fmt % args))

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    def _json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length == 0:
            return {}
        if length > MAX_BODY:
            raise APIError(413, "请求内容过大")
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise APIError(400, "请求体不是合法的 JSON")
        if not isinstance(data, dict):
            raise APIError(400, "请求体必须是 JSON 对象")
        return data

    def _token(self) -> str | None:
        header = self.headers.get("Authorization") or ""
        if header.lower().startswith("bearer "):
            return header[7:].strip()
        return None

    def _current_user(self, required: bool = True) -> sqlite3.Row | None:
        token = self._token()
        if not token:
            if required:
                raise APIError(401, "请先登录")
            return None
        with db.connection() as conn:
            row = conn.execute(
                "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id "
                "WHERE s.token=? AND s.expires_at>?",
                (token, db.now()),
            ).fetchone()
        if row is None and required:
            raise APIError(401, "登录状态已失效，请重新登录")
        return row

    def _issue_token(self, conn: sqlite3.Connection, user_id: int) -> str:
        token = __import__("secrets").token_urlsafe(32)
        created = datetime.now()
        conn.execute(
            "INSERT INTO sessions(token,user_id,created_at,expires_at) VALUES(?,?,?,?)",
            (
                token,
                user_id,
                created.strftime("%Y-%m-%d %H:%M:%S"),
                (created + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        return token

    # ---------- HTTP verbs ----------
    def do_OPTIONS(self) -> None:
        self._send_json(204, {})

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = {k: v[0] for k, v in parse_qs(parsed.query, keep_blank_values=True).items()}
        try:
            if path.startswith("/api/"):
                result = self._handle_api(method, path, query)
                self._send_json(result[0], result[1])
            else:
                if method != "GET":
                    raise APIError(405, "不支持的请求方法")
                self._serve_static(path)
        except APIError as exc:
            self._send_json(exc.status, {"error": exc.message})
        except Exception:
            traceback.print_exc()
            self._send_json(500, {"error": "服务器内部错误，请查看控制台日志"})

    # ---------- static files ----------
    def _serve_static(self, path: str) -> None:
        rel = "index.html" if path == "/" else unquote(path).lstrip("/")
        target = (STATIC_DIR / rel).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")
            return
        content = target.read_bytes()
        mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if mime.startswith("text/") or mime in ("application/javascript",):
            mime += "; charset=utf-8"
        self._send_bytes(200, content, mime)

    # ---------- API router ----------
    def _handle_api(
        self, method: str, path: str, query: dict[str, str]
    ) -> tuple[int, Any]:
        if path == "/api/health":
            return 200, {"ok": True, "service": "campus-market", "time": db.now()}

        if path == "/api/register" and method == "POST":
            return self._register()
        if path == "/api/login" and method == "POST":
            return self._login()
        if path == "/api/logout" and method == "POST":
            return self._logout()
        if path == "/api/me" and method == "GET":
            user = self._current_user()
            return 200, {"user": self._user_dict(user)}

        if path == "/api/items" and method == "GET":
            return 200, {"items": self._list_items(query)}
        if path == "/api/items" and method == "POST":
            return 201, self._create_item()
        if path == "/api/my/items" and method == "GET":
            return 200, {"items": self._my_items(query)}

        match = re.fullmatch(r"/api/items/(\d+)", path)
        if match:
            item_id = int(match.group(1))
            if method == "GET":
                return 200, {"item": self._get_item(item_id)}
            if method == "PUT":
                return 200, {"item": self._update_item(item_id)}
            if method == "DELETE":
                return 200, self._delete_item(item_id)

        match = re.fullmatch(r"/api/items/(\d+)/favorite", path)
        if match and method == "POST":
            return 200, self._toggle_favorite(int(match.group(1)))

        match = re.fullmatch(r"/api/items/(\d+)/inquiries", path)
        if match and method == "POST":
            return 201, self._create_inquiry(int(match.group(1)))

        match = re.fullmatch(r"/api/items/(\d+)/orders", path)
        if match and method == "POST":
            return 201, self._create_order(int(match.group(1)))

        if path == "/api/favorites" and method == "GET":
            return 200, {"items": self._favorites()}
        if path == "/api/inquiries" and method == "GET":
            return 200, {"inquiries": self._inquiries()}
        if path == "/api/orders" and method == "GET":
            return 200, {"orders": self._orders()}

        match = re.fullmatch(r"/api/inquiries/(\d+)/reply", path)
        if match and method == "POST":
            return 200, self._reply_inquiry(int(match.group(1)))

        match = re.fullmatch(r"/api/orders/(\d+)/status", path)
        if match and method == "PUT":
            return 200, self._update_order_status(int(match.group(1)))

        if path == "/api/stats" and method == "GET":
            return 200, self._stats()

        raise APIError(404, "接口不存在")

    # ---------- serialization helpers ----------
    @staticmethod
    def _user_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "username": row["username"],
            "display_name": row["display_name"],
            "campus": row["campus"],
            "created_at": row["created_at"],
        }

    def _item_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "category": row["category"],
            "price": row["price"],
            "condition": row["condition"],
            "status": row["status"],
            "views": row["views"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "seller_id": row["owner_id"],
            "seller_name": row["seller_name"],
            "seller_campus": row["seller_campus"],
            "favorite_count": row["favorite_count"],
            "inquiry_count": row["inquiry_count"],
            "is_favorite": bool(row["is_favorite"]),
        }

    ITEM_SELECT = """
        SELECT i.*, u.display_name AS seller_name, u.campus AS seller_campus,
               (SELECT COUNT(*) FROM favorites f WHERE f.item_id=i.id) AS favorite_count,
               (SELECT COUNT(*) FROM inquiries q WHERE q.item_id=i.id) AS inquiry_count,
               EXISTS(SELECT 1 FROM favorites f WHERE f.item_id=i.id AND f.user_id=?) AS is_favorite
        FROM items i JOIN users u ON u.id=i.owner_id
    """

    def _fetch_item(self, conn: sqlite3.Connection, item_id: int, user_id: int) -> sqlite3.Row | None:
        return conn.execute(self.ITEM_SELECT + " WHERE i.id=?", (user_id, item_id)).fetchone()

    @staticmethod
    def _require_str(body: dict[str, Any], key: str, min_len: int, max_len: int) -> str:
        value = body.get(key)
        if not isinstance(value, str):
            raise APIError(400, f"{key} 必须是字符串")
        value = value.strip()
        if not (min_len <= len(value) <= max_len):
            raise APIError(400, f"{key} 长度必须在 {min_len}-{max_len} 之间")
        return value

    @staticmethod
    def _require_price(body: dict[str, Any]) -> float:
        try:
            price = float(body.get("price"))
        except (TypeError, ValueError):
            raise APIError(400, "价格必须是数字")
        if not (0 < price <= 100000):
            raise APIError(400, "价格必须在 0-100000 之间")
        return round(price, 2)

    # ---------- auth ----------
    def _register(self) -> tuple[int, Any]:
        body = self._json_body()
        username = self._require_str(body, "username", 3, 20)
        if not USERNAME_RE.fullmatch(username):
            raise APIError(400, "账号只能包含字母、数字和下划线")
        password = self._require_str(body, "password", 6, 64)
        display_name = body.get("display_name") or username
        campus = body.get("campus") or "星海大学"
        if not isinstance(display_name, str) or not (1 <= len(display_name.strip()) <= 20):
            raise APIError(400, "昵称长度必须在 1-20 之间")
        if not isinstance(campus, str) or len(campus.strip()) > 40:
            raise APIError(400, "学校信息过长")

        salt, digest = db.hash_password(password)
        with db.connection() as conn:
            if conn.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
                raise APIError(409, "该账号已存在")
            cur = conn.execute(
                "INSERT INTO users(username,password_hash,salt,display_name,campus,created_at) "
                "VALUES(?,?,?,?,?,?)",
                (username, digest, salt, display_name.strip(), campus.strip(), db.now()),
            )
            token = self._issue_token(conn, cur.lastrowid)
            user = conn.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
        return 201, {"token": token, "user": self._user_dict(user)}

    def _login(self) -> tuple[int, Any]:
        body = self._json_body()
        username = self._require_str(body, "username", 1, 20)
        password = self._require_str(body, "password", 1, 64)
        with db.connection() as conn:
            user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            if user is None or not db.verify_password(
                password, user["salt"], user["password_hash"]
            ):
                raise APIError(401, "账号或密码错误")
            token = self._issue_token(conn, user["id"])
        return 200, {"token": token, "user": self._user_dict(user)}

    def _logout(self) -> tuple[int, Any]:
        token = self._token()
        if token:
            with db.connection() as conn:
                conn.execute("DELETE FROM sessions WHERE token=?", (token,))
        return 200, {"ok": True}

    # ---------- items ----------
    def _list_items(self, query: dict[str, str]) -> list[dict[str, Any]]:
        user = self._current_user(required=False)
        user_id = user["id"] if user else -1
        clauses: list[str] = []
        params: list[Any] = [user_id]
        status = query.get("status", "在售")
        if status not in db.ITEM_STATUS:
            status = "在售"
        clauses.append("i.status=?")
        params.append(status)
        if query.get("keyword"):
            clauses.append("(i.title LIKE ? OR i.description LIKE ?)")
            kw = f"%{query['keyword'].strip()}%"
            params.extend([kw, kw])
        if query.get("category") and query["category"] in db.CATEGORIES:
            clauses.append("i.category=?")
            params.append(query["category"])
        if query.get("seller_id", "").isdigit():
            clauses.append("i.owner_id=?")
            params.append(int(query["seller_id"]))
        sort_map = {
            "latest": "i.id DESC",
            "price_asc": "i.price ASC",
            "price_desc": "i.price DESC",
            "hot": "i.views DESC",
        }
        order_by = sort_map.get(query.get("sort", "latest"), "i.id DESC")
        sql = self.ITEM_SELECT + (" WHERE " + " AND ".join(clauses) if clauses else "")
        sql += f" ORDER BY {order_by}"
        with db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._item_dict(r) for r in rows]

    def _my_items(self, query: dict[str, str]) -> list[dict[str, Any]]:
        user = self._current_user()
        params: dict[str, Any] = {"user_id": user["id"], "fav_user": user["id"]}
        sql = self.ITEM_SELECT.replace("WHERE i.id=?", "") + " WHERE i.owner_id=:user_id"
        if query.get("status") in db.ITEM_STATUS:
            sql += " AND i.status=:status"
            params["status"] = query["status"]
        sql += " ORDER BY i.id DESC"
        with db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._item_dict(r) for r in rows]

    def _get_item(self, item_id: int) -> dict[str, Any]:
        user = self._current_user(required=False)
        with db.connection() as conn:
            conn.execute("UPDATE items SET views=views+1 WHERE id=?", (item_id,))
            row = self._fetch_item(conn, item_id, user["id"] if user else -1)
        if row is None:
            raise APIError(404, "物品不存在")
        return self._item_dict(row)

    def _create_item(self) -> dict[str, Any]:
        user = self._current_user()
        body = self._json_body()
        title = self._require_str(body, "title", 2, 60)
        description = self._require_str(body, "description", 0, 1000)
        category = body.get("category")
        condition = body.get("condition")
        if category not in db.CATEGORIES:
            raise APIError(400, "请选择有效的分类")
        if condition not in db.CONDITIONS:
            raise APIError(400, "请选择有效的成色")
        price = self._require_price(body)
        with db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO items(owner_id,title,description,category,price,condition,status,views,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,'在售',0,?,?)",
                (user["id"], title, description, category, price, condition, db.now(), db.now()),
            )
            row = self._fetch_item(conn, cur.lastrowid, user["id"])
        return self._item_dict(row)

    def _update_item(self, item_id: int) -> dict[str, Any]:
        user = self._current_user()
        body = self._json_body()
        with db.connection() as conn:
            item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
            if item is None:
                raise APIError(404, "物品不存在")
            if item["owner_id"] != user["id"]:
                raise APIError(403, "只能修改自己发布的物品")
            fields: dict[str, Any] = {}
            if "title" in body:
                fields["title"] = self._require_str(body, "title", 2, 60)
            if "description" in body:
                fields["description"] = self._require_str(body, "description", 0, 1000)
            if "category" in body:
                if body["category"] not in db.CATEGORIES:
                    raise APIError(400, "请选择有效的分类")
                fields["category"] = body["category"]
            if "condition" in body:
                if body["condition"] not in db.CONDITIONS:
                    raise APIError(400, "请选择有效的成色")
                fields["condition"] = body["condition"]
            if "price" in body:
                fields["price"] = self._require_price(body)
            if "status" in body:
                if body["status"] not in db.ITEM_STATUS:
                    raise APIError(400, "物品状态无效")
                fields["status"] = body["status"]
            if not fields:
                raise APIError(400, "没有需要更新的字段")
            assignments = ", ".join(f"{k}=?" for k in fields)
            conn.execute(
                f"UPDATE items SET {assignments}, updated_at=? WHERE id=?",
                (*fields.values(), db.now(), item_id),
            )
            row = self._fetch_item(conn, item_id, user["id"])
        return self._item_dict(row)

    def _delete_item(self, item_id: int) -> tuple[int, Any]:
        user = self._current_user()
        with db.connection() as conn:
            item = conn.execute("SELECT owner_id FROM items WHERE id=?", (item_id,)).fetchone()
            if item is None:
                raise APIError(404, "物品不存在")
            if item["owner_id"] != user["id"]:
                raise APIError(403, "只能删除自己发布的物品")
            conn.execute("DELETE FROM items WHERE id=?", (item_id,))
        return 200, {"ok": True, "message": "物品已删除"}

    # ---------- interactions ----------
    def _toggle_favorite(self, item_id: int) -> dict[str, Any]:
        user = self._current_user()
        with db.connection() as conn:
            if not conn.execute("SELECT 1 FROM items WHERE id=?", (item_id,)).fetchone():
                raise APIError(404, "物品不存在")
            existing = conn.execute(
                "SELECT id FROM favorites WHERE user_id=? AND item_id=?", (user["id"], item_id)
            ).fetchone()
            if existing:
                conn.execute("DELETE FROM favorites WHERE id=?", (existing["id"],))
                favorited = False
            else:
                conn.execute(
                    "INSERT INTO favorites(user_id,item_id,created_at) VALUES(?,?,?)",
                    (user["id"], item_id, db.now()),
                )
                favorited = True
            count = conn.execute(
                "SELECT COUNT(*) FROM favorites WHERE item_id=?", (item_id,)
            ).fetchone()[0]
        return {"favorited": favorited, "favorite_count": count}

    def _favorites(self) -> list[dict[str, Any]]:
        user = self._current_user()
        with db.connection() as conn:
            rows = conn.execute(
                self.ITEM_SELECT + " JOIN favorites fav ON fav.item_id=i.id "
                "WHERE fav.user_id=? ORDER BY fav.id DESC",
                (user["id"], user["id"]),
            ).fetchall()
        return [self._item_dict(r) for r in rows]

    def _create_inquiry(self, item_id: int) -> dict[str, Any]:
        user = self._current_user()
        body = self._json_body()
        content = self._require_str(body, "content", 2, 300)
        with db.connection() as conn:
            item = conn.execute("SELECT owner_id FROM items WHERE id=?", (item_id,)).fetchone()
            if item is None:
                raise APIError(404, "物品不存在")
            if item["owner_id"] == user["id"]:
                raise APIError(400, "不能咨询自己发布的物品")
            cur = conn.execute(
                "INSERT INTO inquiries(item_id,buyer_id,seller_id,content,created_at) VALUES(?,?,?,?,?)",
                (item_id, user["id"], item["owner_id"], content, db.now()),
            )
            inquiry_id = cur.lastrowid
        return {"id": inquiry_id, "message": "咨询已发送，等待卖家回复"}

    def _inquiries(self) -> list[dict[str, Any]]:
        user = self._current_user()
        with db.connection() as conn:
            rows = conn.execute(
                "SELECT q.*, i.title AS item_title, b.display_name AS buyer_name, "
                "s.display_name AS seller_name FROM inquiries q "
                "JOIN items i ON i.id=q.item_id "
                "JOIN users b ON b.id=q.buyer_id JOIN users s ON s.id=q.seller_id "
                "WHERE q.buyer_id=? OR q.seller_id=? ORDER BY q.id DESC",
                (user["id"], user["id"]),
            ).fetchall()
        return [dict(r) for r in rows]

    def _reply_inquiry(self, inquiry_id: int) -> dict[str, Any]:
        user = self._current_user()
        body = self._json_body()
        reply = self._require_str(body, "reply", 2, 300)
        with db.connection() as conn:
            row = conn.execute("SELECT * FROM inquiries WHERE id=?", (inquiry_id,)).fetchone()
            if row is None:
                raise APIError(404, "咨询不存在")
            if row["seller_id"] != user["id"]:
                raise APIError(403, "只有卖家可以回复咨询")
            conn.execute(
                "UPDATE inquiries SET reply=?, replied_at=? WHERE id=?",
                (reply, db.now(), inquiry_id),
            )
        return {"ok": True, "message": "回复成功"}

    def _create_order(self, item_id: int) -> dict[str, Any]:
        user = self._current_user()
        with db.connection() as conn:
            item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
            if item is None:
                raise APIError(404, "物品不存在")
            if item["owner_id"] == user["id"]:
                raise APIError(400, "不能购买自己发布的物品")
            if item["status"] != "在售":
                raise APIError(409, "该物品当前不可交易")
            existing = conn.execute(
                "SELECT id FROM orders WHERE item_id=? AND buyer_id=?", (item_id, user["id"])
            ).fetchone()
            if existing:
                raise APIError(409, "你已对该物品发起过交易意向")
            cur = conn.execute(
                "INSERT INTO orders(item_id,buyer_id,seller_id,status,created_at,updated_at) "
                "VALUES(?,?,?,'意向中',?,?)",
                (item_id, user["id"], item["owner_id"], db.now(), db.now()),
            )
            order_id = cur.lastrowid
        return {"id": order_id, "message": "交易意向已发送"}

    def _orders(self) -> list[dict[str, Any]]:
        user = self._current_user()
        with db.connection() as conn:
            rows = conn.execute(
                "SELECT o.*, i.title AS item_title, i.price AS item_price, "
                "b.display_name AS buyer_name, s.display_name AS seller_name "
                "FROM orders o JOIN items i ON i.id=o.item_id "
                "JOIN users b ON b.id=o.buyer_id JOIN users s ON s.id=o.seller_id "
                "WHERE o.buyer_id=? OR o.seller_id=? ORDER BY o.id DESC",
                (user["id"], user["id"]),
            ).fetchall()
        return [dict(r) for r in rows]

    def _update_order_status(self, order_id: int) -> dict[str, Any]:
        user = self._current_user()
        body = self._json_body()
        status = body.get("status")
        if status not in db.ORDER_STATUS:
            raise APIError(400, "订单状态无效")
        with db.connection() as conn:
            order = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
            if order is None:
                raise APIError(404, "订单不存在")
            if order["status"] != "意向中":
                raise APIError(409, "该意向已结束")
            if status == "已取消" and order["buyer_id"] != user["id"]:
                raise APIError(403, "只有买家可以取消意向")
            if status == "已成交" and order["seller_id"] != user["id"]:
                raise APIError(403, "只有卖家可以确认成交")
            conn.execute(
                "UPDATE orders SET status=?, updated_at=? WHERE id=?",
                (status, db.now(), order_id),
            )
            if status == "已成交":
                conn.execute(
                    "UPDATE items SET status='已售', updated_at=? WHERE id=?",
                    (db.now(), order["item_id"]),
                )
        return {"ok": True, "message": f"交易状态已更新为{status}"}

    def _stats(self) -> dict[str, Any]:
        with db.connection() as conn:
            on_sale = conn.execute(
                "SELECT COUNT(*) FROM items WHERE status='在售'"
            ).fetchone()[0]
            users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            orders = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE status='已成交'"
            ).fetchone()[0]
        return {"on_sale": on_sale, "users": users, "deals": orders}


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    db.init_db(seed=True)
    return ThreadingHTTPServer((host, port), MarketHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="校园二手物品交易小系统 Demo")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = create_server(args.host, args.port)
    print(f"Campus Market running at http://{args.host}:{args.port}")
    print("Demo accounts: xiaolin / azhe / nana, password: 123456")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
