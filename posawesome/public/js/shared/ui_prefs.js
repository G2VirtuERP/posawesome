// My Settings (Menu > My Settings): each user's screen preferences and own
// keyboard shortcuts, kept on the server (user default "posa_ui", api/ui_prefs.py)
// and on the till for offline starts. Defaults are the standard POS: nothing
// changes until a user picks something else.

import { reactive } from "vue";
import { serverCall } from "../offline/network";

const API = "posawesome.posawesome.api.ui_prefs.";

export const DEFAULT_PREFS = Object.freeze({
	navLabels: "both", // both | icon | text
	navStyle: "outlined", // outlined | tonal | text | elevated
	btnShape: "default", // default | rounded | pill | square
	btnCase: "default", // default (UPPERCASE) | normal
	btnShadow: "default", // default | flat | raised
	shortcuts: {},
});

export const PREF_CHOICES = {
	navLabels: [
		["both", "Icon and text"],
		["icon", "Icon only"],
		["text", "Text only"],
	],
	navStyle: [
		["outlined", "Outlined"],
		["tonal", "Filled"],
		["text", "Plain"],
		["elevated", "Raised"],
	],
	btnShape: [
		["default", "Standard"],
		["rounded", "Rounded"],
		["pill", "Pill"],
		["square", "Square"],
	],
	btnCase: [
		["default", "UPPERCASE"],
		["normal", "Normal case"],
	],
	btnShadow: [
		["default", "Standard"],
		["flat", "Flat"],
		["raised", "Raised"],
	],
};

// Built-in POS shortcuts. `key` is the key the POS listens to (what a user's
// own key is turned into); `also` are the other keys that keep working.
export const SHORTCUTS = [
	{ id: "search", label: "Focus on the search field", key: "Alt+F", also: ["F2", "Esc"] },
	{ id: "customer", label: "Focus on the customer field", key: "Alt+C", also: [] },
	{ id: "price_check", label: "Price check", key: "F1", also: [] },
	{ id: "edit_qty", label: "Edit quantity", key: "F2", also: [] },
	{ id: "payments", label: "Open payments", key: "Ctrl+S", also: ["F7"] },
	{ id: "submit_print", label: "Submit & Print (on the payment screen)", key: "F8", also: ["Ctrl+Enter"] },
	{ id: "submit", label: "Submit payment", key: "Ctrl+X", also: ["F6"] },
	{ id: "remove_first", label: "Remove the first item", key: "Ctrl+D", also: [] },
	{ id: "expand_first", label: "Open the first item", key: "Ctrl+Q", also: ["F6"] },
	{ id: "qty_up", label: "Increase quantity", key: "Ctrl++", also: [] },
	{ id: "qty_down", label: "Decrease quantity", key: "Ctrl+-", also: [] },
	{ id: "discount", label: "Focus on the discount field", key: "Ctrl+Z", also: [] },
	{ id: "hold", label: "Hold the invoice", key: "Ctrl+B", also: ["F9"] },
	{ id: "resume", label: "Resume a held invoice", key: "Alt+B", also: ["F10"] },
	{ id: "returns", label: "Return invoice", key: "Alt+R", also: ["F11"] },
	{ id: "cancel", label: "Cancel the current invoice", key: "Alt+V", also: [] },
	{ id: "hold_search", label: "Held invoices: focus on search", key: "Ctrl+H", also: [] },
];

// keys a browser keeps for itself (cannot be caught) or that would break typing
const BLOCKED = new Set(["Ctrl+W", "Ctrl+T", "Ctrl+N", "Ctrl+Shift+T", "Ctrl+Shift+N", "Ctrl+Shift+W", "F5", "Ctrl+R", "F12", "Ctrl+L"]);

export const uiState = reactive({ prefs: { ...DEFAULT_PREFS, shortcuts: {} }, saving: false });

const truthy = (v) => v === true || v === 1 || v === "1";

function cacheKey() {
	const user = (window.frappe && frappe.session && frappe.session.user) || "guest";
	return `posa_ui:${user}`;
}

export function normalize(prefs) {
	const p = { ...DEFAULT_PREFS, shortcuts: {} };
	const src = prefs && typeof prefs === "object" ? prefs : {};
	for (const key of Object.keys(PREF_CHOICES)) {
		if (PREF_CHOICES[key].some(([v]) => v === src[key])) p[key] = src[key];
	}
	const ids = new Set(SHORTCUTS.map((s) => s.id));
	for (const [id, combo] of Object.entries(src.shortcuts || {})) {
		if (ids.has(id) && typeof combo === "string" && combo) p.shortcuts[id] = combo;
	}
	return p;
}

// ---------------------------------------------------------------- key combos
export function comboFromEvent(e) {
	let key = e.key;
	if (!key || ["Control", "Alt", "Shift", "Meta", "AltGraph", "CapsLock"].includes(key)) return "";
	if (key === "Escape") key = "Esc";
	else if (key.length === 1) key = key.toUpperCase();
	const parts = [];
	if (e.ctrlKey || e.metaKey) parts.push("Ctrl");
	if (e.altKey) parts.push("Alt");
	if (e.shiftKey && key.length > 1) parts.push("Shift"); // Shift+letter is just a capital
	parts.push(key);
	return parts.join("+");
}

// "" when the combination can be used, else why not
export function comboProblem(combo) {
	if (!combo) return __("Press a key");
	if (BLOCKED.has(combo)) return __("{0} is kept by the browser", [combo]);
	const key = combo.split("+").pop() || "+";
	const hasMod = combo.startsWith("Ctrl+") || combo.startsWith("Alt+");
	const fkey = /^F([1-9]|1[0-2])$/.test(key);
	if (!hasMod && !fkey) return __("Use Ctrl or Alt with a key, or F1 to F12");
	if (["Enter", "Tab", "Backspace", "Delete", "Esc", " "].includes(key)) return __("{0} cannot be used", [combo]);
	if (!/^([A-Z0-9]|F([1-9]|1[0-2])|\+|-|=|,|\.|\/)$/.test(key)) return __("{0} cannot be used", [combo]);
	return "";
}

export function effectiveKey(id, prefs = uiState.prefs) {
	const def = SHORTCUTS.find((s) => s.id === id);
	return (prefs.shortcuts && prefs.shortcuts[id]) || (def && def.key) || "";
}

// Synthetic keydown for a built-in key, e.g. "Ctrl+S" -> { key: "s", ctrlKey: true }
function eventInit(combo) {
	const parts = combo.split("+");
	let key = parts.pop();
	if (key === "" && combo.endsWith("++")) key = "+";
	if (key === "Esc") key = "Escape";
	else if (key.length === 1) key = key.toLowerCase();
	return {
		key,
		ctrlKey: parts.includes("Ctrl"),
		altKey: parts.includes("Alt"),
		shiftKey: parts.includes("Shift"),
		metaKey: false,
		bubbles: true,
		cancelable: true,
	};
}

// ---------------------------------------------------------------- remap layer
let installed = false;
function onKeydown(e) {
	if (!e.isTrusted) return; // our own synthetic event
	const map = uiState.prefs.shortcuts || {};
	if (!Object.keys(map).length) return;
	const combo = comboFromEvent(e);
	if (!combo) return;
	for (const s of SHORTCUTS) {
		if (map[s.id] && map[s.id] === combo && combo !== s.key) {
			e.preventDefault();
			e.stopImmediatePropagation();
			const target = document.activeElement && document.activeElement !== document.body ? document.activeElement : document;
			target.dispatchEvent(new KeyboardEvent("keydown", eventInit(s.key)));
			return;
		}
	}
}

function installRemap() {
	if (installed || typeof window === "undefined") return;
	installed = true;
	window.addEventListener("keydown", onKeydown, true);
}

// ---------------------------------------------------------------- apply / load / save
const BODY_CLASSES = ["navLabels", "btnShape", "btnCase", "btnShadow"];

export function applyPrefs(prefs = uiState.prefs) {
	try {
		const cl = document.body.classList;
		for (const key of BODY_CLASSES) {
			for (const [v] of PREF_CHOICES[key]) cl.remove(`posa-${key}-${v}`);
			if (prefs[key] && prefs[key] !== DEFAULT_PREFS[key]) cl.add(`posa-${key}-${prefs[key]}`);
		}
	} catch (e) {
		// ignore
	}
	installRemap();
}

export function setPrefs(prefs) {
	uiState.prefs = normalize(prefs);
	applyPrefs();
}

export function loadPrefs() {
	let start = window.frappe && frappe.boot && frappe.boot.posa_ui;
	if (!start) {
		try {
			start = JSON.parse(window.localStorage.getItem(cacheKey()) || "null");
		} catch (e) {
			start = null;
		}
	}
	setPrefs(start || {});
	return uiState.prefs;
}

export async function savePrefs(prefs) {
	const clean = normalize(prefs);
	uiState.saving = true;
	try {
		const saved = await serverCall(API + "save_my_prefs", { prefs: JSON.stringify(clean) });
		setPrefs(saved || clean);
		try {
			window.localStorage.setItem(cacheKey(), JSON.stringify(uiState.prefs));
			if (window.frappe && frappe.boot) frappe.boot.posa_ui = uiState.prefs;
		} catch (e) {
			// ignore
		}
		return uiState.prefs;
	} finally {
		uiState.saving = false;
	}
}

// Brand on the POS top bar (POS G2Virtu Settings); standard RMS G2Virtu when empty.
export function brand() {
	const b = (window.frappe && frappe.boot && frappe.boot.posa_brand) || {};
	const hasName = !!(b.prefix || b.name);
	return {
		prefix: hasName ? b.prefix || "" : "RMS",
		name: hasName ? b.name || "" : "G2Virtu",
		logo: b.logo || "/assets/posawesome/js/rmsapp/components/pos/pos.png",
		logoWidth: Number(b.logo_width) || 32,
	};
}

export { truthy };
