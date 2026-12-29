import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import database


class DemoDatabaseTestCase(unittest.TestCase):
    """Runs each test against a new temporary copy of the demo database."""

    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        path = Path(temp_dir.name) / "demo.db"
        database.initialise_database(path)

        patcher = patch.object(database, "DB_PATH", path)
        patcher.start()
        self.addCleanup(patcher.stop)
