"""Make consistent copies of SQLite databases that may be in use.

Usage: databases.py <config> <output folder>. Config lines: `<copy name> <path relative to home>`.
"""
import os
import sqlite3
import sys

config, output = sys.argv[1:3]
os.makedirs(output, mode=0o700, exist_ok=True)
for line in open(config):
	line = line.strip()
	if not line or line.startswith("#"):
		continue
	name, source = line.split(None, 1)
	source = os.path.join(os.path.expanduser("~"), source)
	if not os.path.exists(source):
		print(f"skipped, not found: {source}", file=sys.stderr)
		continue
	partial = os.path.join(output, name + ".tmp")
	if os.path.exists(partial):
		os.remove(partial)
	live = sqlite3.connect(f"file:{source}?mode=ro", uri=True, timeout=60)
	copy = sqlite3.connect(partial)
	live.backup(copy)
	copy.close()
	live.close()
	os.replace(partial, os.path.join(output, name))
