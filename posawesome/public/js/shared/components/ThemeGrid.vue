<template>
  <div class="posa-theme-grid">
    <button
      v-for="t in themes"
      :key="t.name"
      type="button"
      class="posa-theme-tile"
      :class="{ picked: modelValue === t.name, saved: saved === t.name }"
      :aria-pressed="modelValue === t.name"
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
        <v-icon v-if="saved === t.name" size="16" color="success" class="ml-1">mdi-check-circle</v-icon>
      </div>
    </button>
  </div>
</template>

<script>
import { preview } from "../pos_theme.js";

// The theme tiles of the Theme dialog and of My Settings > Appearance.
// Tapping a tile shows the theme on the POS at once (not saved).
export default {
  name: "ThemeGrid",
  props: {
    themes: { type: Array, default: () => [] },
    modelValue: { type: String, default: null },
    saved: { type: String, default: null },
  },
  emits: ["update:modelValue"],
  data() {
    return {
      buttonFields: ["warning_color", "secondary_color", "error_color", "info_color", "accent_color", "success_color"],
    };
  },
  methods: {
    pick(t) {
      this.$emit("update:modelValue", t.name);
      preview(t);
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
