import unittest
from datetime import date

from app.invoice import due_date


class DueDateAcceptance(unittest.TestCase):
    def test_mid_month(self):
        self.assertEqual(due_date(date(2027, 3, 10)), date(2027, 4, 9))

    def test_month_end(self):
        self.assertEqual(due_date(date(2027, 1, 31)), date(2027, 3, 2))

    def test_leap_day_in_term(self):
        self.assertEqual(due_date(date(2028, 2, 10)), date(2028, 3, 11))

    def test_issued_on_leap_day(self):
        self.assertEqual(due_date(date(2028, 2, 29)), date(2028, 3, 30))
