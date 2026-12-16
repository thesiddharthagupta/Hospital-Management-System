"""
tests/test_app.py - Full-stack smoke & CMS CRUD tests for the Hospital Management System.
"""
import unittest

import database as db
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
        for protected in ("/", "/admin"):
            res = self.client.get(protected, follow_redirects=False)
            self.assertEqual(res.status_code, 302)
            self.assertIn("/login", res.headers.get("Location", ""))

    def test_admin_login_and_all_routes(self):
        login_res = self.client.post(
            "/login",
            data={"username": "admin", "password": "admin123"},
            follow_redirects=True,
        )
        self.assertEqual(login_res.status_code, 200)

        for route in ("/", "/admin", "/patients", "/doctors", "/departments", "/appointments", "/bills", "/reports"):
            r = self.client.get(route)
            self.assertEqual(r.status_code, 200, f"Route {route} failed")

    def test_cms_crud_and_live_index_update(self):
        self.client.post("/login", data={"username": "admin", "password": "admin123"})

        # Create a dynamic public CMS item
        add_res = self.client.post(
            "/admin/cms/add",
            data={
                "title": "24/7 Trauma Care",
                "subtitle": "Emergency",
                "description": "Immediate emergency response unit.",
                "icon": "bi-hospital",
                "sort_order": "1",
                "is_active": "1",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_res.status_code, 200)

        # Verify live update on public /index
        pub = self.client.get("/index")
        self.assertIn(b"24/7 Trauma Care", pub.data)

        # Update the item
        with app.app_context():
            row = db.query_one("SELECT item_id FROM cms_items WHERE title = %s", ("24/7 Trauma Care",))
            self.assertIsNotNone(row)
            item_id = row["item_id"]

        edit_res = self.client.post(
            f"/admin/cms/{item_id}/edit",
            data={
                "title": "24/7 Emergency ICU",
                "subtitle": "Critical Care",
                "description": "Updated emergency ICU unit.",
                "icon": "bi-heart-pulse-fill",
                "sort_order": "1",
                "is_active": "1",
            },
            follow_redirects=True,
        )
        self.assertEqual(edit_res.status_code, 200)
        pub2 = self.client.get("/index")
        self.assertIn(b"24/7 Emergency ICU", pub2.data)

        # Delete the item and verify removal from /index
        del_res = self.client.post(f"/admin/cms/{item_id}/delete", follow_redirects=True)
        self.assertEqual(del_res.status_code, 200)
        pub3 = self.client.get("/index")
        self.assertNotIn(b"24/7 Emergency ICU", pub3.data)


if __name__ == "__main__":
    unittest.main()
