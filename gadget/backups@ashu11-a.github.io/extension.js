import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const STATE = GLib.build_filenamev([GLib.get_user_state_dir(), 'backups', 'status.json']);
const LIVE = GLib.build_filenamev([GLib.get_user_runtime_dir(), 'backups.json']);
const LIVE_STALE = 15;
const LATE_HOURS = 48;

const VIEWS = {
	ok: ['Concluído', 'backups-ok', 'emblem-ok-symbolic'],
	partial: ['Concluído, com arquivos não lidos', 'backups-warning', 'dialog-warning-symbolic'],
	late: ['Atrasado', 'backups-warning', 'dialog-warning-symbolic'],
	failed: ['Falhou', 'backups-error', 'dialog-error-symbolic'],
	interrupted: ['Interrompido antes de terminar', 'backups-error', 'dialog-error-symbolic'],
	running: ['Em andamento', '', 'emblem-synchronizing-symbolic'],
	none: ['Nenhum backup registrado', 'backups-warning', 'dialog-warning-symbolic'],
};

function read(path) {
	return new Promise(resolve => {
		Gio.File.new_for_path(path).load_contents_async(null, (file, result) => {
			try {
				const [, bytes] = file.load_contents_finish(result);
				resolve(JSON.parse(new TextDecoder().decode(bytes)));
			} catch {
				resolve(null);
			}
		});
	});
}

function modified(path) {
	return new Promise(resolve => {
		Gio.File.new_for_path(path).query_info_async('time::modified', Gio.FileQueryInfoFlags.NONE,
			GLib.PRIORITY_DEFAULT, null, (file, result) => {
				try {
					resolve(file.query_info_finish(result).get_attribute_uint64('time::modified'));
				} catch {
					resolve(0);
				}
			});
	});
}

const now = () => Date.now() / 1000;
const size = bytes => bytes ? `${(bytes / 1024 ** 3).toFixed(1).replace('.', ',')} GB` : '—';
const speed = bytes => `${Math.round(bytes * 8 / 1e6)} Mbit/s`;

function moment(seconds) {
	if (!seconds)
		return 'Nunca';
	const date = GLib.DateTime.new_from_unix_local(seconds);
	const today = GLib.DateTime.new_now_local();
	const day = value => value.format('%F');
	if (day(date) === day(today))
		return `Hoje, ${date.format('%H:%M')}`;
	if (day(date) === day(today.add_days(-1)))
		return `Ontem, ${date.format('%H:%M')}`;
	return date.format('%d/%m/%Y, %H:%M');
}

const Indicator = GObject.registerClass(
class Indicator extends PanelMenu.Button {
	_init() {
		super._init(0.5, 'Backups');
		const box = new St.BoxLayout({style_class: 'backups-panel'});
		this._icon = new St.Icon({icon_name: 'drive-harddisk-symbolic', style_class: 'system-status-icon'});
		this._label = new St.Label({y_align: Clutter.ActorAlign.CENTER, visible: false});
		box.add_child(this._icon);
		box.add_child(this._label);
		this.add_child(box);

		this._state = this._row('Estado');
		this._message = new PopupMenu.PopupMenuItem('', {reactive: false});
		this._message.label.add_style_class_name('backups-message');
		this._message.label.clutter_text.line_wrap = true;
		this.menu.addMenuItem(this._message);
		this._last = this._row('Último backup');
		this._size = this._row('Tamanho no Drive');
		this._source = this._row('Dados protegidos');
		this._speed = this._row('Velocidade média');
		this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
		this._run = this.menu.addAction('Fazer backup agora', () => {
			Gio.Subprocess.new(['systemctl', '--user', 'start', '--no-block', 'backups.service'], Gio.SubprocessFlags.NONE);
		});
		this.menu.connect('open-state-changed', (_menu, open) => open && this._refresh());

		this._monitor = Gio.File.new_for_path(STATE).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, null);
		this._monitor.connect('changed', () => this._refresh());
		this._refresh();
	}

	_row(title) {
		const item = new PopupMenu.PopupBaseMenuItem({reactive: false, style_class: 'backups-row'});
		const value = new St.Label({style_class: 'backups-value', x_expand: true, x_align: Clutter.ActorAlign.END});
		item.add_child(new St.Label({text: title}));
		item.add_child(value);
		this.menu.addMenuItem(item);
		return value;
	}

	async _refresh() {
		const [data, live, updated] = await Promise.all([read(STATE), read(LIVE), modified(LIVE)]);
		if (this._destroyed)
			return;
		let state = data?.state ?? 'none';
		if (state === 'running' && (!live || now() - updated > LIVE_STALE))
			state = 'interrupted';
		if (state === 'ok' && now() - data.last_success > LATE_HOURS * 3600)
			state = 'late';
		this._show(state, data ?? {}, live ?? {});

		if (this._timer)
			GLib.source_remove(this._timer);
		this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_LOW, state === 'running' ? 2 : 60, () => {
			this._timer = 0;
			this._refresh();
			return GLib.SOURCE_REMOVE;
		});
	}

	_show(state, data, live) {
		const [text, style, icon] = VIEWS[state];
		const running = state === 'running';
		const healthy = state === 'ok';
		this._icon.icon_name = healthy ? 'drive-harddisk-symbolic' : icon;
		this._icon.style_class = `system-status-icon ${healthy ? '' : style}`;
		this._label.visible = running;
		this._label.text = speed(live.speed ?? 0);

		this._state.text = text;
		this._state.style_class = `backups-value ${style}`;
		this._message.visible = state === 'failed' && !!data.message;
		this._message.label.text = data.message ?? '';
		this._last.text = moment(data.last_success);
		this._size.text = size(data.size);
		this._source.text = size(data.source_size);
		const average = running && live.seconds ? live.sent / live.seconds : data.speed;
		this._speed.text = average ? speed(average) : 'Ainda não medida';
		this._run.setSensitive(!running);
	}

	destroy() {
		this._destroyed = true;
		this._monitor.cancel();
		if (this._timer)
			GLib.source_remove(this._timer);
		super.destroy();
	}
});

export default class BackupsExtension extends Extension {
	enable() {
		this._indicator = new Indicator();
		Main.panel.addToStatusArea(this.uuid, this._indicator);
	}

	disable() {
		this._indicator.destroy();
		this._indicator = null;
	}
}
