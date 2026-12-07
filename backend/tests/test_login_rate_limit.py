import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.routers import auth


class LoginRateLimitTests(unittest.TestCase):
    def setUp(self):
        auth._attempts.clear()

    @patch("app.routers.auth.jwt.encode", return_value="token")
    @patch("app.routers.auth.bcrypt.checkpw", return_value=True)
    @patch("app.routers.auth.q1")
    @patch("app.routers.auth.conn")
    @patch("app.routers.auth.time.time", return_value=1000)
    def test_successful_logins_from_shared_address_do_not_exhaust_limit(
        self, _now, connection, query, _check_password, _encode
    ):
        connection.return_value.__enter__.return_value = object()
        query.return_value = {
            "id": 1,
            "name": "Head of Department",
            "email": "hod@mmu.ac.ug",
            "role": "HOD",
            "active": 1,
            "password_hash": "hash",
        }
        request = SimpleNamespace(client=SimpleNamespace(host="192.168.1.10"))

        for _ in range(25):
            auth.login(auth.Login(email="hod@mmu.ac.ug", password="correct"), request)

        self.assertEqual(auth._attempts, {})


if __name__ == "__main__":
    unittest.main()
