"""
Data processing step of the pipeline.

Loops through every document in the MongoDB `survey_responses`
collection, rebuilds each one as a `User` object, and writes the
results out to a flat CSV file that the Jupyter notebook loads for
analysis.

Usage:
    python export_csv.py [--out data/survey_data.csv]

Respects the same MONGO_URI / MONGO_DB / MONGO_MOCK environment
variables as the Flask app (see db.py).
"""
import argparse
import csv
import os
import sys

from db import get_collection
from models.user import CSV_FIELDNAMES, User


def export_to_csv(out_path: str) -> int:
    collection = get_collection()
    documents = list(collection.find())

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)

    with open(out_path, "w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        row_count = 0
        for doc in documents:
            user = User.from_mongo_doc(doc)
            writer.writerow(user.to_csv_row())
            row_count += 1

    return row_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default="data/survey_data.csv",
        help="Path to write the CSV file to (default: data/survey_data.csv)",
    )
    args = parser.parse_args()

    count = export_to_csv(args.out)
    print(f"Exported {count} survey responses to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
