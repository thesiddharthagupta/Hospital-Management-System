"""
tests/test_app.py - Basic smoke tests for the Hospital Management System.
"""
import unittest

from app import app


class HospitalAppTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_index_page_loads(self):
        res = self.client.get("/index")
        self.assertEqual(res.status_code, 200)

    def test_login_page_loads(self):
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 200)

    def test_unauthenticated_redirects_to_login(self):
        res = self.client.get("/", follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn("/login", res.headers.get("Location", ""))

    def test_authenticated_pages_load_on_clean_db(self):
        login_res = self.client.post(
            "/login",
            data={"username": "admin", "password": "admin123"},
            follow_redirects=True,
        )
        self.assertEqual(login_res.status_code, 200)

        for route in ("/", "/patients", "/doctors", "/departments", "/appointments", "/bills", "/reports"):
            res = self.client.get(route)
            self.assertEqual(res.status_code, 200, f"Route {route} failed")


if __name__ == "__main__":
    unittest.main()
