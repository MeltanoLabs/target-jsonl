"""CLI tests for the default JSONL destination."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestDefaultDestination(unittest.TestCase):
    def test_unset_destination_writes_to_working_directory(self):
        script = Path(__file__).resolve().parents[1] / "target_jsonl.py"
        messages = [
            {
                "type": "SCHEMA",
                "stream": "events",
                "schema": {"type": "object"},
                "key_properties": [],
            },
            {"type": "RECORD", "stream": "events", "record": {"id": 1}},
        ]
        for destination in ({}, {"destination_path": ""}, {"destination_path": None}):
            with self.subTest(destination=destination), tempfile.TemporaryDirectory() as tmp:
                config = Path(tmp) / "config.json"
                config.write_text(
                    json.dumps({"do_timestamp_file": False, **destination}),
                    encoding="utf-8",
                )
                result = subprocess.run(
                    [sys.executable, str(script), "--config", str(config)],
                    input="".join(json.dumps(message) + "\n" for message in messages),
                    text=True,
                    capture_output=True,
                    cwd=tmp,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                record = (Path(tmp) / "events.jsonl").read_text(encoding="utf-8")
                self.assertEqual(json.loads(record), {"id": 1})
