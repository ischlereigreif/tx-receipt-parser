# tx-receipt-parser

Read a pile of JSON transaction receipts, print gas used and log counts, and
flag the reverted ones. Stdlib only, no RPC calls, no network.

## Quick start

python -m receipts fixtures/receipts.json --failed-only

## Flags

| Flag | Default | What it does |
| --- | --- | --- |
| `source` | required | path to a JSON file with receipts |
| `--failed-only` | off | keep receipts whose status is not 1 |
| `--json` | off | print a JSON object instead of a table |
| `--limit N` | 0 | print at most N rows, 0 means everything |

Input can be a bare list or an object with a `receipts` key. `gasUsed`,
`blockNumber` and `status` accept decimal ints or `0x` hex strings.

## Sample input

```json
[
  {"transactionHash": "0xaaaa", "status": "0x1", "gasUsed": "0x5208", "blockNumber": "0x10", "logs": [{"index": 0}]},
  {"transactionHash": "0xbbbb", "status": "0x0", "gasUsed": 40000, "blockNumber": 17, "logs": []}
]
```

## Sample output

```
HASH               STATUS         GAS  LOGS    BLOCK
-----------------------------------------------------
0xbbbb             failed       40000     0       17

1 receipts, 1 failed, 40000 gas, 0 logs
```

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | receipts parsed and printed |
| 2 | file missing, unreadable, or not valid JSON |

## Tests

python -m unittest discover -s tests -t .

The fixture under `fixtures/` mixes hex and decimal fields on purpose, so the
parser and the CLI are both exercised by a single run.
