import os
import re
import sqlite3
import tempfile
import unittest
from contextlib import closing

from app import create_app


API_KEY = "test-key-not-for-production"


class AgriConnectApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = os.path.join(self.temp_dir.name, "test.sqlite3")
        self.app = create_app(
            {
                "TESTING": True,
                "AGRI_API_KEY": API_KEY,
                "SECRET_KEY": "test-session-secret",
                "DATABASE": self.database,
                "INSTANCE_ID": "test-pod",
                "NODE_NAME": "test-node",
            }
        )
        self.client = self.app.test_client()
        self.auth = {"X-API-Key": API_KEY}

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf_token(self, response):
        match = re.search(
            r'name="_csrf_token" value="([^"]+)"',
            response.get_data(as_text=True),
        )
        self.assertIsNotNone(match, "page should include a CSRF token")
        return match.group(1)

    def register(self, email="buyer@example.com", role="buyer"):
        page = self.client.get("/register")
        return self.client.post(
            "/register",
            data={
                "_csrf_token": self.csrf_token(page),
                "name": "Aline Mukamana",
                "email": email,
                "role": role,
                "password": "secure-password-123",
                "confirm_password": "secure-password-123",
            },
            follow_redirects=True,
        )

    def login(self, email="buyer@example.com"):
        page = self.client.get("/login")
        return self.client.post(
            "/login",
            data={
                "_csrf_token": self.csrf_token(page),
                "email": email,
                "password": "secure-password-123",
            },
            follow_redirects=True,
        )

    def test_health_is_available_without_authentication(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "healthy")

    def test_marketplace_renders_and_searches_produce(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Today's harvest", response.data)
        self.assertEqual(response.data.count(b'class="product-card"'), 20)
        response = self.client.get("/?q=Huye")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Fresh beans", response.data)
        self.assertNotIn(b"Irish potatoes", response.data)

    def test_farmer_join_link_preselects_farmer_account(self):
        response = self.client.get("/register?role=farmer")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<option value="farmer" selected>', response.data)

    def test_registration_login_and_password_hashing(self):
        response = self.register()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please sign in", response.data)
        with closing(sqlite3.connect(self.database)) as db:
            password_hash = db.execute(
                "SELECT password_hash FROM users WHERE email = ?",
                ("buyer@example.com",),
            ).fetchone()[0]
        self.assertNotEqual(password_hash, "secure-password-123")
        self.assertTrue(password_hash.startswith("scrypt:"))

        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Hi, Aline", response.data)
        self.assertEqual(self.client.get("/account").status_code, 200)

    def test_settings_update_profile_and_password(self):
        self.register()
        self.login()
        settings_page = self.client.get("/settings")
        self.assertEqual(settings_page.status_code, 200)
        self.assertIn(b"Profile &amp; security", settings_page.data)
        self.assertIn(b"Settings", settings_page.data)
        token = self.csrf_token(settings_page)
        response = self.client.post(
            "/settings/profile",
            data={
                "_csrf_token": token,
                "name": "Aline Updated",
                "email": "aline.updated@example.com",
                "current_password": "secure-password-123",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your profile has been updated.", response.data)
        self.assertIn(b"aline.updated@example.com", response.data)

        settings_page = self.client.get("/settings")
        response = self.client.post(
            "/settings/password",
            data={
                "_csrf_token": self.csrf_token(settings_page),
                "current_password": "secure-password-123",
                "new_password": "new-secure-password-456",
                "confirm_password": "new-secure-password-456",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your password has been changed.", response.data)

        new_client = self.app.test_client()
        login_page = new_client.get("/login")
        old_password_response = new_client.post(
            "/login",
            data={
                "_csrf_token": self.csrf_token(login_page),
                "email": "aline.updated@example.com",
                "password": "secure-password-123",
            },
        )
        self.assertEqual(old_password_response.status_code, 401)
        login_page = new_client.get("/login")
        new_password_response = new_client.post(
            "/login",
            data={
                "_csrf_token": self.csrf_token(login_page),
                "email": "aline.updated@example.com",
                "password": "new-secure-password-456",
            },
        )
        self.assertEqual(new_password_response.status_code, 302)

    def test_settings_reject_wrong_current_password(self):
        self.register()
        self.login()
        settings_page = self.client.get("/settings")
        response = self.client.post(
            "/settings/profile",
            data={
                "_csrf_token": self.csrf_token(settings_page),
                "name": "Should Not Save",
                "email": "changed@example.com",
                "current_password": "wrong-password",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your current password is incorrect.", response.data)
        self.assertIn(b"value=\"Aline Mukamana\"", response.data)

    def test_registration_requires_csrf_valid_password_and_unique_email(self):
        response = self.client.post(
            "/register",
            data={
                "name": "Aline",
                "email": "buyer@example.com",
                "role": "buyer",
                "password": "secure-password-123",
                "confirm_password": "secure-password-123",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.register().status_code, 200)
        duplicate = self.register(email="BUYER@example.com")
        self.assertEqual(duplicate.status_code, 409)

        page = self.client.get("/register")
        invalid = self.client.post(
            "/register",
            data={
                "_csrf_token": self.csrf_token(page),
                "name": "Aline",
                "email": "short@example.com",
                "role": "buyer",
                "password": "short",
                "confirm_password": "short",
            },
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertIn(b"between 10 and 128", invalid.data.lower())

        page = self.client.get("/register")
        invalid_email = self.client.post(
            "/register",
            data={
                "_csrf_token": self.csrf_token(page),
                "name": "Aline",
                "email": "not-an-email",
                "role": "buyer",
                "password": "secure-password-123",
                "confirm_password": "secure-password-123",
            },
        )
        self.assertEqual(invalid_email.status_code, 400)

    def test_login_rejects_bad_credentials_and_logout_clears_session(self):
        self.register()
        page = self.client.get("/login")
        response = self.client.post(
            "/login",
            data={
                "_csrf_token": self.csrf_token(page),
                "email": "buyer@example.com",
                "password": "incorrect-password",
            },
        )
        self.assertEqual(response.status_code, 401)

        self.login()
        page = self.client.get("/account")
        self.assertIn("no-store", page.headers["Cache-Control"])
        logout_response = self.client.post(
            "/logout",
            data={"_csrf_token": self.csrf_token(page)},
        )
        self.assertEqual(logout_response.status_code, 302)
        self.assertIn("no-store", logout_response.headers["Cache-Control"])
        back_response = self.client.get("/account")
        self.assertEqual(back_response.status_code, 302)
        self.assertIn("/login", back_response.headers["Location"])
        self.assertIn("no-store", back_response.headers["Cache-Control"])

    def test_authenticated_marketplace_response_is_not_cached(self):
        self.register()
        self.login()
        response = self.client.get("/")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertIn("Cookie", response.headers["Vary"])

    def test_buyer_places_order_and_sees_persistent_order_history(self):
        self.register()
        self.login()
        page = self.client.get("/")
        token = self.csrf_token(page)
        response = self.client.post(
            "/orders",
            data={"_csrf_token": token, "product_id": "PRD-001", "quantity": "3"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Order ORD-0001 confirmed", response.data)
        self.assertIn(b"Irish potatoes", response.data)
        self.assertEqual(self.client.get("/api/produce/PRD-001").json["stock"], 1197)

    def test_orders_and_stock_persist_when_app_restarts(self):
        response = self.client.post(
            "/api/orders",
            headers=self.auth,
            json={"product_id": "PRD-001", "quantity": 4},
        )
        self.assertEqual(response.status_code, 201)
        restarted_app = create_app(
            {
                "TESTING": True,
                "AGRI_API_KEY": API_KEY,
                "SECRET_KEY": "test-session-secret",
                "DATABASE": self.database,
            }
        )
        restarted_client = restarted_app.test_client()
        self.assertEqual(restarted_client.get("/api/produce/PRD-001").json["stock"], 1196)
        orders = restarted_client.get("/api/orders", headers=self.auth).json
        self.assertEqual(orders["count"], 1)
        self.assertEqual(orders["orders"][0]["id"], "ORD-0001")

    def test_farmer_can_publish_and_update_only_owned_listings(self):
        self.register(email="farmer@example.com", role="farmer")
        self.login(email="farmer@example.com")
        response = self.client.get("/farmer/inventory")
        self.assertEqual(response.status_code, 200)
        token = self.csrf_token(response)
        response = self.client.post(
            "/farmer/products/new",
            data={
                "_csrf_token": token,
                "name": "Purple yams",
                "cooperative": "Aline's Farm",
                "unit": "kg",
                "price_rwf": "500",
                "stock": "80",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Purple yams", response.data)
        with closing(sqlite3.connect(self.database)) as db:
            product_id = db.execute(
                "SELECT id FROM products WHERE name = ?", ("Purple yams",)
            ).fetchone()[0]
        response = self.client.post(
            f"/farmer/products/{product_id}",
            data={
                "_csrf_token": self.csrf_token(self.client.get("/farmer/inventory")),
                "price_rwf": "600",
                "stock": "75",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        product = self.client.get(f"/api/produce/{product_id}").json
        self.assertEqual((product["price_rwf"], product["stock"]), (600, 75))

    def test_buyer_cannot_access_farmer_tools(self):
        self.register()
        self.login()
        self.assertEqual(self.client.get("/farmer/inventory").status_code, 403)

    def test_produce_api_and_cooperative_filter(self):
        all_products = self.client.get("/api/produce")
        self.assertEqual(all_products.json["count"], 20)
        response = self.client.get("/api/produce?cooperative=huye")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["count"], 2)
        self.assertEqual(
            {item["id"] for item in response.json["items"]},
            {"PRD-002", "PRD-011"},
        )
        self.assertNotIn("seller_id", response.json["items"][0])

    def test_single_produce_and_missing_item(self):
        self.assertEqual(self.client.get("/api/produce/PRD-001").status_code, 200)
        self.assertEqual(self.client.get("/api/produce/missing").status_code, 404)

    def test_order_requires_a_valid_api_key(self):
        response = self.client.post(
            "/api/orders",
            json={"product_id": "PRD-001", "quantity": 3},
        )
        self.assertEqual(response.status_code, 401)

    def test_api_order_confirms_and_decrements_stock(self):
        response = self.client.post(
            "/api/orders",
            headers=self.auth,
            json={"product_id": "PRD-001", "quantity": 3},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["order"]["id"], "ORD-0001")
        self.assertEqual(response.json["order"]["total_rwf"], 1350)
        self.assertEqual(self.client.get("/api/produce/PRD-001").json["stock"], 1197)

    def test_order_rejects_invalid_quantity(self):
        for quantity in (0, -1, True, 1.5, "2"):
            with self.subTest(quantity=quantity):
                response = self.client.post(
                    "/api/orders",
                    headers=self.auth,
                    json={"product_id": "PRD-001", "quantity": quantity},
                )
                self.assertEqual(response.status_code, 400)

    def test_order_rejects_stock_overrun_without_changing_stock(self):
        response = self.client.post(
            "/api/orders",
            headers=self.auth,
            json={"product_id": "PRD-003", "quantity": 86},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.get("/api/produce/PRD-003").json["stock"], 85)

    def test_orders_are_protected_and_listed_in_legacy_shape(self):
        self.assertEqual(self.client.get("/api/orders").status_code, 401)
        self.client.post(
            "/api/orders",
            headers=self.auth,
            json={"product_id": "PRD-002", "quantity": 2},
        )
        response = self.client.get("/api/orders", headers=self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["count"], 1)
        self.assertEqual(response.json["orders"][0]["id"], "ORD-0001")

    def test_instance_information_is_reported(self):
        response = self.client.get("/api/info")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["instance"], "test-pod")
        self.assertEqual(response.json["node"], "test-node")

    def test_startup_fails_without_required_secrets(self):
        with self.assertRaisesRegex(RuntimeError, "AGRI_API_KEY must be configured"):
            create_app(
                {
                    "AGRI_API_KEY": "",
                    "SECRET_KEY": "test-session-secret",
                    "DATABASE": self.database,
                }
            )
        with self.assertRaisesRegex(RuntimeError, "AGRI_SESSION_SECRET must be configured"):
            create_app({"AGRI_API_KEY": API_KEY, "SECRET_KEY": "", "DATABASE": self.database})


if __name__ == "__main__":
    unittest.main(verbosity=2)
