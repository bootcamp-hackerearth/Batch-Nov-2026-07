
import { CONFIG } from "./config.js";

import {
    getStoredValue,
    setStoredValue
} from "./utils.js";

const mediaQuery = window.matchMedia(
    "(prefers-color-scheme: dark)"
);

const validThemes = ["light", "dark", "system"];

export function getThemePreference() {
    const preference = getStoredValue(
        CONFIG.STORAGE.THEME,
        "light"
    );

    return validThemes.includes(preference)
        ? preference
        : "light";
}

export function applyTheme(preference) {
    const selected = validThemes.includes(preference)
        ? preference
        : "light";

    const resolved = selected === "system"
        ? (mediaQuery.matches ? "dark" : "light")
        : selected;

    document.documentElement.setAttribute(
        "data-bs-theme",
        resolved
    );

    document.documentElement.dataset.themePreference =
        selected;

    setStoredValue(CONFIG.STORAGE.THEME, selected);

    const selector = document.getElementById("themeSelect");

    if (selector) {
        selector.value = selected;
    }
}

export function initTheme() {
    applyTheme(getThemePreference());

    const selector = document.getElementById("themeSelect");

    selector?.addEventListener("change", (event) => {
        applyTheme(event.target.value);
    });

    mediaQuery.addEventListener("change", () => {
        if (getThemePreference() === "system") {
            applyTheme("system");
        }
    });
}
