"""Read JSON transaction receipts and print gas used plus log counts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

STATUS_OK = 1

EXIT_OK = 0
EXIT_INPUT = 2


class ReceiptError(ValueError):
    """Raised when a receipt payload cannot be interpreted."""


def to_int(value, field):
    """Coerce decimal ints and 0x-prefixed strings into ints."""
    if isinstance(value, bool):
        raise ReceiptError(f"{field} must be numeric, got bool")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ReceiptError(f"{field} is empty")
        try:
            return int(text, 16) if text[:2].lower() == "0x" else int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f"{field} is not numeric: {value!r}") from exc
    raise ReceiptError(f"{field} has unsupported type {type(value).__name__}")


def normalize(raw, index):
    """Turn one raw receipt object into a flat record."""
    if not isinstance(raw, dict):
        raise ReceiptError(f"receipt #{index} is not an object")
    tx_hash = raw.get("transactionHash") or raw.get("hash")
    if not isinstance(tx_hash, str) or not tx_hash.strip():
        raise ReceiptError(f"receipt #{index} has no transactionHash")
    status = to_int(raw.get("status", STATUS_OK), "status")
    gas_used = to_int(raw.get("gasUsed", 0), "gasUsed")
    block = to_int(raw.get("blockNumber", 0), "blockNumber")
    logs = raw.get("logs", [])
    if logs is None:
        logs = []
    if not isinstance(logs, list):
        raise ReceiptError(f"logs of {tx_hash} must be a list")
    return {
        "hash": tx_hash.strip(),
        "status": status,
        "ok": status == STATUS_OK,
        "gas_used": gas_used,
        "block": block,
        "log_count": len(logs),
    }


def parse_payload(payload):
    """Accept a bare list or an object with a receipts key."""
    if isinstance(payload, dict):
        if "receipts" not in payload:
            raise ReceiptError("object payload needs a receipts key")
        payload = payload["receipts"]
    if not isinstance(payload, list):
        raise ReceiptError("payload must be a list of receipts")
    return [normalize(item, i) for i, item in enumerate(payload)]


def load_receipts(path):
    """Read and normalize receipts from a JSON file."""
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise ReceiptError(f"cannot read {target}: {exc}") from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReceiptError(f"{target} is not valid JSON: {exc}") from exc
    return parse_payload(payload)


def select(records, failed_only=False):
    """Filter records down to the reverted ones when asked."""
    if not failed_only:
        return list(records)
    return [record for record in records if not record["ok"]]


def totals(records):
    """Aggregate counts and gas across the selected records."""
    return {
        "receipts": len(records),
        "failed": sum(1 for record in records if not record["ok"]),
        "gas_used": sum(record["gas_used"] for record in records),
        "logs": sum(record["log_count"] for record in records),
    }


def format_table(records):
    """Render records as a fixed-width text table."""
    header = f"{'HASH':<18} {'STATUS':<7} {'GAS':>10} {'LOGS':>5} {'BLOCK':>8}"
    lines = [header, "-" * len(header)]
    for record in records:
        short = record["hash"][:16]
        state = "ok" if record["ok"] else "failed"
        lines.append(
            f"{short:<18} {state:<7} {record['gas_used']:>10} "
            f"{record['log_count']:>5} {record['block']:>8}"
        )
    return "\n".join(lines)


def format_json(records):
    """Render records and their totals as a JSON document."""
    body = {"receipts": records, "totals": totals(records)}
    return json.dumps(body, indent=2, sort_keys=True)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="receipt",
        description="Summarize gas used and log counts from transaction receipts.",
    )
    parser.add_argument("source", help="JSON file holding the receipts")
    parser.add_argument(
        "--failed-only",
        action="store_true",
        help="keep only reverted receipts",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="cap printed rows, 0 means all",
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        records = select(load_receipts(args.source), failed_only=args.failed_only)
    except ReceiptError as exc:
        print(f"receipt: {exc}", file=sys.stderr)
        return EXIT_INPUT
    if args.limit > 0:
        records = records[: args.limit]
    if args.json:
        print(format_json(records))
    else:
        print(format_table(records))
        summary = totals(records)
        print(
            f"\n{summary['receipts']} receipts, {summary['failed']} failed, "
            f"{summary['gas_used']} gas, {summary['logs']} logs"
        )
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
