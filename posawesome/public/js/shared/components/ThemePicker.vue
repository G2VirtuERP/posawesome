<template>
  <v-dialog v-model="open" max-width="820" scrollable @after-leave="onClosed">
    <v-card>
      <v-toolbar density="compact" flat color="primary">
        <v-icon class="ml-3">mdi-palette</v-icon>
        <v-toolbar-title>{{ __("Theme") }}</v-toolbar-title>
        <v-spacer></v-spacer>
        <v-btn icon @click="cancel"><v-icon>mdi-close</v-icon></v-btn>
      </v-toolbar>
      <v-card-text class="pa-3">
        <div class="text-caption text-medium-emphasis mb-2">
          {{ __("Tap a theme to try it on the POS. Save keeps it for you on every till.") }}
        </div>
        <ThemeGrid v-model="picked" :themes="state.themes" :saved="savedName" />
      </v-card-text>
      <v-divider></v-divider>
      <v-card-actions>
        <span class="text-caption text-medium-emphasis ml-2" v-if="pickedTheme && pickedTheme.description">
          {{ __(pickedTheme.description) }}
        </span>
        <v-spacer></v-spacer>
        <v-btn variant="text" @click="cancel">{{ __("Cancel") }}</v-btn>
        <v-btn color="primary" variant="flat" :loading="state.saving" :disabled="!picked || picked === savedName" @click="save">
          {{ __("Save") }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script>
import { themeState, preview, choose } from "../pos_theme.js";
import ThemeGrid from "./ThemeGrid.vue";

export default {
  name: "ThemePicker",
  components: { ThemeGrid },
  data() {
    return {
      open: false,
      picked: null,
      saved: false,
      state: themeState,
    };
  },
  computed: {
    savedName() {
      return this.state.current || this.state.default || null;
    },
    pickedTheme() {
      return this.state.themes.find((t) => t.name === this.picked) || null;
    },
  },
  methods: {
    show() {
      this.saved = false;
      this.picked = this.savedName;
      this.open = true;
    },
    async save() {
      try {
        await choose(this.picked);
        this.saved = true;
        this.open = false;
        frappe.show_alert({ message: __("Theme saved"), indicator: "green" });
      } catch (e) {
        frappe.show_alert({ message: (e && e.message) || __("The theme could not be saved"), indicator: "red" });
      }
    },
    cancel() {
      this.open = false;
    },
    onClosed() {
      // closed without saving: back to the saved theme
      if (!this.saved) preview(null);
    },
  },
};
</script>
