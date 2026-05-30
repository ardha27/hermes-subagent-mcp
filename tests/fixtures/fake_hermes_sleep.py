#!/usr/bin/env python3
"""Fake hermes: hangs longer than any test timeout, to exercise timeout handling."""
import time

time.sleep(30)
print("done")
