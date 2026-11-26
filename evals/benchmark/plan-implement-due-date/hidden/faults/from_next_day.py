from datetime import date, timedelta

PAYMENT_TERM_DAYS = 30


def due_date(issued: date) -> date:
    return issued + timedelta(days=1 + PAYMENT_TERM_DAYS)
