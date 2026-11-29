// POS Themes (POS Profile > Screen and Search > Themes).
//
// load(profile) is called when the POS Profile is registered: with themes off
// it only makes sure the standard look is shown. With themes on it shows the
// user's theme at once from the copy kept on this till, then asks the server
// for the themes this user may choose and the saved choice. choose(name) saves
// the choice on the server (recorded in POS Theme Log). preview(theme) shows a
// theme without saving it; preview(null) goes back to the saved one.

import { reactive } from "vue";
import { getVuetify, POS_THEME, POS_DARK_THEME } from "./create_pos_app.js";
import { serverCall, NetworkError } from "../offline/network";

const API = "posawesome.posawesome.api.themes.";
const truthy = (v) => v === true || v === 1 || v === "1" || v === "true";

// DocType field -> Vuetify theme colour
export const COLOUR_MAP = {
	primary_color: "primary",
	secondary_color: "secondary",
	accent_color: "accent",
	success_color: "success",
	info_color: "info",
	warning_color: "warning",
	error_color: "error",
	background_color: "background",
	surface_color: "surface",
	panel_color: "posa-panel",
	total_color: "posa-total",
	navbar_color: "posa-navbar",
};

// the standard look, copied before anything changes it
const LIGHT_BASE = Object.freeze({ background: "#FFFFFF", surface: "#FFFFFF", ...POS_THEME.colors });
const DARK_BASE = Object.freeze({ ...POS_DARK_THEME.colors });

export const themeState = reactive({
	enabled: false,
	themes: [],
	current: null, // saved theme name (null: standard look / profile default)
	default: null,
	shown: null, // theme name on screen (differs from current while previewing)
	saving: false,
	profile: null,
});

function cacheKey(profileName) {
	const user = (window.frappe && frappe.session && frappe.session.user) || "guest";
	return `posa_themes:${user}:${profileName || ""}`;
}

function readCache(profileName) {
	try {
		return JSON.parse(window.localStorage.getItem(cacheKey(profileName)) || "null");
	} catch (e) {
		return null;
	}
}

function writeCache() {
	try {
		window.localStorage.setItem(
			cacheKey(themeState.profile),
			JSON.stringify({
				enabled: themeState.enabled,
				themes: themeState.themes,
				current: themeState.current,
				default: themeState.default,
			})
		);
	} catch (e) {
		// private mode / storage full: the theme loads from the server next time
	}
}

function deviceId() {
	try {
		return window.localStorage.getItem("posa_till_device") || null;
	} catch (e) {
		return null;
	}
}

// Vuetify colours for a theme row (null: the standard look).
export function themeColours(theme) {
	const dark = !!(theme && truthy(theme.is_dark));
	const colours = { ...(dark ? DARK_BASE : LIGHT_BASE) };
	if (theme) {
		for (const [field, key] of Object.entries(COLOUR_MAP)) {
			const v = theme[field];
			if (typeof v === "string" && /^#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?$/.test(v.trim())) colours[key] = v.trim();
		}
	}
	return { dark, colours };
}

// Put a theme on screen (null: the standard look).
export function applyTheme(theme) {
	const vuetify = getVuetify();
	const t = vuetify && vuetify.theme;
	if (!t || !t.themes || !t.themes.value) return;
	const { dark, colours } = themeColours(theme);
	const name = dark ? "dark" : "light";
	const target = t.themes.value[name];
	if (!target) return;
	Object.assign(target.colors, colours);
	// the other theme goes back to its base, so switching light <-> dark is clean
	const other = t.themes.value[dark ? "light" : "dark"];
	if (other) Object.assign(other.colors, dark ? LIGHT_BASE : DARK_BASE);
	if (typeof t.change === "function") t.change(name);
	else t.global.name.value = name;
	try {
		document.body.classList.toggle("posa-theme-dark", dark);
		// panels / top bar follow the theme (pos_theme.css); never for the standard look
		document.body.classList.toggle("posa-themed", !!theme && theme.name !== "Default");
	} catch (e) {
		// ignore
	}
	themeState.shown = theme ? theme.name : null;
}

function byName(name) {
	return (name && themeState.themes.find((t) => t.name === name)) || null;
}

function showSaved() {
	applyTheme(byName(themeState.current) || byName(themeState.default));
}

function setFrom(data) {
	themeState.enabled = !!(data && truthy(data.enabled));
	themeState.themes = (data && Array.isArray(data.themes) && data.themes) || [];
	themeState.default = (data && data.default) || null;
	themeState.current = (data && data.current) || null;
}

export async function load(profile) {
	const p = profile || {};
	themeState.profile = p.name || null;
	if (!truthy(p.posa_enable_themes)) {
		setFrom(null);
		// nothing to do for the standard look, unless a theme was on screen before
		if (themeState.shown) applyTheme(null);
		return themeState;
	}
	const cached = readCache(p.name);
	if (cached) {
		setFrom(cached);
		showSaved();
	}
	try {
		const data = await serverCall(API + "get_themes", { pos_profile: p.name });
		setFrom(data);
		writeCache();
		showSaved();
	} catch (e) {
		if (!(e instanceof NetworkError)) console.warn("[themes]", e);
		if (!cached && themeState.shown) applyTheme(null);
	}
	return themeState;
}

export function preview(theme) {
	if (theme) applyTheme(theme);
	else showSaved();
}

export async function choose(name) {
	const theme = byName(name);
	if (!theme) throw new Error(__("Theme {0} is not available", [name]));
	themeState.saving = true;
	try {
		await serverCall(API + "set_theme", { pos_profile: themeState.profile, theme: name, device_id: deviceId() });
		themeState.current = name;
		writeCache();
		applyTheme(theme);
	} finally {
		themeState.saving = false;
	}
}
