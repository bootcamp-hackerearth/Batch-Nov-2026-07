
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);
    const form = $("recommendationForm");
    const statusSelect = $("recommendationStatus");
    const searchInput = $("recommendationSearch");
    const clearSearchButton = $("clearRecommendationSearch");
    const refreshButton = $("refreshRecommendations");
    const spinner = $("recommendationSpinner");
    const refreshIcon = $("refreshIcon");
    const refreshLabel = $("refreshLabel");
    const message = $("recommendationMessage");
    const content = $("recommendationContent");
    const tableBody = $("recommendationTableBody");
    const scope = $("recommendationScope");

    // Decision modal elements
    const modalElement = $("decisionModal");
    const decisionModal = new bootstrap.Modal(modalElement);
    const decisionForm = $("decisionForm");
    const reasonInput = $("decisionReason");
    const confirmButton = $("confirmDecision");
    const decisionError = $("decisionError");
    const notification = $("decisionNotification");

    let requestVersion = 0;
    let products = new Map();
    let stores = new Map();
    let lookupsReady = false;
    let lookupPromise = null;
    let selectedStore = "";
    let activeDecision = null;
    let decisionBusy = false;
    let decisionTrigger = null;
    let refreshAfterDecision = false;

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

    // Page messages and loading state
    function showMessage(type, text) {
        message.className = `alert alert-${type} mb-0`;
        message.textContent = text;
        message.hidden = false;
    }

    function showNotification(type, text) {
        notification.className = `alert alert-${type} mb-3`;
        notification.textContent = text;
        notification.hidden = false;
    }

    function setLoading(loading) {
        refreshButton.disabled = loading;
        spinner.hidden = !loading;
        refreshIcon.hidden = loading;
        refreshLabel.textContent = loading ? "Loading..." : "Refresh";
    }

    function updateSearchControls() {
        clearSearchButton.disabled = !searchInput.value;
    }

    function clearResults() {
        tableBody.replaceChildren();
        content.hidden = true;
        $("recommendationCount").textContent = "\u2014";
        $("pendingCount").textContent = "\u2014";
        $("totalOrderValue").textContent = "\u2014";
    }

    // Product and store lookup data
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

                products = new Map(productList.map(product => [
                    product.sku_id, product.product_name
                ]));

                stores = new Map(storeList.map(store => [
                    store.store_id, store.store_name
                ]));

                lookupsReady = true;
            }).finally(() => {
                lookupPromise = null;
            });
        }

        await lookupPromise;
    }

    function updateScope() {
        const storeName = stores.get(selectedStore);
        const search = searchInput.value.trim();

        let description = selectedStore
            ? `Showing recommendations for ${storeName || selectedStore}.`
            : "Showing recommendations for all stores.";

        if (search) {
            description += ` Search: "${search}".`;
        }

        scope.textContent = description;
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

    // Table rendering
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

        cell.className = "status-cell";
        badge.className = `badge ${className}`;
        badge.textContent = label;
        cell.appendChild(badge);
        return cell;
    }

    function createDriverControls(record, index) {
        const cell = document.createElement("td");

        if (!record.drivers.length) {
            cell.textContent = "Not available";
            return { cell, detailRow: null };
        }

        const detailId = `recommendationDrivers-${index}`;
        const detailRow = document.createElement("tr");
        detailRow.id = detailId;
        detailRow.className = "driver-detail-row";
        detailRow.hidden = true;

        const detailCell = document.createElement("td");
        detailCell.colSpan = 8;

        const panel = document.createElement("div");
        panel.className = "driver-panel";

        const heading = document.createElement("h3");
        heading.textContent = `Recommendation drivers \u2014 ${record.sku_id}`;

        const list = document.createElement("ul");
        list.className = "driver-list";

        record.drivers.forEach(driver => {
            const item = document.createElement("li");
            const icon = document.createElement("i");
            const text = document.createElement("span");

            icon.className = "bi bi-check-circle";
            icon.setAttribute("aria-hidden", "true");
            text.textContent = driver;
            item.append(icon, text);
            list.appendChild(item);
        });

        panel.append(heading, list);
        detailCell.appendChild(panel);
        detailRow.appendChild(detailCell);

        const button = document.createElement("button");
        button.type = "button";
        button.className = "btn btn-outline-secondary driver-toggle";
        button.setAttribute("aria-controls", detailId);

        const label = document.createElement("span");
        const icon = document.createElement("i");
        icon.setAttribute("aria-hidden", "true");

        function updateToggle(expanded) {
            detailRow.hidden = !expanded;
            button.setAttribute("aria-expanded", String(expanded));
            button.setAttribute(
                "aria-label",
                `${expanded ? "Hide" : "View"} drivers for ${record.sku_id}, ${record.store_id}, recommendation ${index + 1}`
            );
            label.textContent = `${expanded ? "Hide" : "View"} (${record.drivers.length})`;
            icon.className = expanded
                ? "bi bi-chevron-up ms-2"
                : "bi bi-chevron-down ms-2";
        }

        button.append(label, icon);
        button.addEventListener("click", () => updateToggle(detailRow.hidden));
        updateToggle(false);
        cell.appendChild(button);

        return { cell, detailRow };
    }

    // Approval and rejection buttons
    function createActionCell(record) {
        const cell = document.createElement("td");

        if (record.status !== "pending") {
            cell.textContent = "No actions";
            cell.className = "app-muted text-nowrap";
            return cell;
        }

        const actions = document.createElement("div");
        actions.className = "recommendation-actions";

        [
            ["approve", "Approve", "btn-outline-success", "bi-check-lg"],
            ["reject", "Reject", "btn-outline-danger", "bi-x-lg"]
        ].forEach(([decision, label, className, iconClass]) => {
            const button = document.createElement("button");
            button.type = "button";
            button.className = `btn ${className}`;
            button.setAttribute(
                "aria-label",
                `${label} recommendation ${record.rec_id} for ${record.sku_id}`
            );

            const icon = document.createElement("i");
            icon.className = `bi ${iconClass} me-1`;
            icon.setAttribute("aria-hidden", "true");

            button.append(icon, document.createTextNode(label));
            button.addEventListener("click", () => {
                openDecision(record, decision, button);
            });

            actions.appendChild(button);
        });

        cell.appendChild(actions);
        return cell;
    }

    function renderSummary(records) {
        const pending = records.filter(record =>
            record.status === "pending"
        ).length;

        const totalValue = records.reduce(
            (total, record) => total + record.order_value, 0
        );

        $("recommendationCount").textContent = numberFormatter.format(records.length);
        $("pendingCount").textContent = numberFormatter.format(pending);
        $("totalOrderValue").textContent = currencyFormatter.format(totalValue);
    }

    function renderTable(records) {
        const fragment = document.createDocumentFragment();

        records.forEach((record, index) => {
            const row = document.createElement("tr");
            const productName = products.get(record.sku_id);
            const storeName = stores.get(record.store_id);
            const { cell, detailRow } = createDriverControls(record, index);

            row.dataset.recId = record.rec_id;

            row.append(
                createCell(record.sku_id, "identifier-cell"),
                createCell(productName || "Name unavailable", "product-cell"),
                createCell(
                    storeName ? `${storeName} (${record.store_id})` : record.store_id,
                    "store-cell"
                ),
                createCell(numberFormatter.format(record.order_qty), "text-end numeric-cell"),
                createCell(currencyFormatter.format(record.order_value), "text-end numeric-cell"),
                createStatusCell(record.status),
                cell,
                createActionCell(record)
            );

            fragment.appendChild(row);

            if (detailRow) {
                fragment.appendChild(detailRow);
            }
        });

        tableBody.replaceChildren(fragment);
    }

    // Load recommendations using all active filters
    async function loadRecommendations() {
        debouncedSearch.cancel();

        const version = ++requestVersion;
        const search = searchInput.value.trim();

        const params = new URLSearchParams({
            status: statusSelect.value
        });

        if (selectedStore) {
            params.set("store_id", selectedStore);
        }

        if (search) {
            params.set("search", search);
        }

        clearResults();
        updateScope();
        updateSearchControls();
        setLoading(true);
        showMessage("info", "Loading recommendations...");

        try {
            await loadLookups();

            if (version !== requestVersion) return;

            updateScope();

            const records = await RetailFlowAPI.get(`/recommendations?${params}`);

            // Ignore outdated API responses.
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

            const count = records.length;
            showMessage(
                "success",
                `${count} ${count === 1 ? "recommendation" : "recommendations"} loaded successfully.`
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

    // Shared debounce utility
    const debouncedSearch = RetailFlowUtils.debounce(
        loadRecommendations, 300
    );

    function prepareSearch() {
        // Invalidate existing requests immediately, before the debounce delay.
        requestVersion++;

        notification.hidden = true;
        clearResults();
        updateScope();
        updateSearchControls();
        setLoading(true);

        showMessage("info", "Searching recommendations...");
    }

    // Decision modal
    function openDecision(record, decision, trigger) {
        if (decisionBusy || activeDecision || record.status !== "pending") return;

        activeDecision = { record, decision };
        decisionTrigger = trigger;
        refreshAfterDecision = false;

        const rejecting = decision === "reject";
        const storeName = stores.get(record.store_id);

        decisionForm.reset();
        decisionError.hidden = true;
        reasonInput.classList.remove("is-invalid");
        reasonInput.removeAttribute("aria-invalid");

        $("decisionModalTitle").textContent = rejecting
            ? "Reject recommendation?"
            : "Approve recommendation?";

        $("decisionRecId").textContent = record.rec_id;
        $("decisionSku").textContent = record.sku_id;
        $("decisionProduct").textContent = products.get(record.sku_id) || "Name unavailable";
        $("decisionStore").textContent = storeName
            ? `${storeName} (${record.store_id})`
            : record.store_id;
        $("decisionQuantity").textContent = numberFormatter.format(record.order_qty);
        $("decisionValue").textContent = currencyFormatter.format(record.order_value);

        $("decisionReasonGroup").hidden = !rejecting;
        reasonInput.required = rejecting;
        reasonInput.disabled = !rejecting;

        confirmButton.className = rejecting
            ? "btn btn-danger"
            : "btn btn-primary";

        $("decisionWarning").textContent =
            "This decision will finalize the recommendation status.";

        setDecisionBusy(false);
        decisionModal.show();
    }

    function setDecisionBusy(busy) {
        decisionBusy = busy;

        confirmButton.disabled = busy;
        $("decisionCancel").disabled = busy;
        $("decisionClose").disabled = busy;
        $("decisionSpinner").hidden = !busy;

        const rejecting = activeDecision?.decision === "reject";
        reasonInput.disabled = busy || !rejecting;

        $("confirmDecisionLabel").textContent = busy
            ? "Submitting..."
            : rejecting ? "Confirm rejection" : "Confirm approval";
    }

    function showDecisionError(text) {
        decisionError.textContent = text;
        decisionError.hidden = false;
    }

    // Submit decision to backend
    async function submitDecision(event) {
        event.preventDefault();

        if (!activeDecision || decisionBusy) return;

        const { record, decision } = activeDecision;
        const reason = reasonInput.value.trim();

        decisionError.hidden = true;

        if (decision === "reject" && (!reason || reason.length > 255)) {
            reasonInput.classList.add("is-invalid");
            reasonInput.setAttribute("aria-invalid", "true");
            reasonInput.focus();
            return;
        }

        const payload = { decision };

        if (decision === "reject") {
            payload.reason = reason;
        }

        setDecisionBusy(true);

        try {
            const result = await RetailFlowAPI.post(
                `/recommendations/${encodeURIComponent(record.rec_id)}/decision`,
                payload
            );

            const expectedStatus = decision === "approve" ? "approved" : "rejected";

            if (result?.status !== expectedStatus) {
                throw new Error("Unexpected decision response");
            }

            showNotification(
                "success",
                `Recommendation for ${record.sku_id} successfully ${expectedStatus}.`
            );

            refreshAfterDecision = true;
            setDecisionBusy(false);
            decisionModal.hide();
        } catch (error) {
            setDecisionBusy(false);

            if (error.status === 409 || error.status === 404) {
                showNotification(
                    "warning",
                    "This recommendation is no longer available for a decision. The list has been requested again."
                );

                refreshAfterDecision = true;
                decisionModal.hide();
                return;
            }

            if (!error.status || error.status >= 500) {
                showNotification(
                    "warning",
                    "The decision result could not be confirmed. Check the refreshed status before trying again."
                );

                refreshAfterDecision = true;
                decisionModal.hide();
                return;
            }

            showDecisionError(error.message);
        }
    }

    // Modal events
    decisionForm.addEventListener("submit", submitDecision);

    reasonInput.addEventListener("input", () => {
        reasonInput.classList.remove("is-invalid");
        reasonInput.removeAttribute("aria-invalid");
        decisionError.hidden = true;
    });

    modalElement.addEventListener("shown.bs.modal", () => {
        if (activeDecision?.decision === "reject") {
            reasonInput.focus();
        } else {
            $("decisionCancel").focus();
        }
    });

    modalElement.addEventListener("hide.bs.modal", event => {
        if (decisionBusy) {
            event.preventDefault();
        }
    });

   modalElement.addEventListener("hidden.bs.modal", () => {
    const trigger = decisionTrigger;
    const shouldRefresh = refreshAfterDecision;

    activeDecision = null;
    decisionTrigger = null;
    refreshAfterDecision = false;

    decisionForm.reset();
    decisionError.hidden = true;
    reasonInput.classList.remove("is-invalid");
    reasonInput.removeAttribute("aria-invalid");

    if (shouldRefresh) {
        if (statusSelect.disabled) {
            searchInput.focus();
        } else {
            statusSelect.focus();
        }

        loadRecommendations();

        document.dispatchEvent(
            new CustomEvent("retailflow:decisionchanged")
        );
    } else if (trigger?.isConnected) {
        trigger.focus();
    } else {
        statusSelect.focus();
    }
});

    modalElement.addEventListener("keydown", event => {
        if (event.key === "Escape" && !decisionBusy) {
            event.preventDefault();
            event.stopPropagation();
            decisionModal.hide();
        }
    });

    // Debounced search
    searchInput.addEventListener("input", () => {
        prepareSearch();
        debouncedSearch();
    });

    // Clear search without changing status or workspace store.
    clearSearchButton.addEventListener("click", () => {
        searchInput.value = "";
        notification.hidden = true;
        updateSearchControls();
        searchInput.focus();
        loadRecommendations();
    });

    // Manual refresh
    form.addEventListener("submit", event => {
        event.preventDefault();
        notification.hidden = true;
        loadRecommendations();
    });

    // Status filtering executes immediately.
    statusSelect.addEventListener("change", () => {
        notification.hidden = true;
        loadRecommendations();
    });

    // Workspace store filtering
    document.addEventListener("retailflow:storechange", event => {
        const storeId = event.detail.storeId || "";

        if (storeId === selectedStore) return;

        selectedStore = storeId;
        notification.hidden = true;
        loadRecommendations();
    });

    selectedStore = RetailFlowLayout.getSelectedStore();
    updateSearchControls();

    document.addEventListener(
        "retailflow:recommendationgenerated",
        () => {
            loadRecommendations();
        }
    );

    loadRecommendations();
});