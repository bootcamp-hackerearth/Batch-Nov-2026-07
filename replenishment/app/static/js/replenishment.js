
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);
    const form = $("recommendationForm");
    const statusSelect = $("recommendationStatus");
    const refreshButton = $("refreshRecommendations");
    const spinner = $("recommendationSpinner");
    const refreshLabel = $("refreshLabel");
    const message = $("recommendationMessage");
    const content = $("recommendationContent");
    const tableBody = $("recommendationTableBody");
    const scope = $("recommendationScope");

    let requestVersion = 0;
    let products = new Map();
    let stores = new Map();
    let lookupsReady = false;
    let lookupPromise = null;
    let selectedStore = "";

    const numberFormatter = new Intl.NumberFormat("en-IN");
    const currencyFormatter = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    });

    const statusDetails = {
        pending: ["Pending approval", "text-bg-warning"],
        auto_approved: ["Auto approved", "text-bg-success"],
        approved: ["Approved", "text-bg-success"],
        rejected: ["Rejected", "text-bg-danger"]
    };

    function showMessage(type, text) {
        message.className = `alert alert-${type} mb-0`;
        message.textContent = text;
        message.hidden = false;
    }

    function setLoading(loading) {
        refreshButton.disabled = loading;
        spinner.hidden = !loading;
        refreshLabel.textContent = loading ? "Loading..." : "Refresh";
    }

    function clearResults() {
        tableBody.replaceChildren();
        content.hidden = true;
        $("recommendationCount").textContent = "—";
        $("pendingCount").textContent = "—";
        $("totalOrderValue").textContent = "—";
    }

    async function loadLookups() {
        if (lookupsReady) return;

        if (!lookupPromise) {
            lookupPromise = Promise.all([
                RetailFlowAPI.get("/skus"),
                RetailFlowAPI.get("/stores")
            ]).then(([productList, storeList]) => {
                if (!Array.isArray(productList) || !Array.isArray(storeList)) {
                    throw new Error("Invalid product or store data");
                }

                products = new Map(
                    productList.map(product => [
                        product.sku_id, product.product_name
                    ])
                );

                stores = new Map(
                    storeList.map(store => [
                        store.store_id, store.store_name
                    ])
                );

                lookupsReady = true;
            }).finally(() => {
                lookupPromise = null;
            });
        }

        await lookupPromise;
    }

    function updateScope() {
        const storeName = stores.get(selectedStore);

        scope.textContent = selectedStore
            ? `Showing recommendations for ${storeName || selectedStore}.`
            : "Showing recommendations for all stores.";
    }

    function validateRecommendations(records) {
        return Array.isArray(records) && records.every(record =>
            record &&
            typeof record.rec_id === "string" &&
            record.rec_id.length > 0 &&
            typeof record.sku_id === "string" &&
            typeof record.store_id === "string" &&
            Number.isInteger(record.order_qty) &&
            record.order_qty >= 0 &&
            Number.isFinite(record.order_value) &&
            record.order_value >= 0 &&
            Object.prototype.hasOwnProperty.call(statusDetails, record.status) &&
            Array.isArray(record.drivers) &&
            record.drivers.every(driver => typeof driver === "string")
        );
    }

    function createCell(value, className = "") {
        const cell = document.createElement("td");
        cell.textContent = value;
        cell.className = className;
        return cell;
    }

    function createStatusCell(status) {
        const cell = document.createElement("td");
        const badge = document.createElement("span");
        const [label, className] = statusDetails[status];

        badge.className = `badge ${className}`;
        badge.textContent = label;
        cell.appendChild(badge);

        return cell;
    }

    function createDriversCell(drivers) {
        const cell = document.createElement("td");

        if (!drivers.length) {
            cell.textContent = "Not available";
            return cell;
        }

        const details = document.createElement("details");
        const summary = document.createElement("summary");
        const list = document.createElement("ul");

        summary.textContent = `View drivers (${drivers.length})`;
        summary.className = "fw-medium";
        list.className = "mt-2 mb-0 ps-3";

        drivers.forEach(driver => {
            const item = document.createElement("li");
            item.className = "mb-1";
            item.textContent = driver;
            list.appendChild(item);
        });

        details.append(summary, list);
        cell.appendChild(details);
        return cell;
    }

    function renderSummary(records) {
        const pending = records.filter(
            record => record.status === "pending"
        ).length;

        const totalValue = records.reduce(
            (total, record) => total + record.order_value, 0
        );

        $("recommendationCount").textContent =
            numberFormatter.format(records.length);

        $("pendingCount").textContent =
            numberFormatter.format(pending);

        $("totalOrderValue").textContent =
            currencyFormatter.format(totalValue);
    }

    function renderTable(records) {
        const fragment = document.createDocumentFragment();

        records.forEach(record => {
            const row = document.createElement("tr");
            const productName = products.get(record.sku_id);
            const storeName = stores.get(record.store_id);

            row.append(
                createCell(record.sku_id),
                createCell(productName || "Name unavailable"),
                createCell(storeName
                    ? `${storeName} (${record.store_id})`
                    : record.store_id),
                createCell(
                    numberFormatter.format(record.order_qty),
                    "text-end"
                ),
                createCell(
                    currencyFormatter.format(record.order_value),
                    "text-end"
                ),
                createStatusCell(record.status),
                createDriversCell(record.drivers)
            );

            fragment.appendChild(row);
        });

        tableBody.replaceChildren(fragment);
    }

    async function loadRecommendations() {
        const version = ++requestVersion;
        const params = new URLSearchParams({
            status: statusSelect.value
        });

        if (selectedStore) {
            params.set("store_id", selectedStore);
        }

        clearResults();
        updateScope();
        setLoading(true);
        showMessage("info", "Loading recommendations...");

        try {
            await loadLookups();

            if (version !== requestVersion) return;

            updateScope();

            const records = await RetailFlowAPI.get(
                `/recommendations?${params}`
            );

            if (version !== requestVersion) return;

            if (!validateRecommendations(records)) {
                throw new Error("Invalid recommendation data");
            }

            renderSummary(records);

            if (!records.length) {
                showMessage(
                    "warning",
                    "No recommendations found for the selected filters."
                );
                return;
            }

            renderTable(records);
            content.hidden = false;

            showMessage(
                "success",
                `${records.length} recommendation(s) loaded successfully.`
            );
        } catch (error) {
            if (version !== requestVersion) return;

            clearResults();
            showMessage(
                "danger",
                `Unable to load recommendations. ${error.message}. Please retry.`
            );
        } finally {
            if (version === requestVersion) {
                setLoading(false);
            }
        }
    }

    form.addEventListener("submit", event => {
        event.preventDefault();
        loadRecommendations();
    });

    statusSelect.addEventListener("change", loadRecommendations);

    document.addEventListener("retailflow:storechange", event => {
        const storeId = event.detail.storeId || "";

        if (storeId === selectedStore) return;

        selectedStore = storeId;
        loadRecommendations();
    });

    selectedStore = RetailFlowLayout.getSelectedStore();
    loadRecommendations();
});
