"""Standard-library integration tests for the campus marketplace API."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import database as db  # noqa: E402
import server as market_server  # noqa: E402


class ApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(cls.tmpdir.name) / "test.db"
        db.init_db(seed=False)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), market_server.MarketHandler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.tmpdir.cleanup()

    def request(self, method, path, body=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def register(self, username, display_name=None):
        status, data = self.request("POST", "/api/register", {
            "username": username,
            "password": "123456",
            "display_name": display_name or username,
            "campus": "测试学院",
        })
        self.assertEqual(status, 201, data)
        return data["token"], data["user"]

    def publish(self, token, title, price, category="教材书籍"):
        status, data = self.request("POST", "/api/items", {
            "title": title,
            "description": "自动化测试商品",
            "category": category,
            "price": price,
            "condition": "九成新",
        }, token)
        self.assertEqual(status, 201, data)
        return data


class HealthTests(ApiTestCase):
    def test_health(self):
        status, data = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])


class AuthTests(ApiTestCase):
    def test_register_login_and_duplicate(self):
        token, user = self.register("testuser")
        self.assertEqual(user["username"], "testuser")
        status, data = self.request("POST", "/api/register", {"username": "testuser", "password": "123456"})
        self.assertEqual(status, 409)
        status, data = self.request("POST", "/api/login", {"username": "testuser", "password": "wrong"})
        self.assertEqual(status, 401)
        status, data = self.request("POST", "/api/login", {"username": "testuser", "password": "123456"})
        self.assertEqual(status, 200)
        self.assertTrue(data["token"])
        status, data = self.request("GET", "/api/me", token=token)
        self.assertEqual(status, 200)
        self.assertEqual(data["user"]["id"], user["id"])

    def test_protected_endpoint_requires_token(self):
        status, data = self.request("POST", "/api/items", {"title": "x", "price": 1})
        self.assertEqual(status, 401)


class ItemTests(ApiTestCase):
    def test_publish_search_and_validation(self):
        token, _ = self.register("seller")
        created = self.publish(token, "线性代数教材", 28.5)
        self.assertEqual(created["status"], "在售")
        status, data = self.request("GET", "/api/items?keyword=%E7%BA%BF%E6%80%A7%E4%BB%A3%E6%95%B0")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["items"][0]["title"], "线性代数教材")
        status, _ = self.request("POST", "/api/items", {
            "title": "无效价格", "description": "x", "category": "教材书籍",
            "price": -1, "condition": "全新",
        }, token)
        self.assertEqual(status, 400)

    def test_sorting_and_category_filter(self):
        token, _ = self.register("sortuser")
        self.publish(token, "便宜书", 10, "教材书籍")
        self.publish(token, "贵台灯", 99, "宿舍生活")
        status, data = self.request("GET", "/api/items?sort=price_asc")
        self.assertEqual(status, 200)
        self.assertLessEqual(data["items"][0]["price"], data["items"][1]["price"])
        status, data = self.request("GET", "/api/items?category=%E5%AE%BF%E8%88%8D%E7%94%9F%E6%B4%BB")
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["items"][0]["title"], "贵台灯")

    def test_owner_permission(self):
        owner, _ = self.register("owner")
        other, _ = self.register("other")
        item = self.publish(owner, "专属物品", 50)
        status, _ = self.request("PUT", f"/api/items/{item['id']}", {"title": "被改标题"}, other)
        self.assertEqual(status, 403)
        status, _ = self.request("DELETE", f"/api/items/{item['id']}", token=other)
        self.assertEqual(status, 403)
        status, data = self.request("PUT", f"/api/items/{item['id']}", {"status": "已售"}, owner)
        self.assertEqual(status, 200)
        self.assertEqual(data["item"]["status"], "已售")


class InteractionTests(ApiTestCase):
    def test_favorite_toggle_and_list(self):
        seller, _ = self.register("favseller")
        buyer, _ = self.register("favbuyer")
        item = self.publish(seller, "可收藏物品", 66)
        status, data = self.request("POST", f"/api/items/{item['id']}/favorite", token=buyer)
        self.assertEqual(status, 200)
        self.assertTrue(data["favorited"])
        status, data = self.request("GET", "/api/favorites", token=buyer)
        self.assertEqual(len(data["items"]), 1)
        status, data = self.request("POST", f"/api/items/{item['id']}/favorite", token=buyer)
        self.assertFalse(data["favorited"])

    def test_inquiry_and_reply_permission(self):
        seller, _ = self.register("inqseller")
        buyer, _ = self.register("inqbuyer")
        item = self.publish(seller, "可咨询物品", 88)
        status, data = self.request("POST", f"/api/items/{item['id']}/inquiries",
                                    {"content": "请问可以优惠吗？"}, buyer)
        self.assertEqual(status, 201)
        inquiry_id = data["id"]
        status, _ = self.request("POST", f"/api/inquiries/{inquiry_id}/reply", {"reply": "不能"}, buyer)
        self.assertEqual(status, 403)
        status, _ = self.request("POST", f"/api/inquiries/{inquiry_id}/reply", {"reply": "可以小刀"}, seller)
        self.assertEqual(status, 200)
        status, data = self.request("GET", "/api/inquiries", token=buyer)
        self.assertEqual(data["inquiries"][0]["reply"], "可以小刀")

    def test_order_flow_marks_item_sold(self):
        seller, _ = self.register("ordseller")
        buyer, _ = self.register("ordbuyer")
        item = self.publish(seller, "可交易物品", 120)
        status, data = self.request("POST", f"/api/items/{item['id']}/orders", token=buyer)
        self.assertEqual(status, 201)
        order_id = data["id"]
        status, _ = self.request("POST", f"/api/items/{item['id']}/orders", token=buyer)
        self.assertEqual(status, 409)
        status, _ = self.request("PUT", f"/api/orders/{order_id}/status",
                                 {"status": "已成交"}, buyer)
        self.assertEqual(status, 403)
        status, _ = self.request("PUT", f"/api/orders/{order_id}/status",
                                 {"status": "已成交"}, seller)
        self.assertEqual(status, 200)
        status, data = self.request("GET", f"/api/items/{item['id']}")
        self.assertEqual(data["item"]["status"], "已售")


if __name__ == "__main__":
    unittest.main(verbosity=2)
