"""Print the key and credential files to back up, separated by NUL.

Config lines: `path <p>` (always included), `scan <dir>` (searched by name),
`name <glob>` (file names to look for) and `skip <dir name>`. Paths are relative to home.
"""
import fnmatch
import os
import sys

HOME = os.path.expanduser("~")
MAX_SIZE = 5_000_000
SAMPLES = (".example", ".sample", ".exemple")

rules = {"path": [], "scan": [], "name": [], "skip": []}
with open(sys.argv[1]) as config:
	for line in config:
		line = line.strip()
		if line and not line.startswith("#"):
			kind, value = line.split(None, 1)
			rules[kind].append(value)

found = {p for p in (os.path.join(HOME, r) for r in rules["path"]) if os.path.lexists(p)}
for root in rules["scan"]:
	for folder, folders, files in os.walk(os.path.join(HOME, root)):
		folders[:] = [f for f in folders if f not in rules["skip"]]
		for name in files:
			path = os.path.join(folder, name)
			if name.endswith(SAMPLES) or not any(fnmatch.fnmatch(name, g) for g in rules["name"]):
				continue
			if os.path.isfile(path) and os.path.getsize(path) < MAX_SIZE:
				found.add(path)

sys.stdout.write("".join(path + "\0" for path in sorted(found)))
