"""Extract labeled fields from the included fictional contract summaries."""

import argparse
import json
import re
from datetime import date
from pathlib import Path


def parse_value(field, raw):
    if not raw:
        raise ValueError("empty")
    if field == "payment_days":
        match = re.fullmatch(r"Net\s+([0-9]{1,3})", raw, re.IGNORECASE)
        if not match:
            raise ValueError("expected Net N")
        return int(match.group(1))
    if field.endswith("_date"):
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
            raise ValueError("expected YYYY-MM-DD")
        return date.fromisoformat(raw).isoformat()
    return raw


FIELDS = {
    "supplier": "supplier",
    "customer": "customer",
    "effective date": "effective_date",
    "renewal date": "renewal_date",
    "payment terms": "payment_days",
}


def extract(text):
    lines = text.splitlines()
    if not lines or lines[0] != "SYNTHETIC EXAMPLE":
        raise ValueError("Only fictional examples marked SYNTHETIC EXAMPLE are supported")
    values = dict.fromkeys(FIELDS.values())
    evidence = {key: [] for key in values}
    flags = []
    for index, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        name, sep, raw = line.partition(":")
        field = FIELDS.get(name.strip().casefold())
        if not sep or not field:
            flags.append(f"unrecognized line {index}")
            continue
        evidence[field].append(index)
        if len(evidence[field]) > 1:
            flags.append(f"duplicate {field}")
            values[field] = None
            continue
        try:
            values[field] = parse_value(field, raw.strip())
        except ValueError:
            flags.append(f"invalid {field}")
    for key, refs in evidence.items():
        if not refs:
            flags.append(f"missing {key}")
    start, renewal = values["effective_date"], values["renewal_date"]
    if start and renewal and start >= renewal:
        flags.append("renewal_date must follow effective_date")
        values["renewal_date"] = None
    return {"status": "review" if flags else "parsed", "fields": values,
            "line_numbers": evidence, "flags": flags}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", choices=("clean", "conflict"), default="clean", nargs="?")
    sample = parser.parse_args().sample
    source = Path(__file__).with_name(sample + ".txt")
    print(json.dumps(extract(source.read_text(encoding="utf-8")), indent=2))
