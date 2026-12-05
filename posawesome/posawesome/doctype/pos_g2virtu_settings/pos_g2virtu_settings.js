// Copyright (c) 2026, Youssef Restom and contributors
// For license information, please see license.txt

frappe.ui.form.on("POS G2Virtu Settings", {
	refresh(frm) {
		frm.trigger("preview");
	},
	brand_prefix(frm) {
		frm.trigger("preview");
	},
	brand_name(frm) {
		frm.trigger("preview");
	},
	brand_logo(frm) {
		frm.trigger("preview");
	},
	logo_width(frm) {
		frm.trigger("preview");
	},
	preview(frm) {
		const e = frappe.utils.escape_html;
		const pre = frm.doc.brand_prefix || (frm.doc.brand_name ? "" : "RMS");
		const name = frm.doc.brand_name || (frm.doc.brand_prefix ? "" : "G2Virtu");
		const logo = frm.doc.brand_logo || "/assets/posawesome/js/rmsapp/components/pos/pos.png";
		const w = Math.min(120, Math.max(16, cint(frm.doc.logo_width) || 32));
		frm.get_field("brand_preview").$wrapper.html(`
			<div style="display:flex;align-items:center;gap:10px;padding:8px 14px;border:1px solid var(--border-color);border-radius:8px;max-width:520px;background:#fff">
				<img src="${e(logo)}" style="width:${w}px;max-height:40px;object-fit:contain">
				<span style="font-size:20px;color:#0097A7"><span style="font-weight:300">${e(pre)}</span><b>${e(name)}</b></span>
			</div>`);
	},
});


// ----------------------------------------------------------------- Help tab
// Purpose and usage of POS G2Virtu Settings, shown in the Help tab (HTML field pos_g2virtu_settings_help).
frappe.ui.form.on("POS G2Virtu Settings", {
    refresh: function (frm) {
        if (frm.fields_dict.pos_g2virtu_settings_help) {
            frm.set_df_property("pos_g2virtu_settings_help", "options", posa_pos_g2virtu_settings_help_content());
        }
    },
});

function posa_pos_g2virtu_settings_help_content() {
    var help_content = `<table class="table table-bordered" style="background-color: var(--scrollbar-track-color);">
            <tr>
                <td>
                    <h4><i class="fa fa-id-badge"></i> {{__("POS Brand")}}</h4>
                    <ul>
                        <li>{{__("The name and logo on the top bar of the POS and the waiter app. Only a System Manager can change them.")}}</li>
                        <li><b>{{__("Brand Name (First Part)")}}</b> - {{__("shown light, e.g. RMS.")}}</li>
                        <li><b>{{__("Brand Name (Second Part)")}}</b> - {{__("shown bold, e.g. G2Virtu.")}}</li>
                        <li><b>{{__("Logo")}}</b> - {{__("a square picture (PNG or SVG); it must be a public file. Logo Width sets its size (16 to 120 pixels).")}}</li>
                        <li>{{__("Leave both name parts and the logo empty to keep the standard RMS G2Virtu brand. The Preview shows the result.")}}</li>
                        <li>{{__("After saving, each till shows the new brand when the POS is opened or reloaded.")}}</li>
                    </ul>
                </td>
            </tr>
        </table>`;
    return help_content;
}
