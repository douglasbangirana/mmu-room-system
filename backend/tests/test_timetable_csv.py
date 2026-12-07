import unittest
from unittest.mock import patch

from app.services.timetable import parse_csv, validate_rows


CSV = """lecturer_email,room_code,date,start,end,course
douglas@mmu.ac.ug,RB4,2026-11-09,10:00,13:00,BSAF 2105/ BBA 2104/ BBMT2106/ BSE 4104
kulzdouglas@gmail.com,RA3-1,2026-11-10,8:00,12:00,BSE 4101
douglasbangirana19@gmail.com,RA3-1,2026-11-11,8:00,11:00,BSE 4103
benard@mmu.ac.ug,RA3-1,2026-11-12,8:00,11:00,BSE 4105
bangiranadouglas@mmu.ac.ug,RB7-1,2026-11-13,10:00,13:00,BSE 4102
"""


class TimetableCsvTests(unittest.TestCase):
    def test_uploaded_format_parses_and_validates(self):
        rows = parse_csv(CSV)
        users = [
            {"id": 1, "email": "douglas@mmu.ac.ug"},
            {"id": 2, "email": "kulzdouglas@gmail.com"},
            {"id": 3, "email": "douglasbangirana19@gmail.com"},
            {"id": 4, "email": "benard@mmu.ac.ug"},
            {"id": 5, "email": "bangiranadouglas@mmu.ac.ug"},
        ]
        rooms = [
            {"id": 10, "code": "RB4"},
            {"id": 11, "code": "RA3-1"},
            {"id": 12, "code": "RB7-1"},
        ]
        with patch("app.services.timetable.q", side_effect=[users, rooms, []]):
            valid, invalid = validate_rows(None, rows)

        self.assertEqual(len(valid), 5)
        self.assertEqual(invalid, [])
        self.assertEqual(valid[1]["start_time"], "08:00:00")
        self.assertEqual(valid[0]["course_label"], "BSAF 2105/ BBA 2104/ BBMT2106/ BSE 4104")

    def test_semicolon_export_and_spaced_headers(self):
        rows = parse_csv(
            "Lecturer Email;Room Code;Lecture Date;Start Time;End Time;Course Name\n"
            "douglas@mmu.ac.ug;RB4;2026-11-09;8:00;13:00;BSAF 2105\n"
        )
        self.assertEqual(rows, [{
            "lecturer_email": "douglas@mmu.ac.ug",
            "room_code": "RB4",
            "date": "2026-11-09",
            "start": "8:00",
            "end": "13:00",
            "course": "BSAF 2105",
        }])


if __name__ == "__main__":
    unittest.main()
