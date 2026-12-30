import { initLayout } from "./layout.js";
import { initTheme } from "./theme.js";
import { initStore } from "./store.js";

async function initializeApplication() {
    initTheme();
    initLayout();
    initThemeControls();

    const storeReady = await initStore();

    const page = document.body.dataset.page;

    if (page === "forecasts") {
        const { initForecastPage } = await import(
            "./pages/forecasts.js"
        );

        const { initForecastResults } = await import(
            "./pages/forecast-results.js"
        );

        await initForecastResults(storeReady);

        await initForecastPage(storeReady);
    }

    if (page === "accuracy") {
        const { initAccuracyPage } = await import(
            "./pages/accuracy.js"
        );

        await initAccuracyPage(storeReady);
    }
}

function initThemeControls() {
    const selector = document.getElementById("themeSelect");

    const preference =
        document.documentElement.dataset.themePreference;

    selector.value = preference || "light";

    selector.addEventListener("change", async () => {
        const { applyTheme } = await import("./theme.js");

        applyTheme(selector.value);
    });
}

initializeApplication().catch(error => {
    console.error("RetailFlow initialization failed:", error);

    const main = document.getElementById("mainContent");

    if (main) {
        const message = document.createElement("div");

        message.className = "rf-message error mb-3";
        message.setAttribute("role", "alert");

        message.textContent =
            "Unable to initialize the application. " +
            "Check the browser console and reload.";

        main.prepend(message);
    }
});