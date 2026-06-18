"""
Generates a realistic batch of synthetic survey responses and inserts
them into MongoDB through the exact same `User` model and `db.py`
connection the Flask app uses, so the seeded data exercises the real
storage path rather than bypassing it.

This stands in for real participants filling out the web form -
useful for demos, testing, and giving the analysis notebook enough
rows to produce meaningful charts.

Usage:
    python seed_data.py --count 200
"""
import argparse
import random
import sys

from db import get_collection
from models.user import EXPENSE_CATEGORIES, User

GENDERS = ["Male", "Female", "Other"]
GENDER_WEIGHTS = [0.48, 0.48, 0.04]


def _random_income(age: int) -> float:
    """Income rises through the career, peaks around age 50, then eases off
    toward retirement - a bell-shaped curve rather than a straight line."""
    peak_age = 50
    spread = 16
    peak_income = 95000
    floor_income = 14000

    bell = 2.71828 ** (-((age - peak_age) ** 2) / (2 * spread ** 2))
    base = floor_income + (peak_income - floor_income) * bell
    noise = random.gauss(0, 6000)
    income = base + noise
    return max(8000.0, round(income, 2))


def _random_expenses(age: int, income: float) -> dict:
    """Expense amounts loosely correlated with age and income, plus noise."""
    spending_power = income * random.uniform(0.35, 0.75)

    weights = {
        "utilities": random.uniform(0.12, 0.20),
        "entertainment": random.uniform(0.05, 0.18) * (1.3 if age < 35 else 0.7),
        "school_fees": random.uniform(0.0, 0.30) if 25 <= age <= 50 else random.uniform(0.0, 0.05),
        "shopping": random.uniform(0.08, 0.22),
        "healthcare": random.uniform(0.05, 0.15) * (1.0 + max(0, age - 40) * 0.02),
    }
    total_weight = sum(weights.values()) or 1.0

    expenses = {}
    for category in EXPENSE_CATEGORIES:
        share = weights[category] / total_weight
        amount = spending_power * share * random.uniform(0.7, 1.3)
        # ~15% chance a respondent reports no spend in a given category
        # (mirrors an unchecked checkbox on the real form).
        if random.random() < 0.15:
            amount = 0.0
        expenses[category] = round(max(0.0, amount), 2)

    return expenses


def generate_user() -> User:
    age = random.randint(18, 75)
    gender = random.choices(GENDERS, weights=GENDER_WEIGHTS, k=1)[0]
    income = _random_income(age)
    expenses = _random_expenses(age, income)
    return User(age=age, gender=gender, total_income=income, expenses=expenses)


def seed(count: int, seed_value: int = None) -> int:
    if seed_value is not None:
        random.seed(seed_value)

    collection = get_collection()
    documents = [generate_user().to_dict() for _ in range(count)]
    if documents:
        collection.insert_many(documents)
    return len(documents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=200, help="Number of synthetic responses to insert")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()

    