
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);

    const form = $("accuracyForm");
    const categorySelect = $("accuracyCategory");
    const viewButton = $("viewAccuracyButton");
    const retryButton = $("retryCategories");
    const spinner = $("accuracySpinner");
    const buttonLabel = $("viewAccuracyLabel");
    const message = $("accuracyMessage");
    const results = $("accuracyResults");
    const chartSection = $("accuracyChartSection");
    const chartMessage = $("accuracyChartMessage");

    let categories = [];
    let loading = false;
    let requestVersion = 0;
    let accuracyChart = null;
    let currentReport = null;

    const numberFormatter = new Intl.NumberFormat("en-IN", {
        maximumFractionDigits: 2
    });

    function formatPercent(value) {
        return value === null
            ? "Not available"
            : `${numberFormatter.format(value)}%`;
    }

    function formatModel(model) {
        return model === "lightgbm" ? "LightGBM" : "Baseline";
    }

    function showMessage(type, text) {
        message.className = `alert alert-${type} mt-3 mb-0`;
        message.textContent = text;
    }

    function setLoading(value) {
        loading = value;
        viewButton.disabled = value || categories.length === 0;
        spinner.hidden = !value;
        buttonLabel.textContent = value ? "Loading..." : "View Accuracy";
    }

    function createOption(value, text) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = text;
        return option;
    }

    function destroyChart() {
        if (accuracyChart) {
            accuracyChart.destroy();
            accuracyChart = null;
        }
        chartSection.hidden = true;
        chartMessage.hidden = true;
    }

    function clearResults() {
        currentReport = null;
        results.hidden = true;
        destroyChart();
    }

    async function loadCategories() {
        categorySelect.disabled = true;
        retryButton.hidden = true;
        categories = [];
        setLoading(false);

        categorySelect.replaceChildren(
            createOption("", "Loading categories...")
        );

        showMessage("info", "Loading product categories...");

        try {
            const data = await RetailFlowAPI.get("/categories");

            if (!Array.isArray(data) ||
                !data.every(item => typeof item === "string" && item.trim())) {
                throw new Error("Invalid category response.");
            }

            categories = data;

            categorySelect.replaceChildren(
                createOption("", "Select a category")
            );

            categories.forEach(category => {
                categorySelect.appendChild(createOption(category, category));
            });

            if (categories.length === 0) {
                showMessage("warning", "No product categories are available.");
                retryButton.hidden = false;
                return;
            }

            categorySelect.disabled = false;
            showMessage("info", "Select a category to view forecast accuracy.");

        } catch (error) {
            categorySelect.replaceChildren(
                createOption("", "Categories unavailable")
            );
            showMessage("danger", error.message || "Unable to load categories.");
            retryButton.hidden = false;
        } finally {
            setLoading(false);
        }
    }

    function validateReport(data, category) {
        const validWape = value =>
            typeof value === "number" &&
            Number.isFinite(value) && value >= 0;

        if (!data || data.category !== category ||
            !validWape(data.baseline_wape) ||
            !(data.model_wape === null || validWape(data.model_wape)) ||
            ![true, false, null].includes(data.accepted) ||
            !["baseline", "lightgbm"].includes(data.selected_model) ||
            !Number.isInteger(data.holdout_weeks) ||
            data.holdout_weeks <= 0 ||
            !Number.isInteger(data.records_evaluated) ||
            data.records_evaluated < 0 ||
            typeof data.run_id !== "string" ||
            !data.run_id.trim()) {
            throw new Error("Invalid accuracy report received.");
        }

        return data;
    }

    function renderDecision(report) {
        const status = $("acceptanceStatus");
        const decision = $("modelDecision");

        if (report.accepted === true) {
            status.className = "badge text-bg-success";
            status.textContent = "LightGBM accepted";
            decision.textContent =
                "LightGBM was accepted because it achieved a lower WAPE.";
        } else if (report.accepted === false) {
            status.className = "badge text-bg-warning";
            status.textContent = "LightGBM not accepted";
            decision.textContent =
                "LightGBM did not improve on the baseline. The baseline model is retained.";
        } else {
            status.className = "badge text-bg-secondary";
            status.textContent = "Not evaluated";
            decision.textContent =
                "LightGBM evaluation is unavailable. The baseline model is retained.";
        }
    }

    function renderSummary(report) {
        $("selectedCategoryTitle").textContent = `Category: ${report.category}`;
        $("baselineWape").textContent = formatPercent(report.baseline_wape);
        $("modelWape").textContent = formatPercent(report.model_wape);
        $("selectedModel").textContent = formatModel(report.selected_model);

        let reduction = null;

        if (report.model_wape !== null && report.baseline_wape > 0) {
            reduction = (
                (report.baseline_wape - report.model_wape) /
                report.baseline_wape
            ) * 100;
        }

        $("errorReduction").textContent = formatPercent(reduction);

        $("holdoutWeeks").textContent = `${report.holdout_weeks} weeks`;
        $("recordsEvaluated").textContent =
            numberFormatter.format(report.records_evaluated);
        $("accuracyRunId").textContent = report.run_id;

        renderDecision(report);
    }

    function renderChart(report) {
        destroyChart();

        if (typeof Chart === "undefined") {
            chartMessage.textContent =
                "Chart unavailable. Refer to the accuracy summary for values.";
            chartMessage.hidden = false;
            return;
        }

        const styles = getComputedStyle(document.documentElement);
        const primary = styles.getPropertyValue("--app-primary").trim();
        const muted = styles.getPropertyValue("--app-muted").trim();
        const text = styles.getPropertyValue("--app-text").trim();
        const border = styles.getPropertyValue("--app-border").trim();

        const labels = ["Baseline"];
        const values = [report.baseline_wape];
        const colors = [muted];

        if (report.model_wape !== null) {
            labels.push("LightGBM");
            values.push(report.model_wape);
            colors.push(primary);
        }

        chartSection.hidden = false;

        try {
            accuracyChart = new Chart($("accuracyChart"), {
                type: "bar",
                data: {
                    labels,
                    datasets: [{
                        label: "WAPE",
                        data: values,
                        backgroundColor: colors,
                        borderRadius: 6,
                        maxBarThickness: 100
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: !window.matchMedia(
                        "(prefers-reduced-motion: reduce)"
                    ).matches,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: context =>
                                    `WAPE: ${formatPercent(context.parsed.y)}`
                            }
                        }
                    },
                    scales: {
                        x: {
                            ticks: { color: text },
                            grid: { display: false }
                        },
                        y: {
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: "WAPE (%)",
                                color: text
                            },
                            ticks: {
                                color: text,
                                callback: value => `${value}%`
                            },
                            grid: { color: border }
                        }
                    }
                }
            });
        } catch (error) {
            Chart.getChart($("accuracyChart"))?.destroy();
            chartSection.hidden = true;
            chartMessage.textContent =
                "Unable to display chart. Accuracy values remain available.";
            chartMessage.hidden = false;
            console.warn("Accuracy chart:", error);
        }
    }

    async function loadAccuracy() {
        if (loading || !form.reportValidity()) return;

        const category = categorySelect.value;

        if (!categories.includes(category)) {
            showMessage("warning", "Select a valid category.");
            return;
        }

        const version = ++requestVersion;

        clearResults();
        setLoading(true);
        showMessage("info", "Loading forecast accuracy...");

        try {
            const params = new URLSearchParams({ category });
            const data = await RetailFlowAPI.get(`/accuracy?${params}`);

            if (version !== requestVersion) return;

            currentReport = validateReport(data, category);

            renderSummary(currentReport);
            results.hidden = false;
            renderChart(currentReport);

            showMessage("success", `Accuracy report loaded for ${category}.`);

        } catch (error) {
            if (version !== requestVersion) return;

            clearResults();

            if (error.status === 404) {
                showMessage("warning",
                    "No completed accuracy report is available for this category.");
            } else {
                showMessage("danger",
                    error.message || "Unable to load forecast accuracy.");
            }
        } finally {
            if (version === requestVersion) {
                setLoading(false);
            }
        }
    }

    form.addEventListener("submit", event => {
        event.preventDefault();
        loadAccuracy();
    });

    categorySelect.addEventListener("change", () => {
        requestVersion++;
        clearResults();
        setLoading(false);
        showMessage("info", "Click View Accuracy to load the selected category.");
    });

    retryButton.addEventListener("click", loadCategories);

    // Redraw the chart when the active theme changes.
    const themeObserver = new MutationObserver(() => {
        if (currentReport) renderChart(currentReport);
    });

    themeObserver.observe(document.documentElement, {
        attributes: true,
        attributeFilter: ["data-bs-theme"]
    });

    loadCategories();
});
