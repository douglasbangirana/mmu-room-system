import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.routers import auth


class ProfileTests(unittest.TestCase):
    @patch("app.routers.auth.q1")
    @patch("app.routers.auth.x")
    @patch("app.routers.auth.conn")
    def test_updates_only_the_signed_in_users_contact_info(self, connection, update, query):
        connection.return_value.__enter__.return_value = object()
        query.return_value = {
            "id": 7,
            "name": "Douglas Bangirana",
            "email": "douglas@example.com",
            "role": "LECTURER",
        }

        result = auth.update_profile(
            auth.ContactInfo(name="  Douglas Bangirana  ", email=" DOUGLAS@example.com "),
            {"id": 7},
        )

        update.assert_called_once_with(
            connection.return_value.__enter__.return_value,
            "UPDATE users SET name = %s, email = %s WHERE id = %s",
            ("Douglas Bangirana", "douglas@example.com", 7),
        )
        self.assertEqual(result["user"]["email"], "douglas@example.com")

    def test_rejects_blank_name(self):
        with self.assertRaises(HTTPException) as error:
            auth.update_profile(auth.ContactInfo(name=" ", email="not-an-email"), {"id": 7})

        self.assertEqual(error.exception.status_code, 400)

    def test_rejects_invalid_email(self):
        with self.assertRaises(HTTPException) as error:
            auth.update_profile(auth.ContactInfo(name="Douglas", email="not-an-email"), {"id": 7})

        self.assertEqual(error.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
