import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import receipts

SAMPLE = [
    {
        "transactionHash": "0x" + "aa" * 4,
        "status": "0x1",
        "gasUsed": "0x5208",
        "blockNumber": "0x2",
        "logs": [{"index": 0}],
    },
    {
        "transactionHash": "0x" + "bb" * 4,
        "status": "0x0",
        "gasUsed": 40000,
        "blockNumber": 3,
        "logs": [],
    },
]


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "receipts.json"
        self.path.write_text(json.dumps(SAMPLE), encoding="utf-8")

    def run_cli(self, *argv):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = receipts.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_table_lists_both_receipts(self):
        code, out, _ = self.run_cli(str(self.path))
        self.assertEqual(code, 0)
        self.assertIn("failed", out)
        self.assertIn("61000 gas", out)

    def test_failed_only_filters(self):
        code, out, _ = self.run_cli(str(self.path), "--failed-only")
        self.assertEqual(code, 0)
        self.assertIn("1 receipts", out)
        self.assertNotIn("ok", out.splitlines()[2])

    def test_json_mode(self):
        code, out, _ = self.run_cli(str(self.path), "--json")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["totals"]["receipts"], 2)
        self.assertEqual(payload["totals"]["failed"], 1)

    def test_missing_file_exits_two(self):
        code, _, err = self.run_cli(str(Path(self.tmp.name) / "nope.json"))
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err)


if __name__ == "__main__":
    unittest.main()
