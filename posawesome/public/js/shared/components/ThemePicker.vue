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
        <div class="posa-theme-grid">
          <button
            v-for="t in state.themes"
            :key="t.name"
            type="button"
            class="posa-theme-tile"
            :class="{ picked: picked === t.name, saved: savedName === t.name }"
            :aria-pressed="picked === t.name"
            @click="pick(t)"
          >
            <div class="posa-theme-mini" :style="{ background: t.background_color }">
              <div class="bar" :style="{ background: t.navbar_color, color: t.primary_color }">POS</div>
              <div class="body">
                <div class="panel" :style="{ background: t.panel_color }"></div>
                <div class="panel wide" :style="{ background: t.panel_color }">
                  <div class="total" :style="{ background: t.total_color }"></div>
                  <div class="btns">
                    <span v-for="f in buttonFields" :key="f" :style="{ background: t[f] }"></span>
                  </div>
                </div>
              </div>
            </div>
            <div class="posa-theme-name">
              <v-icon v-if="t.is_dark" size="14" class="mr-1">mdi-weather-night</v-icon>
              {{ __(t.theme_name || t.name) }}
              <v-icon v-if="savedName === t.name" size="16" color="success" class="ml-1">mdi-check-circle</v-icon>
            </div>
          </button>
        </div>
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

export default {
  name: "ThemePicker",
  data() {
    return {
      open: false,
      picked: null,
      saved: false,
      state: themeState,
      buttonFields: ["warning_color", "secondary_color", "error_color", "info_color", "accent_color", "success_color"],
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
    pick(t) {
      this.picked = t.name;
      preview(t);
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

<style scoped>
.posa-theme-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
}
.posa-theme-tile {
  border: 2px solid rgba(0, 0, 0, 0.12);
  border-radius: 8px;
  padding: 6px;
  background: transparent;
  cursor: pointer;
  text-align: left;
  color: inherit;
  transition: border-color 0.15s, transform 0.1s;
}
.posa-theme-tile:hover {
  transform: translateY(-1px);
}
.posa-theme-tile.picked {
  border-color: rgb(var(--v-theme-primary));
  box-shadow: 0 0 0 2px rgba(var(--v-theme-primary), 0.25);
}
.posa-theme-tile:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary));
}
.posa-theme-mini {
  border-radius: 5px;
  overflow: hidden;
  height: 74px;
  border: 1px solid rgba(0, 0, 0, 0.08);
}
.posa-theme-mini .bar {
  height: 14px;
  font-size: 9px;
  font-weight: 700;
  padding: 1px 5px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}
.posa-theme-mini .body {
  display: flex;
  gap: 4px;
  padding: 4px;
  height: 58px;
}
.posa-theme-mini .panel {
  flex: 5;
  border-radius: 3px;
}
.posa-theme-mini .panel.wide {
  flex: 7;
  padding: 3px;
}
.posa-theme-mini .total {
  height: 12px;
  border-radius: 2px;
  margin-bottom: 4px;
}
.posa-theme-mini .btns {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 2px;
}
.posa-theme-mini .btns span {
  height: 9px;
  border-radius: 2px;
}
.posa-theme-name {
  font-size: 13px;
  font-weight: 600;
  margin-top: 5px;
  display: flex;
  align-items: center;
}
</style>
