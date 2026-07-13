import unittest

import receipts


class ToIntTest(unittest.TestCase):
    def test_plain_int(self):
        self.assertEqual(receipts.to_int(21000, "gasUsed"), 21000)

    def test_decimal_string(self):
        self.assertEqual(receipts.to_int("40000", "gasUsed"), 40000)

    def test_hex_string(self):
        self.assertEqual(receipts.to_int("0x5208", "gasUsed"), 21000)

    def test_bool_is_rejected(self):
        with self.assertRaises(receipts.ReceiptError):
            receipts.to_int(True, "status")

    def test_garbage_is_rejected(self):
        with self.assertRaises(receipts.ReceiptError):
            receipts.to_int("12z", "status")


class NormalizeTest(unittest.TestCase):
    def test_hex_fields(self):
        record = receipts.normalize(
            {
                "transactionHash": "0xabc",
                "status": "0x1",
                "gasUsed": "0x5208",
                "blockNumber": "0x10",
                "logs": [{"index": 0}, {"index": 1}],
            },
            0,
        )
        self.assertTrue(record["ok"])
        self.assertEqual(record["gas_used"], 21000)
        self.assertEqual(record["log_count"], 2)
        self.assertEqual(record["block"], 16)

    def test_null_logs_count_as_zero(self):
        record = receipts.normalize({"transactionHash": "0x1", "logs": None}, 0)
        self.assertEqual(record["log_count"], 0)

    def test_missing_hash_is_rejected(self):
        with self.assertRaises(receipts.ReceiptError):
            receipts.normalize({"status": 1}, 3)

    def test_logs_must_be_a_list(self):
        with self.assertRaises(receipts.ReceiptError):
            receipts.normalize({"transactionHash": "0x1", "logs": "nope"}, 0)


class PayloadTest(unittest.TestCase):
    def test_bare_list(self):
        records = receipts.parse_payload([{"transactionHash": "0x1"}])
        self.assertEqual(len(records), 1)

    def test_object_wrapper(self):
        records = receipts.parse_payload({"receipts": [{"transactionHash": "0x1"}]})
        self.assertEqual(records[0]["hash"], "0x1")

    def test_object_needs_key(self):
        with self.assertRaises(receipts.ReceiptError):
            receipts.parse_payload({"items": []})

    def test_scalar_payload_rejected(self):
        with self.assertRaises(receipts.ReceiptError):
            receipts.parse_payload("[]")


class SelectTotalsTest(unittest.TestCase):
    def setUp(self):
        self.records = receipts.parse_payload(
            [
                {"transactionHash": "0x1", "status": "0x1", "gasUsed": 100, "logs": [{}]},
                {"transactionHash": "0x2", "status": "0x0", "gasUsed": 900, "logs": []},
            ]
        )

    def test_failed_only(self):
        kept = receipts.select(self.records, failed_only=True)
        self.assertEqual([record["hash"] for record in kept], ["0x2"])

    def test_select_keeps_order(self):
        kept = receipts.select(self.records)
        self.assertEqual(len(kept), 2)

    def test_totals(self):
        summary = receipts.totals(self.records)
        self.assertEqual(summary["receipts"], 2)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["gas_used"], 1000)
        self.assertEqual(summary["logs"], 1)

    def test_table_has_header(self):
        table = receipts.format_table(self.records)
        self.assertTrue(table.startswith("HASH"))
        self.assertIn("failed", table)


if __name__ == "__main__":
    unittest.main()
