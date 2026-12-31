"""Exercise the actual startup boundary in a disposable process."""
import os
import subprocess
import sys
import unittest
from pathlib import Path


class DeploymentSettingsTests(unittest.TestCase):
    def start(self, environment):
        root = Path(__file__).resolve().parents[1]
        # Never inherit real deployment credentials. Isolate the checked-in
        # settings from developer .env files as well.
        script = """
from pathlib import Path
from unittest.mock import patch
original_exists = Path.exists
with patch.object(Path, 'exists', autospec=True,
                  side_effect=lambda path: False if path.name == '.env' else original_exists(path)):
    import knowledge_system.settings as settings
print(int(settings.DEBUG))
"""
        env = {
            "PATH": os.defpath,
            "PYTHONDONTWRITEBYTECODE": "1",
            **environment,
        }
        return subprocess.run(
            [sys.executable, "-c", script],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )

    def test_missing_or_insecure_production_key_fails_startup(self):
        for env in [
            {},
            {"DEBUG": "False", "SECRET_KEY": ""},
            {"DEBUG": "False", "SECRET_KEY": "change-me"},
            {"DEBUG": "False", "SECRET_KEY": "django-insecure-" + "abc123" * 10},
            {"DEBUG": "False", "SECRET_KEY": " " * 60},
            {"DEBUG": "False", "SECRET_KEY": "a" * 60},
        ]:
            with self.subTest(env=env):
                result = self.start(env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Production requires", result.stderr)

    def test_production_with_test_only_strong_key_and_explicit_development_start(self):
        key = "test-only-A1b2-C3d4-e5F6-G7h8-i9J0-kLmN-oPqR-sTuV-wXyZ"
        for db in ["", "sqlite:///:memory:", "sqlite:///relative/path.db"]:
            result = self.start({"SECRET_KEY": key, "DATABASE_URL": db})
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Production", result.stderr)
        result = self.start({"SECRET_KEY": key, "DATABASE_URL": "postgresql://db/notebook"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0")
        result = self.start({"DEBUG": "True"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "1")
