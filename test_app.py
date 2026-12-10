"""Tests using Flask's test client. Run:  python -m unittest -v"""
import os
import tempfile
import unittest

from app import create_app


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.db_file = tempfile.mktemp(suffix=".db")
        self.app = create_app({"TESTING": True, "DATABASE": self.db_file})
        self.client = self.app.test_client()

    def tearDown(self):
        if os.path.exists(self.db_file):
            os.remove(self.db_file)

    def register_and_login(self, name="alice", password="password123"):
        self.client.post("/register", data={"username": name, "password": password})
        return self.client.post("/login", data={"username": name, "password": password})

    def add_task(self, title="Essay", due="2030-01-01", priority="1", subject="English"):
        return self.client.post("/add", data={"title": title, "subject": subject,
                                              "due_date": due, "priority": priority}, follow_redirects=True)

    def test_must_log_in(self):
        self.assertIn("/login", self.client.get("/").headers["Location"])

    def test_register_validation(self):
        r = self.client.post("/register", data={"username": "ab", "password": "password123"})
        self.assertIn(b"3-20 letters", r.data)
        r = self.client.post("/register", data={"username": "alice", "password": "short"})
        self.assertIn(b"at least 8", r.data)

    def test_duplicate_username(self):
        self.register_and_login()
        self.client.get("/logout")
        r = self.client.post("/register", data={"username": "alice", "password": "password123"})
        self.assertIn(b"taken", r.data)

    def test_wrong_password(self):
        self.register_and_login()
        self.client.get("/logout")
        r = self.client.post("/login", data={"username": "alice", "password": "nope"})
        self.assertIn(b"Wrong username or password", r.data)

    def test_add_and_list(self):
        self.register_and_login()
        r = self.add_task("Lab report")
        self.assertIn(b"Lab report", r.data)

    def test_invalid_task_rejected(self):
        self.register_and_login()
        self.assertIn(b"valid due date", self.add_task(due="not-a-date").data)
        self.assertIn(b"Choose a subject", self.add_task(subject="Cooking").data)
        self.assertIn(b"Title must be", self.add_task(title="").data)

    def test_sorted_by_due_date(self):
        self.register_and_login()
        self.add_task("Later", due="2030-05-01")
        r = self.add_task("Sooner", due="2030-01-01")
        self.assertLess(r.data.index(b"Sooner"), r.data.index(b"Later"))

    def test_overdue_highlight(self):
        self.register_and_login()
        self.assertIn(b"overdue", self.add_task(due="2000-01-01").data)

    def test_toggle_edit_delete(self):
        self.register_and_login()
        self.add_task("Essay")
        self.assertIn(b'class="done"', self.client.post("/toggle/1", follow_redirects=True).data)
        r = self.client.post("/edit/1", data={"title": "Essay v2", "subject": "English",
                                              "due_date": "2030-01-02", "priority": "2"}, follow_redirects=True)
        self.assertIn(b"Essay v2", r.data)
        r = self.client.post("/delete/1", follow_redirects=True)
        self.assertNotIn(b"Essay v2", r.data)

    def test_cannot_touch_other_users_tasks(self):
        self.register_and_login("alice")
        self.add_task("Alice's secret")
        self.client.get("/logout")
        self.register_and_login("bob")
        self.assertNotIn(b"secret", self.client.get("/").data)
        self.assertEqual(self.client.post("/delete/1").status_code, 404)
        self.assertEqual(self.client.get("/edit/1").status_code, 404)

    def test_password_is_hashed(self):
        self.register_and_login()
        import sqlite3
        stored = sqlite3.connect(self.db_file).execute("SELECT password_hash FROM users").fetchone()[0]
        self.assertNotEqual(stored, "password123")


if __name__ == "__main__":
    unittest.main()
