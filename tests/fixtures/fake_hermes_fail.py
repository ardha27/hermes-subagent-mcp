#!/usr/bin/env python3
"""Fake hermes: writes to stderr and exits non-zero."""
import sys

print("boom: provider unavailable", file=sys.stderr)
sys.exit(2)
