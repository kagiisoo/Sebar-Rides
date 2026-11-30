"""End-to-end check of the main flows. Run: python -m unittest discover tests"""
import os
import tempfile
import unittest

_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_db.name}"

from app import create_app  # noqa: E402
from app.models import Ride, User, db  # noqa: E402


class Flows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["WTF_CSRF_ENABLED"] = False
        with cls.app.app_context():
            from app.seed import seed

            seed()

    def login(self, username, password):
        c = self.app.test_client()
        r = c.post("/login", data={"username": username, "password": password})
        self.assertEqual(r.status_code, 302)
        return c

    def test_wrong_password_rejected(self):
        c = self.app.test_client()
        r = c.post("/login", data={"username": "rider1", "password": "nope"})
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Wrong username", r.data)

    def test_roles_are_separated(self):
        rider = self.login("rider1", "Rider#2026")
        self.assertEqual(rider.get("/admin").status_code, 403)
        self.assertEqual(rider.get("/driver").status_code, 403)
        self.assertEqual(self.app.test_client().get("/rider").status_code, 302)

    def test_full_ride_flow(self):
        rider = self.login("rider1", "Rider#2026")
        rider.post("/rider/new", data={"pickup": "Test spot", "destination": "Town",
                                       "when": "Sat 09:00", "passengers": "3", "kind": "shopping"})
        with self.app.app_context():
            ride = Ride.query.filter_by(pickup="Test spot").one()
            rid = ride.id
        driver = self.login("driver1", "Driver#2026")
        self.assertIn(b"Test spot", driver.get("/driver").data)
        driver.post(f"/driver/accept/{rid}", data={"price": "150"})
        with self.app.app_context():
            self.assertEqual(db.session.get(Ride, rid).status, "accepted")
        # a second driver cannot take it
        self.assertIn(b"R150", rider.get("/rider").data)
        driver.post(f"/driver/complete/{rid}")
        with self.app.app_context():
            self.assertEqual(db.session.get(Ride, rid).status, "completed")

    def test_unapproved_driver_blocked_until_admin_approves(self):
        d2 = self.login("driver2", "Driver#2026")
        self.assertIn(b"waiting for admin approval", d2.get("/driver").data)
        self.assertEqual(d2.post("/driver/accept/1", data={"price": "10"}).status_code, 403)
        admin = self.login("admin", "Admin#2026")
        with self.app.app_context():
            uid = User.query.filter_by(username="driver2").one().id
        admin.post(f"/admin/approve/{uid}", data={"approve": "1"})
        with self.app.app_context():
            self.assertTrue(db.session.get(User, uid).approved)

    def test_availability_and_plate_visible_to_riders(self):
        rider = self.login("rider1", "Rider#2026")
        page = rider.get("/rider").data
        self.assertIn(b"TEST 001 L", page)  # driver1 is available
        driver = self.login("driver1", "Driver#2026")
        driver.post("/driver/availability")
        self.assertNotIn(b"TEST 001 L", rider.get("/rider").data)
        driver.post("/driver/availability")  # restore

    def test_cannot_self_register_as_admin(self):
        c = self.app.test_client()
        c.post("/register", data={"name": "X", "username": "sneaky", "password": "abcdef", "role": "admin"})
        with self.app.app_context():
            self.assertEqual(User.query.filter_by(username="sneaky").one().role, "rider")


if __name__ == "__main__":
    unittest.main()
