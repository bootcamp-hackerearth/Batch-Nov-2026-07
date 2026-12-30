
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const form = document.getElementById("forecastResultsForm");
    const skuSelect = document.getElementById("forecastSku");
    const storeSelect = document.getElementById("forecastStore");

    const viewButton = document.getElementById("viewForecastButton");
    const spinner = document.getElementById("resultsSpinner");
    const buttonLabel = document.getElementById("viewForecastLabel");
    const retryButton = document.getElementById("retryLookups");

    const message = document.getElementById("resultsMessage");
    const content = document.getElementById("forecastResultsContent");
    const tableBody = document.getElementById("forecastTableBody");

    const chartSection = document.getElementById("forecastChartSection");
    const chartCanvas = document.getElementById("forecastChart");
    const chartMessage = document.getElementById("chartMessage");
    const storeHelp = document.getElementById("forecastStoreHelp");

    let products = [];
    let stores = [];

    let lookupsReady = false;
    let loading = false;
    let loadingLookups = false;

    let requestVersion = 0;
    let forecastChart = null;
    let displayedForecasts = [];

    const numberFormatter = new Intl.NumberFormat("en-IN", {
        maximumFractionDigits: 2
    });

    const dateFormatter = new Intl.DateTimeFormat("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        timeZone: "UTC"
    });


    // Display feedback messages
    function showMessage(text, type = "info") {

        message.className = `alert alert-${type} mt-3 mb-0`;
        message.textContent = text;
        message.hidden = !text;

    }


    // Format forecast units
    function formatNumber(value) {

        return numberFormatter.format(value);

    }


    // Format ISO dates without timezone shifts
    function formatDate(value) {

        return dateFormatter.format(
            new Date(`${value}T00:00:00Z`)
        );

    }


    // Format model names for display
    function formatModel(value) {

        const models = {
            baseline: "Baseline",
            lightgbm: "LightGBM"
        };

        return models[value] || value;

    }


    // Create dropdown options safely
    function createOption(value, label) {

        const option = document.createElement("option");

        option.value = value;
        option.textContent = label;

        return option;

    }


    // Update button and loading state
    function updateControls() {

        viewButton.disabled = !lookupsReady || loading;

        spinner.hidden = !loading;

        buttonLabel.textContent = loading
            ? "Loading forecasts..."
            : "View Forecast";

    }


    // Remove an existing chart
    function destroyChart() {

        if (forecastChart) {

            forecastChart.destroy();
            forecastChart = null;

        }

        chartSection.hidden = true;
        chartMessage.hidden = true;

    }


    // Clear previous results
    function clearResults() {

        displayedForecasts = [];

        tableBody.replaceChildren();

        destroyChart();

        content.hidden = true;

    }


    // Invalidate old results when filters change
    function invalidateResults() {

        requestVersion++;

        loading = false;

        clearResults();

        updateControls();

        showMessage(
            "Select a product and store, then click View Forecast."
        );

    }


    // Apply the workspace store to the results filter
    function syncWorkspaceStore(storeId) {

        if (!lookupsReady) {

            return;

        }

        const matchingStore = stores.find(
            store => store.store_id === storeId
        );

        if (matchingStore) {

            storeSelect.value = storeId;
            storeSelect.disabled = true;

            storeHelp.textContent =
                "Using the selected workspace store.";

        } else {

            storeSelect.disabled = false;

            storeHelp.textContent =
                "Select a store to view its forecast.";

        }

    }


    // Load products and stores from the backend
    async function loadLookups() {

        if (loadingLookups) {

            return;

        }

        loadingLookups = true;
        lookupsReady = false;

        skuSelect.disabled = true;
        storeSelect.disabled = true;
        retryButton.hidden = true;

        skuSelect.replaceChildren(
            createOption("", "Loading products...")
        );

        storeSelect.replaceChildren(
            createOption("", "Loading stores...")
        );

        updateControls();

        showMessage("Loading products and stores...");

        try {

            const [skuData, storeData] = await Promise.all([

                RetailFlowAPI.get("/skus"),
                RetailFlowAPI.get("/stores")

            ]);

            if (
                !Array.isArray(skuData) ||
                !Array.isArray(storeData)
            ) {

                throw new Error("Invalid product or store response.");

            }

            products = skuData;
            stores = storeData;

            skuSelect.replaceChildren(
                createOption("", "Select product")
            );

            storeSelect.replaceChildren(
                createOption("", "Select store")
            );

            products.forEach(product => {

                skuSelect.appendChild(
                    createOption(
                        product.sku_id,
                        `${product.sku_id} - ${product.product_name}`
                    )
                );

            });

            stores.forEach(store => {

                storeSelect.appendChild(
                    createOption(
                        store.store_id,
                        `${store.store_name} (${store.store_id})`
                    )
                );

            });

            if (!products.length || !stores.length) {

                showMessage(
                    "Products and stores must be available before viewing forecasts.",
                    "warning"
                );

                retryButton.hidden = false;

                return;

            }

            lookupsReady = true;

            skuSelect.disabled = false;
            storeSelect.disabled = false;

            syncWorkspaceStore(
                RetailFlowLayout.getSelectedStore()
            );

            showMessage(
                "Select a product and store to view forecast results."
            );

        } catch (error) {

            skuSelect.replaceChildren(
                createOption("", "Products unavailable")
            );

            storeSelect.replaceChildren(
                createOption("", "Stores unavailable")
            );

            showMessage(
                `Unable to load options: ${error.message}`,
                "danger"
            );

            retryButton.hidden = false;

        } finally {

            loadingLookups = false;

            updateControls();

        }

    }


    // Validate the forecast API response
    function validateForecasts(data) {

        if (!Array.isArray(data)) {

            throw new Error("Invalid forecast response.");

        }

        const valid = data.every(record =>

            record &&
            typeof record.week_start === "string" &&
            /^\d{4}-\d{2}-\d{2}$/.test(record.week_start) &&
            Number.isFinite(
                Date.parse(`${record.week_start}T00:00:00Z`)
            ) &&
            typeof record.model === "string" &&
            Number.isFinite(record.units) &&
            record.units >= 0 &&
            typeof record.provisional === "boolean"

        );

        if (!valid) {

            throw new Error("Forecast response contains invalid records.");

        }

    }


    // Add a normal table cell
    function appendCell(row, value, className = "") {

        const cell = document.createElement("td");

        cell.textContent = value;

        if (className) {

            cell.className = className;

        }

        row.appendChild(cell);

    }


    // Add a provisional status badge
    function appendProvisionalCell(row, provisional) {

        const cell = document.createElement("td");
        const badge = document.createElement("span");

        badge.className = provisional
            ? "badge text-bg-warning"
            : "badge text-bg-secondary";

        badge.textContent = provisional ? "Yes" : "No";

        cell.appendChild(badge);
        row.appendChild(cell);

    }


    // Render forecast table
    function renderTable(records, product, store) {

        const fragment = document.createDocumentFragment();

        records.forEach(record => {

            const row = document.createElement("tr");

            appendCell(row, product.sku_id);
            appendCell(row, product.product_name);
            appendCell(row, store.store_name);
            appendCell(row, formatDate(record.week_start), "text-nowrap");
            appendCell(row, formatModel(record.model));
            appendCell(row, formatNumber(record.units), "text-end");

            appendProvisionalCell(row, record.provisional);

            fragment.appendChild(row);

        });

        tableBody.replaceChildren(fragment);

    }


    // Render summary cards
    function renderSummary(records, product, store) {

        const totalUnits = records.reduce(
            (total, record) => total + record.units,
            0
        );

        const models = [
            ...new Set(records.map(record => record.model))
        ];

        document.getElementById("selectedForecastTitle")
            .textContent =
                `${product.product_name} (${product.sku_id}) - ${store.store_name}`;

        document.getElementById("totalForecastUnits")
            .textContent = formatNumber(totalUnits);

        document.getElementById("forecastWeekCount")
            .textContent = new Set(
                records.map(record => record.week_start)
            ).size;

        document.getElementById("forecastModel")
            .textContent = models.map(formatModel).join(", ");

    }


    // Render forecast line chart
    function renderChart(records) {

        destroyChart();

        // Keep the table available if the CDN fails
        if (typeof Chart === "undefined") {

            chartMessage.textContent =
                "Chart unavailable. Forecast values are available in the table.";

            chartMessage.hidden = false;

            return;

        }

        const styles = getComputedStyle(
            document.documentElement
        );

        const primaryColor =
            styles.getPropertyValue("--app-primary").trim() ||
            "#0f766e";

        const textColor =
            styles.getPropertyValue("--app-text").trim() ||
            styles.getPropertyValue("--bs-body-color").trim();

        const borderColor =
            styles.getPropertyValue("--app-border").trim() ||
            styles.getPropertyValue("--bs-border-color").trim();

        chartSection.hidden = false;

        try {

            forecastChart = new Chart(chartCanvas, {

                type: "line",

                data: {

                    labels: records.map(
                        record => formatDate(record.week_start)
                    ),

                    datasets: [{

                        label: "Forecast units",

                        data: records.map(
                            record => record.units
                        ),

                        borderColor: primaryColor,
                        backgroundColor: primaryColor,

                        borderWidth: 2,
                        pointRadius: 4,
                        pointHoverRadius: 6,

                        tension: 0.2,
                        fill: false

                    }]

                },

                options: {

                    responsive: true,
                    maintainAspectRatio: false,

                    interaction: {
                        mode: "index",
                        intersect: false
                    },

                    plugins: {

                        legend: {
                            display: false
                        },

                        tooltip: {

                            callbacks: {

                                label: context =>
                                    `Forecast: ${formatNumber(context.parsed.y)} units`

                            }

                        }

                    },

                    scales: {

                        x: {

                            ticks: {
                                color: textColor,
                                maxRotation: 45,
                                minRotation: 0
                            },

                            grid: {
                                display: false
                            }

                        },

                        y: {

                            beginAtZero: true,

                            ticks: {
                                color: textColor
                            },

                            grid: {
                                color: borderColor
                            },

                            title: {
                                display: true,
                                text: "Forecast units",
                                color: textColor
                            }

                        }

                    }

                }

            });

        } catch (error) {

            Chart.getChart(chartCanvas)?.destroy();

            destroyChart();

            chartMessage.textContent =
                "Unable to display the chart. Forecast values remain available in the table.";

            chartMessage.hidden = false;

            console.warn("Forecast chart error:", error);

        }

    }


    // Retrieve forecasts for the selected product and store
    async function loadForecasts() {

        if (!lookupsReady || loading) {

            return;

        }

        if (!form.reportValidity()) {

            return;

        }

        const skuId = skuSelect.value;
        const storeId = storeSelect.value;

        const product = products.find(
            item => item.sku_id === skuId
        );

        const store = stores.find(
            item => item.store_id === storeId
        );

        if (!product || !store) {

            showMessage(
                "Please select a valid product and store.",
                "warning"
            );

            return;

        }

        const currentRequest = ++requestVersion;

        clearResults();

        loading = true;

        updateControls();

        showMessage("Loading forecast results...");

        try {

            const params = new URLSearchParams({

                sku_id: skuId,
                store_id: storeId

            });

            const records = await RetailFlowAPI.get(
                `/forecasts?${params.toString()}`
            );

            // Ignore responses from outdated filter selections
            if (currentRequest !== requestVersion) {

                return;

            }

            validateForecasts(records);

            if (!records.length) {

                showMessage(
                    "No completed forecast is available for this product and store.",
                    "warning"
                );

                return;

            }

            displayedForecasts = [...records].sort(
                (a, b) => a.week_start.localeCompare(b.week_start)
            );

            renderSummary(
                displayedForecasts,
                product,
                store
            );

            renderTable(
                displayedForecasts,
                product,
                store
            );

            content.hidden = false;

            renderChart(displayedForecasts);

            showMessage(
                `${records.length} forecast records loaded successfully.`,
                "success"
            );

        } catch (error) {

            if (currentRequest !== requestVersion) {

                return;

            }

            clearResults();

            showMessage(
                `Unable to load forecasts: ${error.message}`,
                "danger"
            );

        } finally {

            if (currentRequest === requestVersion) {

                loading = false;

                updateControls();

            }

        }

    }


    // Handle result form submission
    form.addEventListener("submit", event => {

        event.preventDefault();

        loadForecasts();

    });


    // Clear outdated results when filters change
    skuSelect.addEventListener("change", invalidateResults);

    storeSelect.addEventListener("change", invalidateResults);


    // Synchronize with the global store selector
    document.addEventListener(
        "retailflow:storechange",
        event => {

            if (!lookupsReady) {

                return;

            }

            syncWorkspaceStore(event.detail.storeId);

            invalidateResults();

        }
    );


    // Update chart colors when the theme changes
    const themeObserver = new MutationObserver(() => {

        if (displayedForecasts.length && !content.hidden) {

            renderChart(displayedForecasts);

        }

    });

    themeObserver.observe(document.documentElement, {

        attributes: true,
        attributeFilter: ["data-bs-theme"]

    });


    // Retry product and store loading
    retryButton.addEventListener("click", loadLookups);


    // Initial page setup
    loadLookups();

});
