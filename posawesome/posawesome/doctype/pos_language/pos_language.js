


// ----------------------------------------------------------------- Help tab
// Purpose and usage of POS Language, shown in the Help tab (HTML field pos_language_help).
frappe.ui.form.on("POS Language", {
    refresh: function (frm) {
        if (frm.fields_dict.pos_language_help) {
            frm.set_df_property("pos_language_help", "options", posa_pos_language_help_content());
        }
    },
});

function posa_pos_language_help_content() {
    var help_content = `<table class="table table-bordered" style="background-color: var(--scrollbar-track-color);">
            <tr>
                <td>
                    <h4><i class="fa fa-language"></i> {{__("POS Language Overview")}}</h4>
                    <ul>
                        <li>{{__("The language of the POS screens (retail POS and waiter app). English is the standard; each user picks a language in My Settings > Language.")}}</li>
                        <li>{{__("17 languages come with POS G2Virtu with about 860 POS texts each: Arabic, Urdu, Hindi, Tamil, Spanish, German, Indonesian, Swahili, Afrikaans, Zulu, French, Farsi, Portuguese, Italian, Turkish, Bosnian and Russian.")}}</li>
                        <li>{{__("The standard translations were made by machine and should be checked by someone who speaks the language before going live.")}}</li>
                        <li>{{__("Right to Left turns the POS around for Arabic, Urdu and Farsi.")}}</li>
                        <li>{{__("Only the POS screens change; the rest of the desk keeps the user's desk language.")}}</li>
                    </ul>
                </td>
            </tr>
            <tr>
                <td>
                    <h4><i class="fa fa-list-ol"></i> {{__("Setup Flow")}}</h4>
                    <ol>
                        <li>{{__("The standard languages are made by migrate. Tick Disabled on the ones you do not want to offer.")}}</li>
                        <li>{{__("Optional: POS Profile > Screen and Search > Default Language, for users who have not chosen one.")}}</li>
                        <li>{{__("To change a translation: add a row with the English text exactly as the POS shows it and your translation. Keep {0}, {1} ... in the same places.")}}</li>
                        <li>{{__("To add a new language: New, language name, its name in the language, its code (e.g. pa for Punjabi), Right to Left if needed, then the translation rows. Texts without a row stay English.")}}</li>
                        <li>{{__("Your rows are kept by every update. Tills fetch them at their next start.")}}</li>
                    </ol>
                </td>
            </tr>
            <tr>
                <td>
                    <h4><i class="fa fa-play-circle"></i> {{__("Usage Flow")}}</h4>
                    <ol>
                        <li>{{__("On the till: Menu > My Settings > Language (or click the user chip).")}}</li>
                        <li>{{__("Tap a language and Save. The POS reloads once in that language.")}}</li>
                        <li>{{__("The texts are kept on the till, so the POS also starts offline in that language.")}}</li>
                    </ol>
                </td>
            </tr>
            <tr>
                <td>
                    <h4><i class="fa fa-lightbulb-o"></i> {{__("Best Practices")}}</h4>
                    <ul>
                        <li>{{__("Let a native speaker check the screens the cashiers use most: the cart, payment and Confirm Payment.")}}</li>
                        <li>{{__("Item names, customer names and print formats are not translated by this; they come from your data.")}}</li>
                    </ul>
                </td>
            </tr>
        </table>`;
    return help_content;
}
