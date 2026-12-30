
"use strict";

const THEME_STORAGE_KEY = "retailflow-theme";
const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");
const validThemes = ["light", "dark", "system"];

const themeIcons = {
    light: "bi-sun",
    dark: "bi-moon",
    system: "bi-display"
};

let currentTheme = "system";

function getSavedTheme() {
    try {
        const savedTheme = localStorage.getItem(THEME_STORAGE_KEY);
        return validThemes.includes(savedTheme) ? savedTheme : "system";
    } catch {
        return currentTheme;
    }
}

function applyTheme(theme) {
    currentTheme = theme;

    const resolvedTheme = theme === "system"
        ? (systemTheme.matches ? "dark" : "light")
        : theme;

    document.documentElement.setAttribute("data-bs-theme", resolvedTheme);
    document.documentElement.setAttribute("data-theme-preference", theme);
}

function updateThemeControls(theme) {
    const themeButton = document.getElementById("themeButton");

    if (!themeButton) return;

    const icon = themeButton.querySelector("i");

    if (icon) {
        icon.className = `bi ${themeIcons[theme]}`;
    }

    themeButton.setAttribute(
        "aria-label",
        `Select theme. Current preference: ${theme}`
    );

    themeButton.title = `Theme: ${theme}`;

    document.querySelectorAll("[data-theme]").forEach(button => {
        const isActive = button.dataset.theme === theme;

        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
    });
}

function setTheme(theme) {
    if (!validThemes.includes(theme)) return;

    try {
        localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
        // Theme remains usable without persistent storage.
    }

    applyTheme(theme);
    updateThemeControls(theme);
}

// Apply theme before the page renders.
applyTheme(getSavedTheme());

document.addEventListener("DOMContentLoaded", () => {
    const themeButton = document.getElementById("themeButton");

    if (themeButton) {
        themeButton.disabled = false;
    }

    updateThemeControls(currentTheme);

    document.querySelectorAll("[data-theme]").forEach(button => {
        button.addEventListener("click", () => {
            setTheme(button.dataset.theme);
        });
    });
});

// Follow operating system appearance changes.
systemTheme.addEventListener("change", () => {
    if (currentTheme === "system") {
        applyTheme("system");
        updateThemeControls("system");
    }
});

// Synchronize theme preferences across tabs.
window.addEventListener("storage", event => {
    if (event.key === THEME_STORAGE_KEY || event.key === null) {
        const theme = getSavedTheme();
        applyTheme(theme);
        updateThemeControls(theme);
    }
});
