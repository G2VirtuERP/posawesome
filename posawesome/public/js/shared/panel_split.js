// Adjustable POS panels (POS Profile > Screen and Search > Adjustable Panel Width).
//
// The items panel and the cart keep their normal 5 : 7 (or 6 : 6) Vuetify
// columns. When the switch is on, a handle between them lets the user drag the
// width, double-click it to reset, use the arrow keys, or swap the two sides.
// The choice is kept for each user on each till (browser local storage).
// Nothing changes when the switch is off or on small screens (stacked panels).

export const MIN_ITEMS = 30; // % of the row for the items panel
export const MAX_ITEMS = 60; // so the cart always keeps at least 40 %
const STEP = 2;
const truthy = (v) => v === true || v === 1 || v === "1" || v === "true";

export function clamp(pct) {
	const n = Number(pct);
	if (!isFinite(n)) return null;
	return Math.min(MAX_ITEMS, Math.max(MIN_ITEMS, n));
}

function storageKey(profileName) {
	const user = (window.frappe && frappe.session && frappe.session.user) || "guest";
	return `posa_split:${user}:${profileName || ""}`;
}

function read(key) {
	try {
		const v = JSON.parse(window.localStorage.getItem(key) || "null");
		return v && typeof v === "object" ? v : null;
	} catch (e) {
		return null;
	}
}

function write(key, value) {
	try {
		window.localStorage.setItem(key, JSON.stringify(value));
	} catch (e) {
		// private mode or full storage: the width just isn't remembered
	}
}

// Reactive state for Pos.vue: data() { return { split: newSplitState() } }
export function newSplitState() {
	return { on: false, wide: true, pct: 41.6667, def: 41.6667, swapped: false, dragging: false, key: "" };
}

// Called when the POS Profile is loaded.
export function configure(state, profile) {
	const p = profile || {};
	state.on = truthy(p.posa_resizable_panels);
	state.def = truthy(p.posa_items_group_filter_on_right_side) ? 50 : (5 / 12) * 100;
	state.key = storageKey(p.name);
	const saved = state.on ? read(state.key) : null;
	state.pct = (saved && clamp(saved.pct)) || state.def;
	state.swapped = !!(saved && saved.swapped);
	return state;
}

export function save(state) {
	if (state.on && state.key) write(state.key, { pct: Math.round(state.pct * 100) / 100, swapped: state.swapped });
}

export function active(state) {
	return !!(state.on && state.wide);
}

// Inline styles that override the Vuetify column classes.
export function itemsStyle(state) {
	if (!active(state)) return {};
	const s = { flex: `0 0 ${state.pct}%`, maxWidth: `${state.pct}%` };
	if (state.swapped) Object.assign(s, { order: 2, paddingRight: "12px" });
	return s;
}

export function cartStyle(state) {
	if (!active(state)) return {};
	const w = 100 - state.pct;
	const s = { flex: `0 0 ${w}%`, maxWidth: `${w}%` };
	if (state.swapped) Object.assign(s, { order: 1, paddingRight: "0px" });
	return s;
}

// The handle sits on the border between the panels (logical inline start, so
// it also works for right-to-left languages).
export function handleStyle(state) {
	const at = state.swapped ? 100 - state.pct : state.pct;
	return { insetInlineStart: `calc(${at}% - 6px)` };
}

// Width of the items panel (in %) for a pointer at clientX over the row.
export function pctFromPointer(state, rect, clientX, rtl) {
	if (!rect || !rect.width) return state.pct;
	let f = (clientX - rect.left) / rect.width; // from the left edge
	if (rtl) f = 1 - f; // from the inline start
	let pct = f * 100;
	if (state.swapped) pct = 100 - pct; // the items panel is at the end
	return clamp(pct);
}

export function startDrag(state, event) {
	const handle = event.currentTarget;
	const row = handle && handle.parentElement;
	if (!row || (event.button !== undefined && event.button !== 0)) return;
	const rtl = getComputedStyle(row).direction === "rtl";
	state.dragging = true;
	document.body.classList.add("posa-split-dragging");
	try {
		handle.setPointerCapture(event.pointerId);
	} catch (e) {
		// ignore
	}
	const move = (e) => {
		const pct = pctFromPointer(state, row.getBoundingClientRect(), e.clientX, rtl);
		if (pct !== null) state.pct = pct;
	};
	const end = () => {
		state.dragging = false;
		document.body.classList.remove("posa-split-dragging");
		handle.removeEventListener("pointermove", move);
		handle.removeEventListener("pointerup", end);
		handle.removeEventListener("pointercancel", end);
		save(state);
		window.dispatchEvent(new Event("resize")); // let tables / virtual lists re-measure
	};
	handle.addEventListener("pointermove", move);
	handle.addEventListener("pointerup", end);
	handle.addEventListener("pointercancel", end);
	event.preventDefault();
}

export function key(state, event) {
	const rtl = getComputedStyle(event.currentTarget.parentElement || document.body).direction === "rtl";
	let d = 0;
	if (event.key === "ArrowLeft") d = -STEP;
	else if (event.key === "ArrowRight") d = STEP;
	else if (event.key === "Home") return reset(state);
	else return;
	if (rtl) d = -d;
	if (state.swapped) d = -d;
	state.pct = clamp(state.pct + d);
	save(state);
	event.preventDefault();
}

export function reset(state) {
	state.pct = state.def;
	save(state);
	window.dispatchEvent(new Event("resize"));
}

export function swap(state) {
	state.swapped = !state.swapped;
	save(state);
	window.dispatchEvent(new Event("resize"));
}

// Track whether the screen is wide enough for side-by-side panels (Vuetify sm).
export function watchWidth(state) {
	if (!window.matchMedia) return () => {};
	const mq = window.matchMedia("(min-width: 600px)");
	const set = () => (state.wide = mq.matches);
	set();
	if (mq.addEventListener) mq.addEventListener("change", set);
	else if (mq.addListener) mq.addListener(set);
	return () => {
		if (mq.removeEventListener) mq.removeEventListener("change", set);
		else if (mq.removeListener) mq.removeListener(set);
	};
}
