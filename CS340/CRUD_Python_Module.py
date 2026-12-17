"""Reusable authenticated CRUD operations for shelter records in MongoDB."""

from collections.abc import Mapping
import logging

from bson.errors import InvalidDocument
from pymongo import MongoClient
from pymongo.errors import PyMongoError


logger = logging.getLogger(__name__)


class AnimalShelter:
    """Connect to an authenticated MongoDB collection."""

    def __init__(
        self, username, password, *, host="localhost", port=27017,
        database="aac", collection="animals", auth_source="admin"
    ):
        self.client = MongoClient(
            host=host,
            port=port,
            username=username,
            password=password,
            authSource=auth_source,
            serverSelectionTimeoutMS=5000,
        )
        try:
            # PyMongo connects lazily, so surface connection errors here.
            self.client.admin.command("ping")
        except PyMongoError:
            self.client.close()
            raise
        self.database = self.client[database]
        self.collection = self.database[collection]

    def create(self, data):
        """Insert a nonempty document and return whether MongoDB acknowledged it."""
        if not isinstance(data, Mapping) or not data:
            return False

        try:
            # insert_one may add an _id, so pass a copy of the input.
            return self.collection.insert_one(dict(data)).acknowledged
        except (PyMongoError, InvalidDocument, TypeError, ValueError) as error:
            logger.warning("Could not insert document (%s)", type(error).__name__)
            return False

    def read(self, query):
        """Return all matching documents as a list, or [] if the query fails."""
        if not isinstance(query, Mapping):
            return []

        try:
            # Iterating the cursor can raise, so convert it inside the try block.
            with self.collection.find(dict(query)) as cursor:
                return list(cursor)
        except (PyMongoError, InvalidDocument, TypeError, ValueError) as error:
            logger.warning("Could not read documents (%s)", type(error).__name__)
            return []

    def close(self):
        """Close this instance's MongoDB connection."""
        self.client.close()

    def update(self, query, changes):
        """Update matches with MongoDB operators; return the modified count.

        An empty filter is rejected to prevent unintended collection-wide edits.
        Example: update({"animal_id": "TEST"}, {"$set": {"name": "Scout"}})
        """
        if not isinstance(query, Mapping) or not query:
            return 0
        if not isinstance(changes, Mapping) or not changes:
            return 0
        try:
            result = self.collection.update_many(dict(query), dict(changes))
            return result.modified_count
        except (PyMongoError, InvalidDocument, TypeError, ValueError) as error:
            logger.warning("Could not update documents (%s)", type(error).__name__)
            return 0

    def delete(self, query):
        """Delete matching documents and return the count; reject empty filters."""
        if not isinstance(query, Mapping) or not query:
            return 0
        try:
            return self.collection.delete_many(dict(query)).deleted_count
        except (PyMongoError, InvalidDocument, TypeError, ValueError) as error:
            logger.warning("Could not delete documents (%s)", type(error).__name__)
            return 0
