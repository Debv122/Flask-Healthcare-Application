"""
Flask web application for the healthcare-spending survey.

Collects Age, Gender, Total Income and per-category expenses
(utilities, entertainment, school fees, shopping, healthcare) from a
simple web form and stores each submission as a document in MongoDB.
"""
import os

from flask import Flask, flash, redirect, render_template, request, url_for

from db import get_collection
from models.user import EXPENSE_CATEGORIES, User

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key-change-me")

GENDER_OPTIONS = ["Male", "Female", "Other"]


@app.route("/")
def index():
    return render_template("index.html", categories=EXPENSE_CATEGORIES, genders=GENDER_OPTIONS)


@app.route("/submit", methods=["POST"])
def submit():
    """Validate the submitted form, persist it to MongoDB, and redirect."""
    errors = []

    age_raw = request.form.get("age", "").strip()
    gender = request.form.get("gender", "").strip().title()
    income_raw = request.form.get("total_income", "").strip()

    if not age_raw.isdigit() or not (0 < int(age_raw) < 120):
        errors.append("Please enter a valid age between 1 and 119.")

    if gender not in GENDER_OPTIONS:
        errors.append("Please select a gender.")

    try:
        total_income = float(income_raw)
        if total_income < 0:
            raise ValueError
    except ValueError:
        errors.append("Please enter a valid, non-negative total income.")
        total_income = 0.0

    expenses = {}
    for category in EXPENSE_CATEGORIES:
        is_checked = request.form.get(f"expense_{category}_checked")
        amount_raw = (request.form.get(f"expense_{category}_amount", "0") or "0").strip()
        amount = 0.0
        if is_checked:
            try:
                amount = float(amount_raw)
                if amount < 0:
                    raise ValueError
            except ValueError:
                errors.append(f"Please enter a valid amount for {category.replace('_', ' ')}.")
        expenses[category] = amount

    if errors:
        for message in errors:
            flash(message, "error")
        return redirect(url_for("index"))

    user = User(age=int(age_raw), gender=gender, total_income=total_income, expenses=expenses)

    collection = get_collection()
    collection.insert_one(user.to_dict())

    return redirect(url_for("thanks"))


@app.route("/thanks")
def thanks():
    return render_template("thanks.html")


@app.route("/health")
def health():
    """Lightweight endpoint for AWS load balancer / Elastic Beanstalk health checks."""
    return {"status": "ok"}, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
