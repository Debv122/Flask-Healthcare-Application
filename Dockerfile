FROM python:3.11-slim

WORKDIR /app

# requirements.txt holds production-only dependencies; dev/notebook/testing
# extras live in requirements-dev.txt and are never installed in the image.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py db.py ./
COPY models ./models
COPY templates ./templates
COPY static ./static

ENV PORT=5000
EXPOSE 5000

# Port 5000 matches Elastic Beanstalk's Docker platform default (see README).
# /health is used by the AWS load balancer / EB health check (see .ebextensions).
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "3", "app:app"]
