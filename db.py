"""
MongoDB connection helper.

Reads configuration from environment variables so the exact same code
works locally, in automated tests, and in production on AWS:

    MONGO_URI   full MongoDB connection string
                (default: "mongodb://localhost:27017")
    MONGO_DB    database name (default: "healthcare_survey")
    MONGO_MOCK  if set to "1"/"true", use an in-memory mongomock client
                instead of a real MongoDB server. Handy for local
                development or CI when a real MongoDB instance isn't
                available. Every other module only ever talks to a
                pymongo-style Collection object, so swapping the backend
                here is invisible to the rest of the app.
"""
import os

DEFAULT_URI = "mongodb://localhost:27017"
DEFAULT_DB = "healthcare_survey"
COLLECTION_NAME = "survey_responses"

_client = None
_db = None


def _truthy(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def get_client():
    """Return a singleton Mongo client (real or mocked)."""
    global _client
    if _client is not None:
        return _client

    if _truthy(os.environ.get("MONGO_MOCK", "")):
        import mongomock
        _client = mongomock.MongoClient()
    else:
        from pymongo import MongoClient
        uri = os.environ.get("MONGO_URI", DEFAULT_URI)
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return _client


def get_db():
    """Return the application database."""
    global _db
    if _db is None:
        db_name = os.environ.get("MONGO_DB", DEFAULT_DB)
        _db = get_client()[db_name]
    return _db


def get_collection(name: str = COLLECTION_NAME):
    """Return the survey responses collection (or another named one)."""
    return get_db()[name]


def reset_connection():
    """Drop the cached client/db. Mainly useful for test isolation."""
    global _client, _db
    _client = None
    _db = None
