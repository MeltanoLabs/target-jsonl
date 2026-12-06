import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class OutputPathTests(unittest.TestCase):
    def test_creates_destination_under_home(self):
        target = Path(__file__).resolve().parents[1] / "target_jsonl.py"
        messages = [
            {
                "type": "SCHEMA",
                "stream": "events",
                "schema": {"type": "object"},
                "key_properties": [],
            },
            {"type": "RECORD", "stream": "events", "record": {"id": 7}},
            {"type": "STATE", "value": {"last_id": 7}},
        ]

        with tempfile.TemporaryDirectory(dir=Path.home()) as home_dir:
            with tempfile.TemporaryDirectory() as working_dir:
                output = Path(home_dir) / "exports"
                config = Path(working_dir) / "config.json"
                settings = {
                    "destination_path": f"~/{output.relative_to(Path.home())}",
                    "do_timestamp_file": False,
                }
                config.write_text(json.dumps(settings), encoding="utf-8")

                result = subprocess.run(
                    [sys.executable, str(target), "-c", str(config)],
                    input="".join(json.dumps(message) + "\n" for message in messages),
                    text=True,
                    capture_output=True,
                    cwd=working_dir,
                )

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    json.loads((output / "events.jsonl").read_text(encoding="utf-8")),
                    {"id": 7},
                )
                self.assertEqual(json.loads(result.stdout), {"last_id": 7})
                self.assertFalse((Path(working_dir) / "~").exists())
