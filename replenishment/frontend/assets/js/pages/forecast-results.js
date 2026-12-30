import { api } from "../api.js";

import {
    getStores,
    getSelectedStore,
    getStoreLabel
} from "../store.js";

import {
    createOption,
    formatNumber,
    showMessage,
    clearMessage
} from "../utils.js";

import {
    renderChart,
    renderTableRows,
    statusPill,
    modelLabel,
    unwrapRows
} from "../charts.js";

export async function initForecastResults(storeReady) {
    const $ = id => document.getElementById(id);

    const category = $("resultCategory");
    const product = $("resultProduct");
    const store = $("resultStore");
    const run = $("resultRun");
    const message = $("forecastResultMessage");
    const content = $("forecastResultContent");
    const button = $("loadForecastResults");
    const driverWeek = $("driverWeek");

    let products = [];
    let rows = [];
    let requestId = 0;

    function renderProducts() {
        const previous = product.value;

        const filtered = products.filter(item =>
            !category.value || item.category === category.value
        );

        product.replaceChildren(
            createOption("", "Select product")
        );

        filtered.forEach(item => {
            product.append(createOption(
                item.sku_id,
                `${item.sku_id} · ${item.product_name}`
            ));
        });

        if (filtered.some(item => item.sku_id === previous)) {
            product.value = previous;
        }
    }

    function syncStore() {
        const selected = getSelectedStore();

        store.disabled = Boolean(selected);

        if (selected) {
            store.value = selected;
        }
    }

    function renderDrivers() {
        const row = rows.find(item =>
            item.week_start === driverWeek.value
        );

        const container = $("forecastDrivers");

        container.replaceChildren();

        const explanation = row?.explanation;

        if (!explanation) {
            container.textContent =
                "No prediction explanation is available for this week.";
            return;
        }

        const summary = document.createElement("p");

        summary.textContent =
            `Method: ${explanation.method ?? "—"} · ` +
            `Base value: ${formatNumber(explanation.base_value)} · ` +
            `Raw prediction: ${formatNumber(explanation.raw_prediction)}`;

        container.append(summary);

        const drivers = Array.isArray(explanation.drivers)
            ? explanation.drivers
            : [];

        drivers.forEach(driver => {
            const card = document.createElement("div");
            card.className = "driver-card";

            const title = document.createElement("strong");

            title.textContent =
                driver.description || driver.feature || "Driver";

            const value = document.createElement("p");
            value.className = "mb-1 mt-2";

            value.textContent =
                `Feature value: ${formatNumber(driver.value)}`;

            const contribution = document.createElement("span");

            const number = driver.contribution == null
                ? NaN
                : Number(driver.contribution);

            contribution.className = number >= 0
                ? "driver-value-positive"
                : "driver-value-negative";

            contribution.textContent =
                `Contribution: ${
                    Number.isFinite(number) && number > 0 ? "+" : ""
                }${formatNumber(driver.contribution)} units`;

            card.append(title, value, contribution);
            container.append(card);
        });

        if (!drivers.length) {
            const note = document.createElement("p");

            note.textContent =
                "No individual prediction drivers were returned.";

            container.append(note);
        }
    }

    async function loadResults() {
        const currentRequest = ++requestId;

        content.hidden = true;

        if (!product.value || !store.value) {
            showMessage(
                message,
                "Select a product and store to inspect forecasts.",
                "info"
            );

            return;
        }

        const skuId = product.value;
        const storeId = store.value;
        const runId = run.value.trim();

        button.disabled = true;

        showMessage(message, "Loading forecast results...", "info");

        try {
            const response = await api.getForecasts({
                sku_id: skuId,
                store_id: storeId,
                run_id: runId,
                include_explanations: true
            });

            if (currentRequest !== requestId) return;

            rows = unwrapRows(response).sort((a, b) =>
                a.week_start.localeCompare(b.week_start)
            );

            if (!rows.length) {
                showMessage(
                    message,
                    "No forecasts are available for this selection.",
                    "warning"
                );

                return;
            }

            const selectedProduct = products.find(item =>
                item.sku_id === skuId
            );

            const productName =
                selectedProduct?.product_name || skuId;

            const total = rows.reduce(
                (sum, row) => sum + Number(row.units),
                0
            );

            $("forecastTotal").textContent = formatNumber(total);

            $("forecastAverage").textContent =
                formatNumber(total / rows.length);

            $("forecastWeekCount").textContent =
                formatNumber(rows.length);

            $("forecastProvisionalCount").textContent =
                rows.filter(row => row.provisional === true).length;

            $("forecastScope").textContent =
                `${skuId} · ${productName} · ${storeId} · ` +
                (runId ? `Run ${runId}` : "Latest available forecast");

            renderTableRows(
                $("forecastRows"),
                rows,
                [
                    () => skuId,
                    () => productName,
                    () => storeId,
                    "week_start",
                    row => formatNumber(row.units),
                    row => modelLabel(row.model),
                    row => row.provisional === true
                        ? statusPill("Provisional", "warning")
                        : row.provisional === false
                            ? statusPill("Standard", "success")
                            : statusPill("Unknown")
                ]
            );

            renderChart(
                $("forecastChart"),
                rows,
                [{ key: "units", label: "Forecast units" }],
                { title: "Weekly forecast demand" }
            );

            driverWeek.replaceChildren();

            rows.forEach(row => {
                driverWeek.append(createOption(
                    row.week_start,
                    row.week_start
                ));
            });

            renderDrivers();

            clearMessage(message);

            content.hidden = false;

        } catch (error) {
            if (currentRequest !== requestId) return;

            showMessage(message, error.message, "error");

        } finally {
            if (currentRequest === requestId) {
                button.disabled = false;
            }
        }
    }

    category.addEventListener("change", () => {
        renderProducts();
        loadResults();
    });

    product.addEventListener("change", loadResults);
    store.addEventListener("change", loadResults);
    run.addEventListener("change", loadResults);
    button.addEventListener("click", loadResults);
    driverWeek.addEventListener("change", renderDrivers);

    document.addEventListener(
        "retailflow:storechange",
        () => {
            syncStore();
            loadResults();
        }
    );

    document.addEventListener(
        "retailflow:forecastcompleted",
        event => {
            const context = event.detail;

            category.value = "";
            renderProducts();

            product.value = context.skuId;

            syncStore();

            store.value = getSelectedStore() || context.storeId;
            run.value = context.runId;

            loadResults();
        }
    );

    try {
        if (!storeReady) {
            throw new Error(
                "Stores are unavailable. Start the backend and reload."
            );
        }

        products = unwrapRows(await api.getProducts());

        const categories = [...new Set(
            products.map(item => item.category)
        )].filter(Boolean).sort();

        categories.forEach(item => {
            category.append(createOption(item, item));
        });

        renderProducts();

        getStores().forEach(item => {
            store.append(createOption(
                item.store_id,
                getStoreLabel(item)
            ));
        });

        product.value = products[0]?.sku_id || "";

        store.value =
            getSelectedStore() || getStores()[0]?.store_id || "";

        syncStore();

        $("resultFilters").disabled = false;

        await loadResults();

    } catch (error) {
        showMessage(message, error.message, "error");
    }
}