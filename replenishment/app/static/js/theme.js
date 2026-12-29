
"use strict";

const THEME_STORAGE_KEY = "retailflow-theme";

const systemTheme = window.matchMedia(
    "(prefers-color-scheme: dark)"
);

const themeIcons = {
    light: "bi-sun",
    dark: "bi-moon",
    system: "bi-display"
};

function getSavedTheme() {
    const savedTheme = localStorage.getItem(THEME_STORAGE_KEY);

    return ["light", "dark", "system"].includes(savedTheme)
        ? savedTheme
        : "system";
}

function applyTheme(theme) {
    const resolvedTheme = theme === "system"
        ? (systemTheme.matches ? "dark" : "light")
        : theme;

    document.documentElement.setAttribute(
        "data-bs-theme",
        resolvedTheme
    );

    document.documentElement.setAttribute(
        "data-theme-preference",
        theme
    );
}

function updateThemeControls(theme) {
    const themeButton = document.getElementById("themeButton");

    if (!themeButton) {
        return;
    }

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

        button.setAttribute(
            "aria-pressed",
            String(isActive)
        );
    });
}

function setTheme(theme) {
    if (!["light", "dark", "system"].includes(theme)) {
        return;
    }

    localStorage.setItem(THEME_STORAGE_KEY, theme);

    applyTheme(theme);
    updateThemeControls(theme);
}

// Apply the saved theme before the page is rendered.
applyTheme(getSavedTheme());

document.addEventListener("DOMContentLoaded", () => {
    const themeButton = document.getElementById("themeButton");

    if (themeButton) {
        themeButton.disabled = false;
    }

    updateThemeControls(getSavedTheme());

    document.querySelectorAll("[data-theme]").forEach(button => {
        button.addEventListener("click", () => {
            setTheme(button.dataset.theme);
        });
    });
});

// Respond to operating system appearance changes.
systemTheme.addEventListener("change", () => {
    if (getSavedTheme() === "system") {
        applyTheme("system");
        updateThemeControls("system");
    }
});

// Synchronize theme preferences across browser tabs.
window.addEventListener("storage", event => {
    if (event.key === THEME_STORAGE_KEY || event.key === null) {
        const theme = getSavedTheme();

        applyTheme(theme);
        updateThemeControls(theme);
    }
});
