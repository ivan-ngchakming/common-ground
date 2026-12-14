import os
import tempfile
import unittest


class StoreTestCase(unittest.TestCase):
    """Points COMMON_GROUND_HOME at a fresh temp dir for each test."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = self._tmp.name
        self._old = os.environ.get("COMMON_GROUND_HOME")
        os.environ["COMMON_GROUND_HOME"] = self.home

    def tearDown(self):
        if self._old is None:
            os.environ.pop("COMMON_GROUND_HOME", None)
        else:
            os.environ["COMMON_GROUND_HOME"] = self._old
        self._tmp.cleanup()
