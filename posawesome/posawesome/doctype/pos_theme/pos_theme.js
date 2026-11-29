// Copyright (c) 2026, Youssef Restom and contributors
// For license information, please see license.txt

const POSA_THEME_COLOURS = ["primary_color", "secondary_color", "accent_color", "success_color", "info_color", "warning_color", "error_color", "background_color", "surface_color", "panel_color", "total_color", "navbar_color"];

frappe.ui.form.on("POS Theme", {
	refresh(frm) {
		frm.trigger("render_preview");
		if (frm.doc.is_standard) {
			frm.set_intro(__("A standard theme is restored by each update. Use Duplicate to make your own version."), "blue");
			frm.disable_form();
		}
	},
	render_preview(frm) {
		const c = (f) => frappe.utils.escape_html(frm.doc[f] || "#ffffff");
		const dark = frm.doc.is_dark;
		const txt = dark ? "#f5f5f5" : "#212121";
		const btn = (f, label) =>
			`<span style="display:inline-block;padding:6px 12px;margin:3px;border-radius:4px;background:${c(f)};color:#fff;font-weight:600;font-size:12px">${label}</span>`;
		frm.get_field("preview_html").$wrapper.html(`
			<div style="border:1px solid #ddd;border-radius:8px;overflow:hidden;max-width:640px;background:${c("background_color")};color:${txt}">
				<div style="background:${c("navbar_color")};padding:10px 14px;font-weight:700;color:${c("primary_color")};border-bottom:1px solid rgba(0,0,0,.08)">RMSG2Virtu</div>
				<div style="display:flex;gap:10px;padding:10px">
					<div style="flex:5;background:${c("panel_color")};border-radius:6px;padding:8px;font-size:12px">
						<div style="color:${c("primary_color")};font-weight:600;margin-bottom:6px">${__("Items")}</div>
						<div>ARIZONA BISCUIT SPREAD</div><div>BUTTER PUFF</div><div>Chai Patti</div>
					</div>
					<div style="flex:7;background:${c("panel_color")};border-radius:6px;padding:8px">
						<div style="background:${c("total_color")};color:#212121;padding:6px 10px;border-radius:4px;font-weight:700;margin-bottom:6px">${__("Total")}: Rs 1,400.00</div>
						${btn("warning_color", __("Resume"))}${btn("secondary_color", __("Return"))}${btn("error_color", __("Cancel"))}
						${btn("info_color", __("Customer Screen"))}${btn("accent_color", __("Hold Sale"))}${btn("success_color", __("Pay"))}
					</div>
				</div>
			</div>`);
	},
});
POSA_THEME_COLOURS.concat(["is_dark"]).forEach((f) => {
	frappe.ui.form.on("POS Theme", f, (frm) => frm.trigger("render_preview"));
});
