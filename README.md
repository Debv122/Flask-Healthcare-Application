# Healthcare Spending Survey

A Flask web app that collects a household's age, gender, total income, and
spending across five categories (utilities, entertainment, school fees,
shopping, healthcare), stores each response in MongoDB, exports the data to
CSV, and analyzes it in a Jupyter notebook to produce two charts used in the
accompanying client presentation.

## Architecture

```
Browser  --(POST /submit)-->  Flask (app.py)  --(User model)-->  MongoDB
                                                                     |
                                                              export_csv.py
                                                                     |
                                                          data/survey_data.csv
                                                                     |
                                                       notebook/analysis.ipynb
                                                              /          \
                                                       charts/*.png   presentation/*.pptx
```

- **app.py** – Flask routes: `/` (form), `/submit` (validate + insert), `/thanks`, `/health` (load-balancer health check).
- **models/user.py** – the `User` dataclass. Validates and normalizes a response (age, gender, total income, the 5 expense amounts), computes `total_expenses` and `savings`, and converts to/from MongoDB documents and CSV rows. `User.rows_from_docs()` is the loop that turns MongoDB documents into CSV rows.
- **db.py** – MongoDB connection helper, configured entirely through environment variables. Set `MONGO_MOCK=1` to swap in an in-memory `mongomock` client when a real MongoDB server isn't available (local testing, CI).
- **export_csv.py** – reads every document out of MongoDB, rebuilds each as a `User`, and writes `data/survey_data.csv`.
- **seed_data.py** – generates synthetic survey responses (through the same `User` model and `db.py` connection the app uses) so there's data to demo and analyze without manually submitting the form 200 times.
- **notebook/analysis.ipynb** – loads the CSV and produces two charts: ages with the highest income, and gender distribution across the five spending categories.
- **presentation/Healthcare_Spending_Insights.pptx** – the client-facing deck built from those two charts.
- **templates/**, **static/** – the survey form's HTML and CSS.
- **tests/** – pytest suite for the `User` model and the Flask routes.

## Local setup

Requires Python 3.11+.

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env              # then edit .env if needed
```

`requirements.txt` is production-only (what ships in the Docker image).
`requirements-dev.txt` adds Jupyter and pytest for local work — install both
locally, but only the first is installed in the deployed container.

## MongoDB setup

Two options, controlled by environment variables in `.env`:

**Option A — real MongoDB.** Install MongoDB locally or use a hosted
instance (e.g. MongoDB Atlas free tier), then set:

```
MONGO_URI=mongodb://localhost:27017
MONGO_DB=healthcare_survey
MONGO_MOCK=0
```

**Option B — no MongoDB install required.** Set `MONGO_MOCK=1` to use an
in-memory `mongomock` client instead. Good for a quick local run or grading
without standing up a database, but data does not persist between runs.

## Running the app

```bash
python app.py
```

Opens on `http://localhost:5000` (port comes from `PORT` in `.env`, default
`5000`). Fill out the form — age, gender, total income, then check any of
the 5 expense categories and enter an amount for each one checked — and
submit. Each submission is inserted into the `survey_responses` collection.

## Seeding demo data

To populate MongoDB with synthetic responses instead of submitting the form
manually:

```bash
python seed_data.py --count 200 --seed 42
```

## Exporting to CSV

The `User` class loops through every MongoDB document and writes it out as a
flat CSV row:

```bash
python export_csv.py --out data/survey_data.csv
```

## Running the analysis notebook

```bash
jupyter notebook notebook/analysis.ipynb
```

or to regenerate it (and the chart PNGs in `charts/`) headlessly:

```bash
jupyter nbconvert --to notebook --execute --inplace notebook/analysis.ipynb
```

The notebook loads `data/survey_data.csv` and produces:

1. `charts/01_ages_highest_income.png` — ages with the highest income.
2. `charts/02_gender_spending_by_category.png` — gender distribution across the 5 spending categories.

## Client presentation

`presentation/Healthcare_Spending_Insights.pptx` is the ready-to-present
deck built from the two charts above. Open it directly in PowerPoint or
Google Slides. `presentation/build_deck2.js` is the PptxGenJS script that
generated it, kept as the source of truth if the deck needs to be rebuilt
after the charts change (`cd presentation && npm install && node
build_deck2.js`).

## Tests

```bash
pytest
```

Runs against `mongomock` automatically (see `tests/`), so no real MongoDB
connection is required.

## Running with Docker

```bash
docker compose up --build
```

Starts the Flask app on `http://localhost:5000` alongside a MongoDB
container, using the `Dockerfile` and `docker-compose.yml` in this repo.

## AWS deployment (Elastic Beanstalk, Docker platform)

This repo ships deployment-ready as a Docker image with an Elastic
Beanstalk configuration; deploying requires an AWS account and the EB CLI.

1. **Install the EB CLI** (requires Python 3.8+):

   ```bash
   pip install awsebcli --upgrade --user
   ```

   ([AWS EB CLI setup docs](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/eb-cli3.html))

2. **Provide a real MongoDB instance.** Elastic Beanstalk runs the
   container only — point it at a managed database such as MongoDB Atlas.
   Note its connection string for the next step.

3. **Initialize the EB application** from the project root:

   ```bash
   eb init -p docker healthcare-spending-survey --region us-east-1
   ```

4. **Create the environment and set the database environment variables:**

   ```bash
   eb create healthcare-survey-env \
     --envvars MONGO_URI="<your MongoDB Atlas URI>",MONGO_DB="healthcare_survey",FLASK_SECRET_KEY="<random-secret>"
   ```

   Elastic Beanstalk's Docker platform routes traffic to container port
   `5000` by default, which is why the `Dockerfile`, `docker-compose.yml`,
   and `app.py` all default to `5000` — no extra port configuration is
   needed. `.ebextensions/healthcheck.config` points EB's health check at
   `/health` instead of `/`.

5. **Deploy / open / tear down:**

   ```bash
   eb deploy      # push a new build of the current Dockerfile
   eb open        # open the running environment in a browser
   eb logs        # view application logs if something looks wrong
   eb terminate   # tear the environment down when finished
   ```

## Project structure

```
flask_healthcare_app/
├── app.py                      # Flask routes
├── db.py                       # MongoDB connection helper
├── export_csv.py                # MongoDB -> CSV export script
├── seed_data.py                  # synthetic demo data generator
├── models/
│   └── user.py                  # User dataclass (validation, CSV/Mongo conversion)
├── templates/
│   ├── index.html               # survey form
│   └── thanks.html
├── static/
│   └── style.css
├── tests/
│   ├── test_user.py
│   └── test_app.py
├── data/
│   └── survey_data.csv          # exported survey data
├── charts/
│   ├── 01_ages_highest_income.png
│   └── 02_gender_spending_by_category.png
├── notebook/
│   └── analysis.ipynb           # loads CSV, produces the 2 charts
├── presentation/
│   ├── Healthcare_Spending_Insights.pptx
│   └── build_deck2.js           # PptxGenJS script that generates the deck
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .ebextensions/
│   └── healthcheck.config       # Elastic Beanstalk health-check config
├── .env.example
├── requirements.txt              # production dependencies
└── requirements-dev.txt          # + notebook/test dependencies
```
