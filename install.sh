#!/bin/bash
# Link the command, create missing config files, enable the daily timer and the GNOME gadget.
set -euo pipefail
here="$(dirname "$(readlink -f "$0")")"
conf="${XDG_CONFIG_HOME:-$HOME/.config}/backups"
units="$HOME/.config/systemd/user"
for tool in restic rclone python3 flock; do
	command -v "$tool" >/dev/null || { echo "Falta instalar: $tool" >&2; exit 1; }
done
umask 077
mkdir -p "$conf/dumps" "$units" "$HOME/.local/bin"
for file in include exclude keys databases; do
	[ -e "$conf/$file.txt" ] || sed "s|@HOME@|$HOME|g" "$here/examples/$file.txt" >"$conf/$file.txt"
done
if [ ! -e "$conf/password" ]; then
	head -c 32 /dev/urandom | base64 | tr -d '\n' >"$conf/password"
	echo "Senha criada em $conf/password. Guarde uma cópia fora deste computador."
fi
ln -sfn "$here/bin/backups" "$HOME/.local/bin/backups"
cp "$here"/systemd/backups.{service,timer} "$units/"
systemctl --user daemon-reload
if [ "${1:-}" = --no-timer ]; then
	echo "Instalado sem agendamento."
else
	systemctl --user enable --now backups.timer
fi

gadget="backups@ashu11-a.github.io"
if command -v gnome-shell >/dev/null; then
	extensions="$HOME/.local/share/gnome-shell/extensions"
	mkdir -p "$extensions"
	ln -sfn "$here/gadget/$gadget" "$extensions/$gadget"
	# `gnome-extensions enable` only knows extensions that existed at login, so edit the list directly.
	enabled="$(gsettings get org.gnome.shell enabled-extensions)"
	if [[ "$enabled" != *"'$gadget'"* ]]; then
		[[ "$enabled" == *"[]" ]] && enabled="['$gadget']" || enabled="${enabled%]}, '$gadget']"
		gsettings set org.gnome.shell enabled-extensions "$enabled"
		echo "Gadget instalado. Para ele aparecer, encerre a sessão e entre de novo (no X11: Alt+F2, r, Enter)."
	fi
fi
