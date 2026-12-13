import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class ApplicationStartupTests(unittest.TestCase):
    def test_app_starts_without_api_key(self):
        app_path = Path(__file__).with_name("app.py")
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
            app = AppTest.from_file(str(app_path)).run()

        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
