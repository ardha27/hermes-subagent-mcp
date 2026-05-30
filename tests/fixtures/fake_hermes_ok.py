#!/usr/bin/env python3
"""Fake hermes: echoes the -z prompt and the flags it received, exit 0."""
import sys

args = sys.argv[1:]
prompt = ""
if "-z" in args:
    i = args.index("-z")
    if i + 1 < len(args):
        prompt = args[i + 1]
# Emit prompt plus a marker for any pass-through flags we want to assert on.
print("ANSWER: " + prompt)
if "--worktree" in args:
    print("FLAG: worktree")
if "-m" in args:
    print("FLAG: model=" + args[args.index("-m") + 1])
