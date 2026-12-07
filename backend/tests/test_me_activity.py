import unittest
from unittest.mock import patch

from app.routers.me import my_activity


class MyActivityTests(unittest.TestCase):
    @patch("app.routers.me.q")
    @patch("app.routers.me.conn")
    def test_activity_is_scoped_to_signed_in_user(self, conn, query):
        connection = object()
        conn.return_value.__enter__.return_value = connection
        query.return_value = [{"id": 4}]

        result = my_activity(user={"id": 23}, limit=8)

        self.assertEqual(result, [{"id": 4}])
        _connection, sql, params = query.call_args.args
        self.assertIn("WHERE e.user_id = %s", sql)
        self.assertEqual(params[0], 23)
        self.assertEqual(params[2], 8)


if __name__ == "__main__":
    unittest.main()
