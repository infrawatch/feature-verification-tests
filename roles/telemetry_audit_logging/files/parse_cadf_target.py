#!/usr/bin/env python3
"""Extract target from a CADF audit log line.

Handles two log formats:
  - JSON (keystone): {"payload": {"typeURI": "...", "target": {...}}}
  - Python dict (other services):
    Context: {...}, Payload: {'typeURI': '...', 'target': {...}}

Outputs the target field as JSON to stdout.
Exit code 0 if target found, 1 otherwise.
"""

import ast
import json
import re
import sys


def extract_payload(line):
    """Try JSON first, fall back to Python dict format."""
    # Try parsing as JSON from the first {
    json_match = re.search(r'\{.*', line)
    if json_match:
        try:
            data = json.loads(json_match.group())
            return data.get("payload") or data
        except json.JSONDecodeError:
            pass

    # Extract the Payload: section and parse as Python dict
    payload_match = re.search(r"Payload:\s*(\{.*)", line)
    if payload_match:
        try:
            return ast.literal_eval(payload_match.group(1))
        except (ValueError, SyntaxError):
            pass

    return None


def main():
    line = sys.stdin.read().strip()
    if not line:
        print("ERROR: empty input", file=sys.stderr)
        sys.exit(1)

    payload = extract_payload(line)
    if not payload:
        print("ERROR: could not parse CADF event", file=sys.stderr)
        print("Line (first 500 chars): " + line[:500], file=sys.stderr)
        sys.exit(1)

    target = payload.get("target")
    print(json.dumps(target, default=str))

    if not target:
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
