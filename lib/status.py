"""Record and show the state of the backup.

Usage: status.py start | meter <pid> | finish <ok|partial|failed> [message] | show

The result of the last run stays in ~/.local/state/backups/status.json. While a backup runs,
the current speed goes to $XDG_RUNTIME_DIR/backups.json, which is in memory and vanishes in a
crash: a "running" state without a fresh runtime file means the backup was interrupted.
"""
import json
import os
import re
import subprocess
import sys
import time

STATE = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "backups/status.json")
LIVE = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "backups.json")
INTERVAL = 1
STALE = 15
# Below these limits the traffic is only protocol chatter, too little to tell the speed.
ACTIVE_BYTES = 64 * 1024
MIN_BYTES = 1024 * 1024


def load(path):
	try:
		with open(path) as file:
			return json.load(file)
	except (OSError, ValueError):
		return {}


def save(path, data):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path + ".tmp", "w") as file:
		json.dump(data, file)
	os.replace(path + ".tmp", path)


def descends(pid, ancestor):
	while pid > 1:
		if pid == ancestor:
			return True
		try:
			with open(f"/proc/{pid}/stat") as file:
				pid = int(file.read().rsplit(")", 1)[1].split()[1])
		except (OSError, ValueError):
			return False
	return False


def sent_bytes(ancestor):
	"""Bytes sent by each TCP connection of the rclone processes under `ancestor`."""
	output = subprocess.run(["ss", "-tnpiOH"], capture_output=True, text=True).stdout
	sent = {}
	for line in output.splitlines():
		owner = re.search(r'"rclone",pid=(\d+)', line)
		amount = re.search(r"\bbytes_sent:(\d+)", line)
		if owner and amount and descends(int(owner[1]), ancestor):
			sent[tuple(line.split()[3:5])] = int(amount[1])
	return sent


def meter(ancestor):
	total = active = 0
	previous, before = {}, time.monotonic()
	while descends(ancestor, ancestor) and os.path.exists(f"/proc/{ancestor}"):
		time.sleep(INTERVAL)
		current, now = sent_bytes(ancestor), time.monotonic()
		delta = sum(max(0, amount - previous.get(key, 0)) for key, amount in current.items())
		if delta >= ACTIVE_BYTES:
			total += delta
			active += now - before
		save(LIVE, {"sent": total, "seconds": active, "speed": delta / (now - before)})
		previous, before = current, now


def query(*command):
	result = subprocess.run(command, capture_output=True, text=True, timeout=120)
	return json.loads(result.stdout) if result.returncode == 0 else {}


def finish(result, message):
	data, live = load(STATE), load(LIVE)
	data.update(state=result, message=message, finished=int(time.time()), sent=live.get("sent", 0))
	if live.get("sent", 0) >= MIN_BYTES:
		data["speed"] = live["sent"] / live["seconds"]
		data["speed_at"] = data["finished"]
	if result != "failed":
		data["last_success"] = data["finished"]
		try:
			remote = os.environ["RESTIC_REPOSITORY"].removeprefix("rclone:")
			data["size"] = query("rclone", "size", "--json", remote).get("bytes", data.get("size"))
			latest = query("restic", "stats", "latest", "--tag", "auto", "--json")
			data["source_size"] = latest.get("total_size", data.get("source_size"))
			data["files"] = latest.get("total_file_count", data.get("files"))
		except (KeyError, ValueError, subprocess.TimeoutExpired) as error:
			print(f"size not updated: {error}", file=sys.stderr)
	save(STATE, data)
	if os.path.exists(LIVE):
		os.remove(LIVE)


def show():
	data = load(STATE)
	if not data:
		print("Nenhum backup registrado ainda.")
		return
	state = data["state"]
	if state == "running" and not (os.path.exists(LIVE) and time.time() - os.path.getmtime(LIVE) < STALE):
		state = "interrupted"
	names = {"ok": "concluído", "partial": "concluído, mas alguns arquivos não foram lidos", "failed": "falhou", "running": "em andamento", "interrupted": "interrompido antes de terminar"}
	date = lambda key: time.strftime("%d/%m/%Y %H:%M", time.localtime(data[key])) if data.get(key) else "nunca"
	size = lambda key: f"{data[key] / 1024 ** 3:.1f} GB".replace(".", ",") if data.get(key) else "desconhecido"
	print(f"Estado:            {names[state]}")
	if data.get("message") and state == "failed":
		print(f"Motivo:            {data['message']}")
	print(f"Último backup:     {date('last_success')}")
	print(f"Tamanho no Drive:  {size('size')}")
	print(f"Dados protegidos:  {size('source_size')}")
	speed = f"{data['speed'] * 8 / 1e6:.0f} Mbit/s" if data.get("speed") else "ainda não medida"
	print(f"Velocidade média:  {speed}")


command = sys.argv[1]
if command == "start":
	save(STATE, {**load(STATE), "state": "running", "started": int(time.time()), "message": ""})
	save(LIVE, {"sent": 0, "seconds": 0, "speed": 0})
elif command == "meter":
	meter(int(sys.argv[2]))
elif command == "finish":
	finish(sys.argv[2], " ".join(sys.argv[3:]))
else:
	show()
