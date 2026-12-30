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
    formatPercent,
    unwrapRows
} from "../charts.js";

export async function initAccuracyPage(storeReady) {
    const $ = id => document.getElementById(id);

    const category = $("accuracyCategory");
    const product = $("comparisonProduct");
    const store = $("comparisonStore");

    const accuracyMessage = $("accuracyMessage");
    const comparisonMessage = $("comparisonMessage");

    const accuracyContent = $("accuracyContent");
    const comparisonContent = $("comparisonContent");

    const refreshButton = $("refreshAccuracy");
    const comparisonButton = $("loadComparison");

    let products = [];
    let accuracyRequest = 0;
    let comparisonRequest = 0;

    function selectedWape(row) {
        if (row.selected_wape != null) {
            return Number(row.selected_wape);
        }

        if (row.selected_model === "lightgbm" ||
            row.selected_model === "lgbm_v1") {
            return row.model_wape == null
                ? null
                : Number(row.model_wape);
        }

        if (row.selected_model === "seasonal_naive" ||
            row.selected_model === "seasonal_naive_v1") {
            return row.baseline_wape == null
                ? null
                : Number(row.baseline_wape);
        }

        return null;
    }

    function targetMet(row) {
        const value = selectedWape(row);

        return value !== null &&
            Number.isFinite(value) &&
            value < 5;
    }

    function targetStatus(row) {
        const value = selectedWape(row);

        if (value === null || !Number.isFinite(value)) {
            return statusPill("Unavailable");
        }

        return targetMet(row)
            ? statusPill("Met", "success")
            : statusPill("Not met", "warning");
    }

    function syncStore() {
        const selected = getSelectedStore();

        store.disabled = Boolean(selected);

        if (selected) {
            store.value = selected;
        }
    }

    async function loadAccuracy() {
        const request = ++accuracyRequest;

        const categoryValue = category.value;
        const storeId = getSelectedStore();

        accuracyContent.hidden = true;
        $("categoryApiSummary").hidden = true;

        refreshButton.disabled = true;

        showMessage(
            accuracyMessage,
            "Loading historical accuracy...",
            "info"
        );

        try {
            const response = await api.getHoldoutAccuracy({
                store_id: storeId,
                category: categoryValue
            });

            if (request !== accuracyRequest) return;

            if (!Array.isArray(response?.categories)) {
                throw new Error("Unexpected accuracy response.");
            }

            const rows = response.categories.filter(row =>
                !categoryValue || row.category === categoryValue
            );

            if (!rows.length) {
                showMessage(
                    accuracyMessage,
                    "No historical evaluation is available.",
                    "warning"
                );

                return;
            }

            $("accuracyCount").textContent = rows.length;

            $("accuracyTargetCount").textContent =
                `${rows.filter(targetMet).length} / ${rows.length}`;

            $("accuracyRecords").textContent = formatNumber(
                rows.reduce(
                    (total, row) => total + Number(row.records || 0),
                    0
                )
            );

            $("accuracyWeeks").textContent =
                formatNumber(response.holdout_weeks);

            $("accuracyScope").textContent =
                (storeId
                    ? `${storeId} · Store diagnostic. ` +
                      "Model selection remains category-level."
                    : "All Stores · Category-level model evaluation.") +
                ` Holdout: ${rows[0].holdout_start ?? "—"} to ${
                    rows[0].holdout_end ?? "—"
                }. Run: ${response.run_id ?? "—"}`;

            renderTableRows(
                $("accuracyRows"),
                rows,
                [
                    "category",
                    row => formatPercent(row.baseline_wape),
                    row => formatPercent(row.model_wape),
                    row => modelLabel(row.selected_model),
                    row => formatPercent(selectedWape(row)),
                    row => formatPercent(row.improvement_pct),
                    row => formatNumber(row.records),
                    targetStatus
                ]
            );

            renderChart(
                $("accuracyChart"),
                rows,
                [
                    { key: "baseline_wape", label: "Seasonal naive" },
                    { key: "model_wape", label: "LightGBM" }
                ],
                {
                    labelKey: "category",
                    type: "bar",
                    suffix: "%",
                    title: "Category WAPE comparison"
                }
            );

            clearMessage(accuracyMessage);
            accuracyContent.hidden = false;

            if (categoryValue) {
                try {
                    const summary = await api.getAccuracy(categoryValue);

                    if (request !== accuracyRequest) return;

                    showMessage(
                        $("categoryApiSummary"),
                        `Network category summary: ${categoryValue}. ` +
                        `Baseline WAPE: ${
                            formatPercent(summary.baseline_wape)
                        }. Model WAPE: ${
                            formatPercent(summary.model_wape)
                        }. Backend acceptance: ${
                            summary.accepted === true
                                ? "Accepted"
                                : summary.accepted === false
                                    ? "Not accepted"
                                    : "Unavailable"
                        }. Acceptance and the below-5% target ` +
                        "are reported separately.",
                        "info"
                    );

                } catch (error) {
                    if (request !== accuracyRequest) return;

                    showMessage(
                        $("categoryApiSummary"),
                        `Category summary unavailable: ${error.message}`,
                        "warning"
                    );
                }
            }

        } catch (error) {
            if (request !== accuracyRequest) return;

            showMessage(accuracyMessage, error.message, "error");

        } finally {
            if (request === accuracyRequest) {
                refreshButton.disabled = false;
            }
        }
    }

    async function loadComparison() {
        const request = ++comparisonRequest;

        comparisonContent.hidden = true;

        const skuId = product.value;
        const storeId = store.value;

        if (!skuId || !storeId) {
            showMessage(
                comparisonMessage,
                "Select a product and store.",
                "info"
            );

            return;
        }

        comparisonButton.disabled = true;

        showMessage(
            comparisonMessage,
            "Loading actual and forecast comparison...",
            "info"
        );

        try {
            const response = await api.getForecastComparison({
                sku_id: skuId,
                store_id: storeId
            });

            if (request !== comparisonRequest) return;

            if (!response ||
                !Array.isArray(response.historical) ||
                !Array.isArray(response.future)) {
                throw new Error("Unexpected comparison response.");
            }

            const historical = [...response.historical].sort(
                (a, b) => a.week_start.localeCompare(b.week_start)
            );

            const future = [...response.future].sort(
                (a, b) => a.week_start.localeCompare(b.week_start)
            );

            const summary = response.summary || {};

            const productName = products.find(item =>
                item.sku_id === skuId
            )?.product_name || skuId;

            $("comparisonScope").textContent =
                `${skuId} · ${productName} · ${storeId} · ` +
                `Run: ${response.run_id ?? "—"}`;

            $("comparisonWape").textContent =
                response.evaluation_available === true
                    ? formatPercent(summary.wape)
                    : "Unavailable";

            $("comparisonWeeks").textContent =
                formatNumber(summary.evaluated_weeks);

            $("comparisonFutureWeeks").textContent =
                formatNumber(summary.forecast_weeks);

            $("comparisonTotal").textContent =
                formatNumber(summary.total_forecast_units);

            renderTableRows(
                $("comparisonRows"),
                historical,
                [
                    () => skuId,
                    () => productName,
                    "week_start",
                    row => formatNumber(row.actual_units),
                    row => formatNumber(row.baseline_units),
                    row => formatNumber(row.selected_units),
                    row => formatNumber(row.absolute_error),
                    row => formatPercent(row.error_pct)
                ]
            );

            renderChart(
                $("comparisonChart"),
                historical,
                [
                    { key: "actual_units", label: "Actual sales" },
                    { key: "baseline_units", label: "Baseline" },
                    { key: "selected_units", label: "Selected forecast" }
                ],
                { title: "Historical actual and forecast comparison" }
            );

            renderChart(
                $("comparisonFutureChart"),
                future,
                [
                    { key: "forecast_units", label: "Future forecast" }
                ],
                { title: "Future demand predictions" }
            );

            if (!response.evaluation_available || !historical.length) {
                showMessage(
                    comparisonMessage,
                    "Historical evaluation is unavailable for this " +
                    "selection. Future forecasts are shown when available.",
                    "warning"
                );
            } else {
                clearMessage(comparisonMessage);
            }

            comparisonContent.hidden = false;

        } catch (error) {
            if (request !== comparisonRequest) return;

            showMessage(comparisonMessage, error.message, "error");

        } finally {
            if (request === comparisonRequest) {
                comparisonButton.disabled = false;
            }
        }
    }

    category.addEventListener("change", loadAccuracy);

    refreshButton.addEventListener("click", loadAccuracy);

    product.addEventListener("change", loadComparison);

    store.addEventListener("change", loadComparison);

    comparisonButton.addEventListener("click", loadComparison);

    document.addEventListener(
        "retailflow:storechange",
        () => {
            syncStore();

            loadAccuracy();
            loadComparison();
        }
    );

    try {
        if (!storeReady) {
            throw new Error(
                "Stores unavailable. Start the backend and reload."
            );
        }

        products = unwrapRows(await api.getProducts());

        const categories = [...new Set(
            products.map(item => item.category)
        )].filter(Boolean).sort();

        categories.forEach(item => {
            category.append(createOption(item, item));
        });

        products.forEach(item => {
            product.append(createOption(
                item.sku_id,
                `${item.sku_id} · ${item.product_name}`
            ));
        });

        getStores().forEach(item => {
            store.append(createOption(
                item.store_id,
                getStoreLabel(item)
            ));
        });

        store.value =
            getSelectedStore() || getStores()[0]?.store_id || "";

        syncStore();

        await Promise.all([
            loadAccuracy(),
            loadComparison()
        ]);

    } catch (error) {
        showMessage(accuracyMessage, error.message, "error");
        showMessage(comparisonMessage, error.message, "error");
    }
}