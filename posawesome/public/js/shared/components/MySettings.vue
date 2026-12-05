<template>
  <v-dialog v-model="open" max-width="1040" scrollable @after-leave="onClosed">
    <v-card class="posa-ms" elevation="12">
      <div class="posa-ms-wrap">
        <!-- left: sections -->
        <nav class="posa-ms-nav">
          <div class="posa-ms-nav-title">{{ __("My Settings") }}</div>
          <button
            v-for="s in sections"
            :key="s.id"
            type="button"
            class="posa-ms-nav-item"
            :class="{ active: section === s.id }"
            @click="section = s.id"
          >
            <v-icon size="18">{{ s.icon }}</v-icon>
            <span>{{ s.label }}</span>
          </button>
        </nav>

        <!-- right: the chosen section -->
        <section class="posa-ms-main">
          <div class="posa-ms-head">
            <div>
              <h2 class="posa-ms-title">{{ current.label }}</h2>
              <p class="posa-ms-sub">{{ current.sub }}</p>
            </div>
            <div class="posa-ms-head-actions">
              <v-btn v-if="section === 'profile'" variant="tonal" @click="openFullProfile">{{ __("View Full Profile") }}</v-btn>
              <v-btn v-if="current.save" color="primary" variant="flat" :loading="busy" :disabled="!dirty" @click="save">
                {{ __("Save") }}
              </v-btn>
              <v-btn icon variant="text" size="small" @click="open = false"><v-icon>mdi-close</v-icon></v-btn>
            </div>
          </div>

          <!-- Profile -->
          <div v-if="section === 'profile'" class="posa-ms-body">
            <div class="posa-ms-user">
              <v-avatar size="56" color="grey-lighten-3">
                <v-img v-if="user.user_image" :src="user.user_image"></v-img>
                <span v-else class="text-h6 text-medium-emphasis">{{ initial }}</span>
              </v-avatar>
              <div>
                <div class="text-h6">{{ user.full_name || user.name }}</div>
                <div class="text-medium-emphasis">{{ user.email || user.name }}</div>
              </div>
              <v-spacer></v-spacer>
              <v-btn variant="tonal" @click="section = 'password'">{{ __("Change Password") }}</v-btn>
            </div>
            <v-row dense>
              <v-col cols="12" sm="6">
                <v-text-field v-model="form.first_name" :label="__('First Name') + ' *'" variant="solo-filled" flat density="comfortable" @update:model-value="dirty = true"></v-text-field>
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model="form.middle_name" :label="__('Middle Name')" variant="solo-filled" flat density="comfortable" @update:model-value="dirty = true"></v-text-field>
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model="form.last_name" :label="__('Last Name')" variant="solo-filled" flat density="comfortable" @update:model-value="dirty = true"></v-text-field>
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model="form.mobile_no" :label="__('Mobile No')" variant="solo-filled" flat density="comfortable" @update:model-value="dirty = true"></v-text-field>
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field :model-value="user.username || ''" :label="__('Username')" variant="solo-filled" flat density="comfortable" readonly></v-text-field>
              </v-col>
            </v-row>
          </div>

          <!-- Password -->
          <div v-if="section === 'password'" class="posa-ms-body">
            <v-row dense>
              <v-col cols="12" sm="6">
                <v-text-field v-model="pw.old" type="password" autocomplete="current-password" :label="__('Current Password')" variant="solo-filled" flat density="comfortable" @update:model-value="dirty = true"></v-text-field>
              </v-col>
              <v-col cols="12" sm="6"></v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model="pw.new1" type="password" autocomplete="new-password" :label="__('New Password')" variant="solo-filled" flat density="comfortable" @update:model-value="dirty = true"></v-text-field>
              </v-col>
              <v-col cols="12" sm="6">
                <v-text-field v-model="pw.new2" type="password" autocomplete="new-password" :label="__('Confirm New Password')" variant="solo-filled" flat density="comfortable"
                  :error-messages="pw.new2 && pw.new1 !== pw.new2 ? [__('The passwords do not match')] : []" @update:model-value="dirty = true"></v-text-field>
              </v-col>
            </v-row>
            <div class="text-caption text-medium-emphasis">{{ __("The password must meet the password policy of your site.") }}</div>
          </div>

          <!-- Theme -->
          <div v-if="section === 'theme'" class="posa-ms-body">
            <template v-if="themes.enabled && themes.themes.length">
              <ThemeGrid v-model="themePick" :themes="themes.themes" :saved="themes.current || themes.default" @update:model-value="dirty = true" />
            </template>
            <v-alert v-else type="info" variant="tonal">
              {{ __("Themes are not switched on for this POS Profile. A manager can switch them on in POS Profile > Screen and Search > Themes.") }}
            </v-alert>
          </div>

          <!-- Language -->
          <div v-if="section === 'language'" class="posa-ms-body">
            <div v-if="!langs.length" class="text-medium-emphasis">{{ __("Loading...") }}</div>
            <div class="posa-ms-langs">
              <button
                v-for="l in langs"
                :key="l.name"
                type="button"
                class="posa-ms-lang"
                :class="{ picked: langPick === l.name, saved: langSaved === l.name }"
                :dir="Number(l.rtl) ? 'rtl' : 'ltr'"
                @click="langPick = l.name; dirty = langPick !== langSaved"
              >
                <span class="posa-ms-lang-native">{{ l.native_name || l.language_name || l.name }}</span>
                <span class="posa-ms-lang-name">{{ l.language_name || l.name }}</span>
                <v-icon v-if="langSaved === l.name" size="16" color="success" class="posa-ms-lang-ok">mdi-check-circle</v-icon>
              </button>
            </div>
            <div class="text-caption text-medium-emphasis mt-3">
              {{ __("The POS reloads to show the new language. Your cart is kept as a draft only if you hold it first.") }}
            </div>
          </div>

          <!-- Top bar and buttons -->
          <div v-if="section === 'display'" class="posa-ms-body">
            <div v-for="g in displayGroups" :key="g.key" class="posa-ms-group">
              <div class="posa-ms-group-title">{{ g.label }}</div>
              <v-btn-toggle v-model="draft[g.key]" mandatory divided variant="outlined" density="comfortable" color="primary" @update:model-value="previewDisplay">
                <v-btn v-for="[v, label] in g.choices" :key="v" :value="v">{{ __(label) }}</v-btn>
              </v-btn-toggle>
            </div>
            <div class="posa-ms-group">
              <div class="posa-ms-group-title">{{ __("Preview") }}</div>
              <div class="posa-ms-preview">
                <v-chip :variant="draft.navStyle" color="primary">
                  <v-icon v-if="draft.navLabels !== 'text'" :start="draft.navLabels === 'both'">mdi-calculator</v-icon>
                  <span v-if="draft.navLabels !== 'icon'">{{ __("Calculator") }}</span>
                </v-chip>
                <v-btn color="success" class="ml-3">{{ __("Check Out / Pay") }}</v-btn>
              </div>
            </div>
          </div>

          <!-- Keyboard shortcuts -->
          <div v-if="section === 'keys'" class="posa-ms-body">
            <v-table density="compact" class="posa-ms-keys">
              <thead>
                <tr>
                  <th>{{ __("Action") }}</th>
                  <th>{{ __("Your key") }}</th>
                  <th>{{ __("Also works") }}</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="s in shortcuts" :key="s.id">
                  <td>{{ __(s.label) }}</td>
                  <td>
                    <button type="button" class="posa-ms-key" :class="{ listening: listening === s.id, changed: draft.shortcuts[s.id] }" @click="listen(s.id)" @keydown="capture($event, s.id)">
                      {{ listening === s.id ? __("Press keys…") : keyOf(s.id) }}
                    </button>
                  </td>
                  <td class="text-medium-emphasis">{{ alsoOf(s) }}</td>
                  <td class="text-right">
                    <v-btn v-if="draft.shortcuts[s.id]" size="small" variant="text" @click="resetKey(s.id)">{{ __("Reset") }}</v-btn>
                  </td>
                </tr>
              </tbody>
            </v-table>
            <div v-if="keyError" class="text-error mt-2">{{ keyError }}</div>
            <div class="d-flex align-center mt-3">
              <span class="text-caption text-medium-emphasis">
                {{ __("Click a key, then press the new keys (Ctrl or Alt with a letter, or F1 to F12). The standard key keeps working too.") }}
              </span>
              <v-spacer></v-spacer>
              <v-btn size="small" variant="tonal" @click="resetAllKeys">{{ __("Reset All") }}</v-btn>
            </div>
          </div>
        </section>
      </div>
    </v-card>
  </v-dialog>
</template>

<script>
import { serverCall } from "../../offline/network";
import { themeState, preview as previewTheme, choose as chooseTheme } from "../pos_theme.js";
import ThemeGrid from "./ThemeGrid.vue";
import { listLanguages, setLanguage, i18nState } from "../pos_i18n.js";
import {
  uiState,
  PREF_CHOICES,
  SHORTCUTS,
  normalize,
  applyPrefs,
  savePrefs,
  comboFromEvent,
  comboProblem,
} from "../ui_prefs.js";

const API = "posawesome.posawesome.api.ui_prefs.";

export default {
  name: "MySettings",
  components: { ThemeGrid },
  data() {
    return {
      open: false,
      section: "profile",
      busy: false,
      dirty: false,
      saved: false,
      user: {},
      form: { first_name: "", middle_name: "", last_name: "", mobile_no: "" },
      pw: { old: "", new1: "", new2: "" },
      themes: themeState,
      themePick: null,
      draft: normalize(uiState.prefs),
      listening: null,
      keyError: "",
      shortcuts: SHORTCUTS,
      langs: [],
      langPick: null,
      langSaved: null,
      profileName: null,
    };
  },
  computed: {
    sections() {
      return [
        { id: "profile", icon: "mdi-account-outline", label: __("Profile"), sub: __("Your name and mobile number."), save: true },
        { id: "password", icon: "mdi-lock-outline", label: __("Password"), sub: __("Change the password you log in with."), save: true },
        { id: "language", icon: "mdi-translate", label: __("Language"), sub: __("The language of the POS screens."), save: true },
        { id: "theme", icon: "mdi-palette-outline", label: __("Theme"), sub: __("Colours of the POS. Tap a theme to try it."), save: true },
        { id: "display", icon: "mdi-view-dashboard-edit-outline", label: __("Top Bar and Buttons"), sub: __("How the top bar and the buttons look."), save: true },
        { id: "keys", icon: "mdi-keyboard-outline", label: __("Keyboard Shortcuts"), sub: __("Your own keys for the POS actions."), save: true },
      ];
    },
    current() {
      return this.sections.find((s) => s.id === this.section) || this.sections[0];
    },
    initial() {
      return ((this.user.full_name || this.user.name || "?").trim()[0] || "?").toUpperCase();
    },
    displayGroups() {
      return [
        { key: "navLabels", label: __("Top bar shows"), choices: PREF_CHOICES.navLabels },
        { key: "navStyle", label: __("Top bar style"), choices: PREF_CHOICES.navStyle },
        { key: "btnShape", label: __("Button shape"), choices: PREF_CHOICES.btnShape },
        { key: "btnCase", label: __("Button text"), choices: PREF_CHOICES.btnCase },
        { key: "btnShadow", label: __("Button shadow"), choices: PREF_CHOICES.btnShadow },
      ];
    },
  },
  watch: {
    section() {
      // leaving a section without saving: back to what is saved
      this.revert();
      this.dirty = false;
      this.keyError = "";
      this.listening = null;
    },
  },
  methods: {
    async loadLanguages() {
      try {
        const r = await listLanguages(this.profileName);
        this.langs = (r && r.languages) || [];
        const cur = (r && r.current && r.current.name) || (r && r.choice) || "English";
        this.langSaved = cur;
        this.langPick = cur;
      } catch (e) {
        const cur = (i18nState.info && i18nState.info.name) || "English";
        this.langs = [{ name: cur, native_name: cur }];
        this.langSaved = this.langPick = cur;
      }
    },
    async show(section = "profile", profileName = null) {
      this.profileName = profileName || this.profileName;
      this.loadLanguages();
      this.saved = false;
      this.section = section;
      this.revert();
      this.dirty = false;
      this.open = true;
      try {
        const r = await serverCall(API + "get_my_settings", {});
        this.user = (r && r.user) || {};
        this.form = {
          first_name: this.user.first_name || "",
          middle_name: this.user.middle_name || "",
          last_name: this.user.last_name || "",
          mobile_no: this.user.mobile_no || "",
        };
      } catch (e) {
        this.user = { name: frappe.session.user, full_name: frappe.session.user_fullname };
      }
    },
    revert() {
      this.draft = normalize(uiState.prefs);
      applyPrefs(uiState.prefs);
      this.themePick = this.themes.current || this.themes.default || null;
      previewTheme(null);
      this.pw = { old: "", new1: "", new2: "" };
    },
    onClosed() {
      this.revert();
    },
    openFullProfile() {
      window.open(`/desk/user/${encodeURIComponent(frappe.session.user)}`, "_blank");
    },
    previewDisplay() {
      this.dirty = true;
      applyPrefs(this.draft);
    },
    keyOf(id) {
      const s = SHORTCUTS.find((x) => x.id === id);
      return this.draft.shortcuts[id] || (s && s.key) || "";
    },
    alsoOf(s) {
      const own = this.draft.shortcuts[s.id];
      return [own ? s.key : null, ...s.also].filter(Boolean).join(", ");
    },
    listen(id) {
      this.keyError = "";
      this.listening = this.listening === id ? null : id;
    },
    capture(e, id) {
      if (this.listening !== id) return;
      if (e.key === "Tab") return;
      e.preventDefault();
      e.stopPropagation();
      const combo = comboFromEvent(e);
      if (!combo) return; // only a modifier so far
      const problem = comboProblem(combo);
      if (problem) {
        this.keyError = problem;
        return;
      }
      const clash = SHORTCUTS.find((s) => s.id !== id && this.keyOf(s.id) === combo);
      if (clash) {
        this.keyError = __("{0} is already used for: {1}", [combo, __(clash.label)]);
        return;
      }
      const def = SHORTCUTS.find((s) => s.id === id);
      const next = { ...this.draft.shortcuts };
      if (def && def.key === combo) delete next[id];
      else next[id] = combo;
      this.draft = { ...this.draft, shortcuts: next };
      this.keyError = "";
      this.listening = null;
      this.dirty = true;
    },
    resetKey(id) {
      const next = { ...this.draft.shortcuts };
      delete next[id];
      this.draft = { ...this.draft, shortcuts: next };
      this.dirty = true;
    },
    resetAllKeys() {
      this.draft = { ...this.draft, shortcuts: {} };
      this.dirty = true;
    },
    async save() {
      this.busy = true;
      try {
        if (this.section === "profile") {
          const r = await serverCall(API + "update_my_profile", { ...this.form });
          this.user = { ...this.user, ...this.form, full_name: (r && r.full_name) || this.user.full_name };
          frappe.show_alert({ message: __("Profile saved"), indicator: "green" });
        } else if (this.section === "password") {
          if (!this.pw.new1 || this.pw.new1 !== this.pw.new2) {
            frappe.show_alert({ message: __("The passwords do not match"), indicator: "red" });
            return;
          }
          await serverCall("frappe.core.doctype.user.user.update_password", {
            new_password: this.pw.new1,
            old_password: this.pw.old,
            logout_all_sessions: 0,
          });
          this.pw = { old: "", new1: "", new2: "" };
          frappe.show_alert({ message: __("Password changed"), indicator: "green" });
        } else if (this.section === "language") {
          await setLanguage(this.langPick === "English" ? "English" : this.langPick);
          this.langSaved = this.langPick;
          this.dirty = false;
          frappe.show_alert({ message: __("Language saved. The POS reloads now."), indicator: "green" });
          setTimeout(() => window.location.reload(), 800);
          return;
        } else if (this.section === "theme") {
          if (this.themePick) await chooseTheme(this.themePick);
          frappe.show_alert({ message: __("Theme saved"), indicator: "green" });
        } else {
          await savePrefs(this.draft);
          this.draft = normalize(uiState.prefs);
          frappe.show_alert({ message: __("Settings saved"), indicator: "green" });
        }
        this.dirty = false;
      } catch (e) {
        frappe.show_alert({ message: (e && e.message) || __("Could not save"), indicator: "red" });
      } finally {
        this.busy = false;
      }
    },
  },
};
</script>

<style scoped>
.posa-ms {
  border-radius: 16px !important;
  overflow: hidden;
}
.posa-ms-wrap {
  display: flex;
  min-height: 520px;
  max-height: 86vh;
}
.posa-ms-nav {
  flex: 0 0 260px;
  background: #f3f3f3;
  padding: 18px 10px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow-y: auto;
}
.posa-ms-nav-title {
  font-size: 0.9rem;
  font-weight: 500;
  color: #444;
  padding: 0 10px 10px;
}
.posa-ms-nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  color: #333;
  font-size: 0.95rem;
  text-align: left;
  cursor: pointer;
}
.posa-ms-nav-item:hover {
  background: rgba(0, 0, 0, 0.04);
}
.posa-ms-nav-item.active {
  background: #fff;
  border-color: #e0e0e0;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}
.posa-ms-main {
  flex: 1;
  min-width: 0;
  padding: 26px 32px;
  overflow-y: auto;
  background: rgb(var(--v-theme-surface));
}
.posa-ms-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}
.posa-ms-head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.posa-ms-title {
  font-size: 1.25rem;
  font-weight: 600;
  margin: 0;
}
.posa-ms-sub {
  margin: 4px 0 0;
  opacity: 0.75;
}
.posa-ms-user {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 18px;
}
.posa-ms-group {
  margin-bottom: 18px;
}
.posa-ms-group-title {
  font-weight: 500;
  margin-bottom: 6px;
}
.posa-ms-preview {
  display: flex;
  align-items: center;
  padding: 14px;
  border: 1px dashed rgba(0, 0, 0, 0.2);
  border-radius: 10px;
}
.posa-ms-key {
  min-width: 110px;
  padding: 3px 10px;
  border: 1px solid rgba(0, 0, 0, 0.25);
  border-radius: 6px;
  font-family: monospace;
  font-size: 0.9rem;
  background: transparent;
  color: inherit;
  cursor: pointer;
}
.posa-ms-key.changed {
  border-color: rgb(var(--v-theme-primary));
  color: rgb(var(--v-theme-primary));
  font-weight: 600;
}
.posa-ms-key.listening {
  outline: 2px solid rgb(var(--v-theme-warning));
}
.posa-ms-langs {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 10px;
}
.posa-ms-lang {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 10px 12px;
  border: 2px solid rgba(0, 0, 0, 0.12);
  border-radius: 10px;
  background: transparent;
  color: inherit;
  cursor: pointer;
  text-align: start;
}
.posa-ms-lang.picked {
  border-color: rgb(var(--v-theme-primary));
  box-shadow: 0 0 0 2px rgba(var(--v-theme-primary), 0.2);
}
.posa-ms-lang-native {
  font-size: 1.05rem;
  font-weight: 600;
}
.posa-ms-lang-name {
  font-size: 0.8rem;
  opacity: 0.7;
}
.posa-ms-lang-ok {
  position: absolute;
  top: 8px;
  inset-inline-end: 8px;
}
@media (max-width: 760px) {
  .posa-ms-wrap {
    flex-direction: column;
    max-height: none;
  }
  .posa-ms-nav {
    flex: 0 0 auto;
    flex-direction: row;
    flex-wrap: wrap;
  }
  .posa-ms-nav-title {
    width: 100%;
  }
  .posa-ms-main {
    padding: 18px;
  }
}
</style>
<style>
.v-theme--dark .posa-ms-nav {
  background: rgb(var(--v-theme-background)) !important;
}
.v-theme--dark .posa-ms-nav-item,
.v-theme--dark .posa-ms-nav-title {
  color: rgb(var(--v-theme-on-surface)) !important;
}
.v-theme--dark .posa-ms-nav-item.active {
  background: rgb(var(--v-theme-surface)) !important;
  border-color: rgba(var(--v-theme-on-surface), 0.15) !important;
}
</style>
