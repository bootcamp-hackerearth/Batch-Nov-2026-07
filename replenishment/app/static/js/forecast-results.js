
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);

    const form = $("forecastResultsForm");
    const skuSelect = $("forecastSku");
    const storeSelect = $("forecastStore");
    const searchInput = $("forecastSearch");
    const categorySelect = $("forecastCategory");
    const clearButton = $("clearForecastFilters");
    const searchStatus = $("productSearchStatus");

    const viewButton = $("viewForecastButton");
    const spinner = $("resultsSpinner");
    const buttonLabel = $("viewForecastLabel");
    const retryButton = $("retryLookups");

    const message = $("resultsMessage");
    const content = $("forecastResultsContent");
    const tableBody = $("forecastTableBody");
    const chartSection = $("forecastChartSection");
    const chartCanvas = $("forecastChart");
    const chartMessage = $("chartMessage");
    const storeHelp = $("forecastStoreHelp");

    let products = [];
    let stores = [];
    let lookupsReady = false;
    let loading = false;
    let loadingLookups = false;
    let searching = false;

    let requestVersion = 0;
    let searchVersion = 0;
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

    function showMessage(text, type = "info") {
        message.className = `alert alert-${type} mt-3 mb-0`;
        message.textContent = text;
        message.hidden = !text;
    }

    function showSearchStatus(text, error = false) {
        searchStatus.textContent = text;
        searchStatus.className = error
            ? "small text-danger"
            : "small app-muted";
    }

    function formatNumber(value) {
        return numberFormatter.format(value);
    }

    function formatDate(value) {
        return dateFormatter.format(new Date(`${value}T00:00:00Z`));
    }

    function formatModel(value) {
        const models = {
            baseline: "Baseline",
            lightgbm: "LightGBM"
        };
        return models[value] || value;
    }

    function createOption(value, label) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = label;
        return option;
    }

    function updateControls() {
        searchInput.disabled = !lookupsReady;
        categorySelect.disabled = !lookupsReady;

        clearButton.disabled = !lookupsReady ||
            (!searchInput.value && !categorySelect.value);

        skuSelect.disabled = !lookupsReady ||
            searching || !products.length;

        viewButton.disabled = !lookupsReady ||
            loading || searching || !products.length ||
            !skuSelect.value || !storeSelect.value;

        spinner.hidden = !loading;
        buttonLabel.textContent = loading
            ? "Loading forecasts..."
            : "View Forecast";
    }

    function destroyChart() {
        if (forecastChart) {
            forecastChart.destroy();
            forecastChart = null;
        }
        chartSection.hidden = true;
        chartMessage.hidden = true;
    }

    function clearResults() {
        displayedForecasts = [];
        tableBody.replaceChildren();
        destroyChart();
        content.hidden = true;
    }

    function invalidateResults() {
        requestVersion++;
        loading = false;
        clearResults();
        updateControls();

        showMessage(
            "Select a product and store, then click View Forecast."
        );
    }

    function syncWorkspaceStore(storeId) {
        if (!lookupsReady) return;

        const matchingStore = stores.find(
            store => store.store_id === storeId
        );

        if (matchingStore) {
            storeSelect.value = storeId;
            storeSelect.disabled = true;
            storeHelp.textContent = "Using the selected workspace store.";
        } else {
            storeSelect.disabled = !stores.length;
            storeHelp.textContent = "Select a store to view its forecast.";
        }
    }

    function validateProducts(data) {
        if (!Array.isArray(data) || !data.every(product =>
            product &&
            typeof product.sku_id === "string" &&
            typeof product.product_name === "string"
        )) {
            throw new Error("Invalid product response.");
        }
    }

    function renderProductOptions(data) {
        products = data;

        skuSelect.replaceChildren(
            createOption("", products.length
                ? "Select product"
                : "No matching products")
        );

        products.forEach(product => {
            skuSelect.appendChild(createOption(
                product.sku_id,
                `${product.sku_id} - ${product.product_name}`
            ));
        });

        const count = products.length;

        showSearchStatus(
            `${formatNumber(count)} matching ${count === 1 ? "product" : "products"}`
        );

        updateControls();
    }

    // Initial products, stores and categories
    async function loadLookups() {
        if (loadingLookups) return;

        loadingLookups = true;
        lookupsReady = false;
        searching = false;
        searchVersion++;

        debouncedSearch.cancel();
        invalidateResults();

        storeSelect.disabled = true;
        retryButton.hidden = true;

        skuSelect.replaceChildren(
            createOption("", "Loading products...")
        );

        storeSelect.replaceChildren(
            createOption("", "Loading stores...")
        );

        categorySelect.replaceChildren(
            createOption("", "All categories")
        );

        showSearchStatus("Loading products...");
        showMessage("Loading products, stores and categories...");
        updateControls();

        try {
            const [skuData, storeData, categoryData] = await Promise.all([
                RetailFlowAPI.get("/skus"),
                RetailFlowAPI.get("/stores"),
                RetailFlowAPI.get("/categories")
            ]);

            validateProducts(skuData);

            if (!Array.isArray(storeData) ||
                !storeData.every(store =>
                    store &&
                    typeof store.store_id === "string" &&
                    typeof store.store_name === "string"
                ) ||
                !Array.isArray(categoryData) ||
                !categoryData.every(category =>
                    typeof category === "string"
                )) {
                throw new Error("Invalid store or category response.");
            }

            stores = storeData;
            searchInput.value = "";

            categoryData.forEach(category => {
                categorySelect.appendChild(
                    createOption(category, category)
                );
            });

            storeSelect.replaceChildren(
                createOption("", "Select store")
            );

            stores.forEach(store => {
                storeSelect.appendChild(createOption(
                    store.store_id,
                    `${store.store_name} (${store.store_id})`
                ));
            });

            lookupsReady = true;
            renderProductOptions(skuData);

            syncWorkspaceStore(
                RetailFlowLayout.getSelectedStore()
            );

            if (!products.length || !stores.length) {
                showMessage(
                    "Products and stores must be available before viewing forecasts.",
                    "warning"
                );
                retryButton.hidden = false;
            } else {
                showMessage(
                    "Select a product and store to view forecast results."
                );
            }
        } catch (error) {
            products = [];
            stores = [];

            skuSelect.replaceChildren(
                createOption("", "Products unavailable")
            );

            storeSelect.replaceChildren(
                createOption("", "Stores unavailable")
            );

            showSearchStatus("Unable to load products.", true);
            showMessage(`Unable to load options: ${error.message}`, "danger");

            retryButton.hidden = false;
        } finally {
            loadingLookups = false;
            updateControls();
        }
    }

    // Invalidate old searches as soon as a filter changes.
    function prepareProductSearch() {
        searchVersion++;
        searching = true;
        products = [];

        invalidateResults();

        skuSelect.replaceChildren(
            createOption("", "Searching products...")
        );

        retryButton.hidden = true;
        showSearchStatus("Searching products...");
        showMessage("Searching for matching products...");
        updateControls();
    }

    // Retrieve matching products from the backend.
    async function searchProducts() {
        if (!lookupsReady) return;

        const currentSearch = ++searchVersion;
        const params = new URLSearchParams();

        const search = searchInput.value.trim();
        const category = categorySelect.value;

        if (search) params.set("search", search);
        if (category) params.set("category", category);

        const endpoint = params.toString()
            ? `/skus?${params.toString()}`
            : "/skus";

        searching = true;
        updateControls();

        try {
            const data = await RetailFlowAPI.get(endpoint);

            // Ignore responses belonging to an older search.
            if (currentSearch !== searchVersion) return;

            validateProducts(data);
            renderProductOptions(data);

            if (!products.length) {
                showMessage(
                    "No matching products. Try another search or clear the filters.",
                    "warning"
                );
            } else if (!stores.length) {
                showMessage("No stores are available.", "warning");
                retryButton.hidden = false;
            } else {
                showMessage(
                    "Select a matching product and store to view forecasts."
                );
            }
        } catch (error) {
            if (currentSearch !== searchVersion) return;

            products = [];
            skuSelect.replaceChildren(
                createOption("", "Products unavailable")
            );

            showSearchStatus("Product search failed.", true);
            showMessage(
                `Unable to search products: ${error.message}`,
                "danger"
            );

            retryButton.hidden = false;
        } finally {
            if (currentSearch === searchVersion) {
                searching = false;
                updateControls();
            }
        }
    }

    const debouncedSearch = RetailFlowUtils.debounce(
        searchProducts, 300
    );

    // Validate forecast records before rendering.
    function validateForecasts(data) {
        if (!Array.isArray(data)) {
            throw new Error("Invalid forecast response.");
        }

        const valid = data.every(record =>
            record &&
            typeof record.week_start === "string" &&
            /^\d{4}-\d{2}-\d{2}$/.test(record.week_start) &&
            Number.isFinite(Date.parse(`${record.week_start}T00:00:00Z`)) &&
            typeof record.model === "string" &&
            Number.isFinite(record.units) &&
            record.units >= 0 &&
            typeof record.provisional === "boolean"
        );

        if (!valid) {
            throw new Error("Forecast response contains invalid records.");
        }
    }

    function appendCell(row, value, className = "") {
        const cell = document.createElement("td");
        cell.textContent = value;
        if (className) cell.className = className;
        row.appendChild(cell);
    }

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

    function renderSummary(records, product, store) {
        const totalUnits = records.reduce(
            (total, record) => total + record.units, 0
        );

        const models = [...new Set(
            records.map(record => record.model)
        )];

        $("selectedForecastTitle").textContent =
            `${product.product_name} (${product.sku_id}) - ${store.store_name}`;

        $("totalForecastUnits").textContent = formatNumber(totalUnits);

        $("forecastWeekCount").textContent = new Set(
            records.map(record => record.week_start)
        ).size;

        $("forecastModel").textContent =
            models.map(formatModel).join(", ");
    }

    function renderChart(records) {
        destroyChart();

        if (typeof Chart === "undefined") {
            chartMessage.textContent =
                "Chart unavailable. Forecast values are available in the table.";
            chartMessage.hidden = false;
            return;
        }

        const styles = getComputedStyle(document.documentElement);

        const primaryColor =
            styles.getPropertyValue("--app-primary").trim() || "#0f766e";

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
                    labels: records.map(record => formatDate(record.week_start)),
                    datasets: [{
                        label: "Forecast units",
                        data: records.map(record => record.units),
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
                        legend: { display: false },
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
                            grid: { display: false }
                        },
                        y: {
                            beginAtZero: true,
                            ticks: { color: textColor },
                            grid: { color: borderColor },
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

    // Retrieve forecasts for the selected product and store.
    async function loadForecasts() {
        if (!lookupsReady || loading || searching) return;
        if (!form.reportValidity()) return;

        const skuId = skuSelect.value;
        const storeId = storeSelect.value;

        const product = products.find(item => item.sku_id === skuId);
        const store = stores.find(item => item.store_id === storeId);

        if (!product || !store) {
            showMessage("Please select a valid product and store.", "warning");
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

            if (currentRequest !== requestVersion) return;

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

            renderSummary(displayedForecasts, product, store);
            renderTable(displayedForecasts, product, store);

            content.hidden = false;
            renderChart(displayedForecasts);

            showMessage(
                `${records.length} forecast records loaded successfully.`,
                "success"
            );
        } catch (error) {
            if (currentRequest !== requestVersion) return;

            clearResults();
            showMessage(`Unable to load forecasts: ${error.message}`, "danger");
        } finally {
            if (currentRequest === requestVersion) {
                loading = false;
                updateControls();
            }
        }
    }

    // Debounced text search
    searchInput.addEventListener("input", () => {
        prepareProductSearch();
        debouncedSearch();
    });

    // Category filtering executes immediately.
    categorySelect.addEventListener("change", () => {
        debouncedSearch.cancel();
        prepareProductSearch();
        searchProducts();
    });

    // Reset product search and category filters.
    clearButton.addEventListener("click", () => {
        debouncedSearch.cancel();
        searchInput.value = "";
        categorySelect.value = "";

        prepareProductSearch();
        searchProducts();
    });

    form.addEventListener("submit", event => {
        event.preventDefault();
        loadForecasts();
    });

    skuSelect.addEventListener("change", invalidateResults);
    storeSelect.addEventListener("change", invalidateResults);

    document.addEventListener("retailflow:storechange", event => {
        if (!lookupsReady) return;

        syncWorkspaceStore(event.detail.storeId);
        invalidateResults();

        if (searching) {
            showMessage("Searching for matching products...");
        }
    });

    const themeObserver = new MutationObserver(() => {
        if (displayedForecasts.length && !content.hidden) {
            renderChart(displayedForecasts);
        }
    });

    themeObserver.observe(document.documentElement, {
        attributes: true,
        attributeFilter: ["data-bs-theme"]
    });

    retryButton.addEventListener("click", () => {
        if (!lookupsReady || !stores.length) {
            loadLookups();
        } else {
            debouncedSearch.cancel();
            prepareProductSearch();
            searchProducts();
        }
    });

    loadLookups();
});
