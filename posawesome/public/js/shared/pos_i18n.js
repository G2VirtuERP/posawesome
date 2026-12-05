// POS display language (My Settings > Language; api/pos_lang.py).
//
// English is the standard and nothing changes for it. With another language the
// POS texts (everything the screens pass through __() or frappe._()) are looked
// up in that language's texts: the file that comes with the app
// (/assets/posawesome/i18n/<code>.json) with the rows of its POS Language laid
// over it. The texts are kept on the till, so the POS also starts offline in
// the chosen language. Changing the language reloads the POS once.
// Only the POS screens are translated; the rest of the desk keeps its language.

import { serverCall } from "../offline/network";

const API = "posawesome.posawesome.api.pos_lang.";
const POS_PAGE = /\/(rmsapp|waiterapp)(\/|$)/;

export const i18nState = { info: null, dict: null, installed: false };

function user() {
	return (window.frappe && frappe.session && frappe.session.user) || "guest";
}

function appVersion() {
	try {
		return String((frappe.boot.versions && frappe.boot.versions.posawesome) || "");
	} catch (e) {
		return "";
	}
}

function packKey(code) {
	return `posa_i18n:${code}`;
}

function readPack(code) {
	try {
		return JSON.parse(window.localStorage.getItem(packKey(code)) || "null");
	} catch (e) {
		return null;
	}
}

function writePack(code, pack) {
	try {
		window.localStorage.setItem(packKey(code), JSON.stringify(pack));
	} catch (e) {
		// storage full: the texts load again next time
	}
}

function packStamp(info) {
	return `${info.version || ""}|${appVersion()}`;
}

function onPosPage() {
	try {
		return POS_PAGE.test(window.location.pathname);
	} catch (e) {
		return false;
	}
}

export function translate(text) {
	const d = i18nState.dict;
	if (!d || typeof text !== "string") return text;
	const t = d[text];
	return typeof t === "string" && t ? t : text;
}

function wrap(orig) {
	if (!orig || orig.__posa_i18n) return orig;
	const fn = function (text, replace, context) {
		if (i18nState.dict && onPosPage()) text = translate(text);
		return orig.call(this, text, replace, context);
	};
	fn.__posa_i18n = true;
	fn.__posa_orig = orig;
	return fn;
}

function installWrapper() {
	if (i18nState.installed || typeof window === "undefined") return;
	i18nState.installed = true;
	if (typeof window.__ === "function") window.__ = wrap(window.__);
	if (window.frappe && typeof frappe._ === "function") frappe._ = wrap(frappe._);
}

// Called before the POS app is made (create_pos_app.getVuetify): the language
// of the user from the boot, its texts from the copy kept on the till.
export function bootstrap() {
	const info = (window.frappe && frappe.boot && frappe.boot.posa_language) || null;
	if (!info || !info.code || info.code === "en") return null;
	i18nState.info = info;
	const pack = readPack(info.code);
	if (pack && pack.dict) {
		i18nState.dict = pack.dict;
		installWrapper();
		if (pack.stamp !== packStamp(info)) {
			// texts changed on the server (new build or new rows): fetch them for the next start
			fetchPack(info).catch(() => {});
		}
	} else {
		// first time on this till: fetch, then reload once to show the language
		fetchPack(info)
			.then(() => {
				try {
					if (window.sessionStorage.getItem("posa_i18n_reload") !== info.code) {
						window.sessionStorage.setItem("posa_i18n_reload", info.code);
						window.location.reload();
					}
				} catch (e) {
					// ignore
				}
			})
			.catch(() => {});
	}
	return info;
}

export async function fetchPack(info) {
	let dict = {};
	if (info.has_file !== false) {
		const r = await fetch(`/assets/posawesome/i18n/${encodeURIComponent(info.code)}.json?v=${encodeURIComponent(appVersion())}`, {
			credentials: "same-origin",
		});
		if (r.ok) dict = await r.json();
	}
	try {
		const own = await serverCall(API + "get_overrides", { language: info.name });
		if (own && typeof own === "object") Object.assign(dict, own);
	} catch (e) {
		// offline: the file's texts only
	}
	writePack(info.code, { stamp: packStamp(info), dict });
	return dict;
}

// Vuetify locale for the POS app: its own few texts and right-to-left.
export function vuetifyLocale(fallbackLang, fallbackRtl) {
	const info = i18nState.info;
	if (!info || !i18nState.dict) return { locale: fallbackLang, fallback: "en", rtl: { [fallbackLang]: fallbackRtl } };
	const t = translate;
	return {
		locale: "posa",
		fallback: "en",
		rtl: { posa: !!Number(info.rtl || 0), [fallbackLang]: fallbackRtl },
		messages: {
			posa: {
				noDataText: t("No data available"),
				close: t("Close"),
				open: t("Open"),
				loading: t("Loading..."),
				dataIterator: { loadingText: t("Loading items...") },
				dataFooter: { itemsPerPageText: t("Items per page:"), pageText: t("{0}-{1} of {2}") },
				dataTable: { itemsPerPageText: t("Items per page:") },
			},
		},
	};
}

export function isRtl() {
	return !!(i18nState.info && i18nState.dict && Number(i18nState.info.rtl || 0));
}

// ---------------------------------------------------------------- My Settings
export async function listLanguages(posProfile) {
	return serverCall(API + "get_languages", { pos_profile: posProfile || null });
}

// Save the user's language, keep its texts on the till and reload the POS.
export async function setLanguage(name) {
	const info = await serverCall(API + "set_my_language", { language: name || "English" });
	if (info && info.code) await fetchPack(info);
	try {
		if (window.frappe && frappe.boot) {
			frappe.boot.posa_language = info || null;
			frappe.boot.posa_language_choice = name || "English";
		}
		window.sessionStorage.removeItem("posa_i18n_reload");
	} catch (e) {
		// ignore
	}
	return info;
}

// A POS Profile's Default Language for a user who never chose one.
export async function applyProfileDefault(profile) {
	const def = profile && profile.posa_default_language;
	const boot = (window.frappe && frappe.boot) || {};
	if (!def || boot.posa_language_choice || (i18nState.info && i18nState.info.name === def)) return false;
	try {
		await setLanguage(def);
		window.location.reload();
		return true;
	} catch (e) {
		return false; // offline: stays as it is, tried again at the next start
	}
}

export function currentUser() {
	return user();
}
