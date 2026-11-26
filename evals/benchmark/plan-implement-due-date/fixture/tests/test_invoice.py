import unittest
from datetime import date

from app.invoice import due_date


class InvoiceTest(unittest.TestCase):
    def test_due_in_14_days(self):
        self.assertEqual(due_date(date(2027, 3, 1)), date(2027, 3, 15))
