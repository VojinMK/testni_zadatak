import unittest
from decimal import Decimal

from ai_service import Analysis, LineItem
from loader import Claim, find_duplicates
from policy import evaluate


def check(lines, *, claimed=None, time="", duplicates=None, **options):
    total = sum(Decimal(str(price)) for _, price, _, _ in lines)
    text = f"Time: {time}\n" + "\n".join(
        f"Item 1 {price:.2f} {price:.2f}" for _, price, _, _ in lines
    )
    claim = Claim("1", "Work expense", total if claimed is None else Decimal(claimed), total, text)
    items = [LineItem(name=cat, category=cat, nights=n, alcohol=a) for cat, _, n, a in lines]
    fields = dict(purpose="business", transport="none", client_meal=False, client_name="", evidence="Test")
    ai = Analysis(items=items, **(fields | options))
    return evaluate(claim, ai, duplicates or [])[:2]


class TestPolicy(unittest.TestCase):
    def test_meal_limits(self):
        self.assertEqual(check([("meal", 30, 0, False)])[1], "APPROVED")
        self.assertEqual(check([("meal", 31, 0, False)])[1], "REJECTED")
        meal = [("meal", 80, 0, False)]
        self.assertEqual(check(meal, client_meal=True, client_name="ABC")[1], "APPROVED")
        self.assertEqual(check(meal, client_meal=True)[1], "REJECTED")

    def test_alcohol(self):
        self.assertEqual(check([("meal", 10, 0, True)])[1], "REJECTED")

    def test_transport(self):
        ride = [("transport", 12, 0, False)]
        self.assertEqual(check(ride, transport="public", claimed="30")[1], "REJECTED")
        self.assertEqual(check(ride, transport="taxi", time="14:20")[1], "APPROVED")
        self.assertEqual(check(ride, transport="taxi", time="02:15")[1], "MANUAL_REVIEW")
        self.assertEqual(check(ride, transport="taxi", purpose="personal")[1], "REJECTED")

    def test_room_rate(self):
        self.assertEqual(check([("accommodation", 240, 2, False)])[1], "APPROVED")
        self.assertEqual(check([("accommodation", 300, 2, False)])[1], "REJECTED")

    def test_mixed_receipt(self):
        lines = [
            ("accommodation", 110, 1, False),
            ("meal", 20, 0, False),
            ("transport", 10, 0, False)
        ]
        self.assertEqual(check(lines), ("accommodation", "APPROVED"))

    def test_category_aggregation(self):
        lines = [
            ("software", 90, 0, False),
            ("equipment", 60, 0, False),
            ("equipment", 50, 0, False)
        ]
        self.assertEqual(check(lines), ("equipment", "APPROVED"))

    def test_purchase_limit_and_credit(self):
        self.assertEqual(check([("services", 200, 0, False)])[1], "APPROVED")
        self.assertEqual(check([("services", 201, 0, False)])[1], "MANUAL_REVIEW")
        self.assertEqual(check([("software", -12, 0, False)])[1], "MANUAL_REVIEW")

    def test_duplicate_pair(self):
        claims = [
            Claim(i, "Lunch", Decimal("10"), Decimal("10"), "Same receipt")
            for i in ("1", "2")
        ]
        self.assertEqual(find_duplicates(claims), {"1": ["2"], "2": ["1"]})
        self.assertEqual(check([("meal", 10, 0, False)], duplicates=["2"])[1], "MANUAL_REVIEW")