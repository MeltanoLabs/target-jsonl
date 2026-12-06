"""CLI coverage for acknowledging completed Singer checkpoints."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import target_jsonl


class TestState(unittest.TestCase):
    def test_checkpoint_is_emitted_before_a_later_write_can_fail(self):
        schema = {
            "type": "SCHEMA",
            "stream": "customers",
            "key_properties": ["id"],
            "schema": {"type": "object", "properties": {"id": {"type": "integer"}}},
        }
        state = {"bookmarks": {"customers": {"id": 1}}}
        incoming = [
            schema,
            {"type": "RECORD", "stream": "customers", "record": {"id": 1}},
            {"type": "STATE", "value": state},
            {"type": "RECORD", "stream": "customers", "record": {"id": "bad"}},
            {"type": "STATE", "value": {"should_not_be_emitted": True}},
        ]

        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            config.write_text(json.dumps({"do_timestamp_file": False}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, target_jsonl.__file__, "--config", str(config)],
                input="".join(json.dumps(message) + "\n" for message in incoming),
                text=True,
                capture_output=True,
                cwd=tmp,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ValidationError", result.stderr)
            self.assertEqual(
                (Path(tmp) / "customers.jsonl").read_text(encoding="utf-8"),
                '{"id": 1}\n',
            )
            self.assertEqual([json.loads(line) for line in result.stdout.splitlines()], [state])

    def test_final_checkpoint_is_emitted_once(self):
        result = subprocess.run(
            [sys.executable, target_jsonl.__file__],
            input='{"type": "STATE", "value": {"cursor": 1}}\n'
            '{"type": "STATE", "value": {"cursor": 2}}\n',
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(
            [json.loads(line) for line in result.stdout.splitlines()],
            [{"cursor": 1}, {"cursor": 2}],
        )
