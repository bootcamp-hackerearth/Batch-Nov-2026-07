
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);
    const api = RetailFlowAPI;
    const numberFormat = new Intl.NumberFormat("en-IN");
    const MAX_QUANTITY = 2147483647;

    const form = $("inventoryForm");
    const fields = $("inventoryFields");
    const skuSelect = $("inventorySku");
    const storeSelect = $("inventoryStore");
    const onHand = $("inventoryOnHand");
    const onOrder = $("inventoryOnOrder");
    const search = $("inventorySearch");
    const pageSize = $("inventoryPageSize");
    const tableBody = $("inventoryTableBody");
    const historyContent = $("inventoryHistoryContent");
    const historyMessage = $("inventoryHistoryMessage");
    const saveMessage = $("inventorySaveMessage");
    const previousButton = $("previousInventoryPage");
    const nextButton = $("nextInventoryPage");

    let selectedStore = RetailFlowLayout.getSelectedStore();
    let pagination = null;
    let requestVersion = 0;
    let saving = false;
    let lookupsReady = false;
    let loadingLookups = false;

    function showMessage(element, type, message) {
        element.className = `alert alert-${type} mb-3`;
        element.textContent = message;
        element.hidden = !message;
    }

    function createOption(value, label) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = label;
        return option;
    }

    function hasOption(select, value) {
        return Array.from(select.options).some(option => option.value === value);
    }

    function syncFormStore() {
        if (saving || !lookupsReady) return;

        storeSelect.value = hasOption(storeSelect, selectedStore)
            ? selectedStore : "";

        storeSelect.disabled = Boolean(storeSelect.value);
    }

    function updateFormState() {
        fields.disabled = saving || !lookupsReady;
        $("inventorySaveSpinner").hidden = !saving;
        $("inventorySaveLabel").textContent = saving
            ? "Saving..." : "Save inventory";

        $("retryInventoryLookups").disabled = loadingLookups || saving;
    }

    async function loadLookups() {
        if (loadingLookups || saving) return;

        loadingLookups = true;
        lookupsReady = false;
        updateFormState();

        const message = $("inventoryLookupMessage");
        $("retryInventoryLookups").hidden = true;
        showMessage(message, "info", "Loading products and stores...");

        try {
            const [skus, stores] = await Promise.all([
                api.get("/skus"),
                api.get("/stores")
            ]);

            if (!Array.isArray(skus) || !Array.isArray(stores)) {
                throw new Error("Invalid product or store response.");
            }

            skuSelect.replaceChildren(createOption("", "Select product"));
            storeSelect.replaceChildren(createOption("", "Select store"));

            skus.forEach(sku => {
                skuSelect.appendChild(createOption(
                    sku.sku_id,
                    `${sku.product_name} (${sku.sku_id})`
                ));
            });

            stores.forEach(store => {
                storeSelect.appendChild(createOption(
                    store.store_id,
                    `${store.store_name} (${store.store_id})`
                ));
            });

            if (!skus.length || !stores.length) {
                throw new Error("No active products or stores are available.");
            }

            lookupsReady = true;
            resetForm(false);
            showMessage(message, "info", "");

        } catch (error) {
            showMessage(message, "danger", error.message);
            $("retryInventoryLookups").hidden = false;
        } finally {
            loadingLookups = false;
            updateFormState();
        }
    }

    function validQuantity(input) {
        const value = input.valueAsNumber;

        return input.value.trim() !== "" &&
            Number.isInteger(value) &&
            value >= 0 &&
            value <= MAX_QUANTITY;
    }

    function updatePositionPreview() {
        $("inventoryPositionPreview").textContent =
            validQuantity(onHand) && validQuantity(onOrder)
                ? numberFormat.format(onHand.valueAsNumber + onOrder.valueAsNumber)
                : "--";
    }

    function resetForm(clearMessage = true) {
        form.reset();
        syncFormStore();
        updatePositionPreview();

        if (clearMessage) {
            showMessage(saveMessage, "info", "");
        }
    }

    function clearQuantities() {
        onHand.value = "";
        onOrder.value = "";
        updatePositionPreview();
        showMessage(saveMessage, "info", "");
    }

    async function saveInventory(event) {
        event.preventDefault();

        if (saving || !lookupsReady) return;

        if (!form.reportValidity()) return;

        if (!skuSelect.value || !storeSelect.value ||
            !validQuantity(onHand) || !validQuantity(onOrder)) {
            showMessage(saveMessage, "danger", "Select a product and store, and enter valid whole-number quantities.");
            return;
        }

        const payload = {
            sku_id: skuSelect.value,
            store_id: storeSelect.value,
            on_hand: onHand.valueAsNumber,
            on_order: onOrder.valueAsNumber
        };

        const confirmed = window.confirm(
            `Save inventory for ${payload.sku_id} at ${payload.store_id}?\n\n` +
            `On hand: ${payload.on_hand}\n` +
            `On order: ${payload.on_order}\n\n` +
            "These quantities will replace the existing stock values."
        );

        if (!confirmed) return;

        saving = true;
        updateFormState();
        showMessage(saveMessage, "info", "Saving inventory...");

        let saved = false;

        try {
            const result = await api.put("/inventory", payload);

            if (!result ||
                result.sku_id !== payload.sku_id ||
                result.store_id !== payload.store_id ||
                result.on_hand !== payload.on_hand ||
                result.on_order !== payload.on_order) {
                throw new Error("Unexpected inventory update response.");
            }

            saved = true;

            showMessage(
                saveMessage, "success",
                `Inventory saved successfully for ${payload.sku_id} at ${payload.store_id}.`
            );

            loadInventory(1);

        } catch (error) {
            const uncertain = !error.status || error.status >= 500;

            showMessage(
                saveMessage,
                uncertain ? "warning" : "danger",
                uncertain
                    ? `${error.message} Check the inventory records before retrying.`
                    : error.message
            );

            if (uncertain) loadInventory(1);

        } finally {
            saving = false;
            updateFormState();

            if (saved || (selectedStore && selectedStore !== payload.store_id)) {
                resetForm(false);
            } else {
                syncFormStore();
                if (!selectedStore && hasOption(storeSelect, payload.store_id)) {
                    storeSelect.value = payload.store_id;
                }
            }
        }
    }

    function renderSummary(summary = null) {
        const mapping = {
            inventoryTotalRecords: "total_records",
            inventoryTotalOnHand: "total_on_hand",
            inventoryTotalOnOrder: "total_on_order",
            inventoryTotalPosition: "total_stock_position"
        };

        Object.entries(mapping).forEach(([id, key]) => {
            $(id).textContent = summary
                ? numberFormat.format(summary[key]) : "--";
        });
    }

    function clearHistory() {
        historyContent.hidden = true;
        tableBody.replaceChildren();
        pagination = null;
        previousButton.disabled = true;
        nextButton.disabled = true;
        renderSummary();
    }

    function updateScope() {
        const storeName = selectedStore
            ? $("globalStore").selectedOptions[0]?.textContent || selectedStore
            : "all stores";

        $("inventoryScope").textContent = `Showing inventory for ${storeName}.`;
    }

    function validateResponse(result) {
        if (!result || !Array.isArray(result.records) ||
            !result.summary || !result.pagination) {
            throw new Error("Invalid inventory response.");
        }

        const summaryFields = [
            "total_records", "total_on_hand",
            "total_on_order", "total_stock_position"
        ];

        const validNumber = value =>
            Number.isSafeInteger(value) && value >= 0;

        if (summaryFields.some(key => !validNumber(result.summary[key]))) {
            throw new Error("Invalid inventory summary.");
        }

        const info = result.pagination;
        const paginationFields = [
            "page", "per_page", "total_records", "total_pages"
        ];

        if (paginationFields.some(key => !validNumber(info[key])) ||
            info.page < 1 || info.per_page < 1 || info.per_page > 100 ||
            result.records.length > info.per_page ||
            typeof info.has_next !== "boolean" ||
            typeof info.has_previous !== "boolean" ||
            info.total_records !== result.summary.total_records ||
            result.summary.total_stock_position !==
                result.summary.total_on_hand + result.summary.total_on_order) {
            throw new Error("Invalid inventory pagination or totals.");
        }

        result.records.forEach(record => {
            const strings = [
                "sku_id", "product_name", "category",
                "store_id", "store_name", "updated_at"
            ];

            if (!record ||
                strings.some(key => typeof record[key] !== "string") ||
                !validNumber(record.on_hand) ||
                !validNumber(record.on_order) ||
                !validNumber(record.stock_position) ||
                record.stock_position !== record.on_hand + record.on_order ||
                typeof record.is_discontinued !== "boolean") {
                throw new Error("Invalid inventory record received.");
            }
        });
    }

    function createCell(value, className = "") {
        const cell = document.createElement("td");
        cell.textContent = value;
        cell.className = className;
        return cell;
    }

    function editInventory(record) {
        if (saving || !lookupsReady) return;

        if (selectedStore && selectedStore !== record.store_id) {
            showMessage(saveMessage, "warning", "The record does not belong to the selected workspace store.");
            return;
        }

        if (!hasOption(skuSelect, record.sku_id)) {
            if (!record.is_discontinued) {
                showMessage(saveMessage, "danger", "Product is unavailable. Reload the product list.");
                return;
            }

            skuSelect.appendChild(createOption(
                record.sku_id,
                `${record.product_name} (${record.sku_id}) - Discontinued`
            ));
        }

        if (!hasOption(storeSelect, record.store_id)) {
            showMessage(saveMessage, "danger", "Store is unavailable. Reload the store list.");
            return;
        }

        skuSelect.value = record.sku_id;
        storeSelect.value = record.store_id;
        onHand.value = record.on_hand;
        onOrder.value = record.on_order;

        updatePositionPreview();

        showMessage(
            saveMessage, "info",
            `Editing inventory for ${record.sku_id} at ${record.store_id}.`
        );

        onHand.focus();
    }

    function renderRecords(result) {
        tableBody.replaceChildren();

        result.records.forEach(record => {
            const row = document.createElement("tr");
            const productCell = createCell(record.product_name);

            if (record.is_discontinued) {
                const status = document.createElement("small");
                status.className = "d-block app-muted";
                status.textContent = "Discontinued";
                productCell.appendChild(status);
            }

            const actionCell = document.createElement("td");
            const editButton = document.createElement("button");

            editButton.type = "button";
            editButton.className = "btn btn-outline-secondary";
            editButton.textContent = "Edit";
            editButton.setAttribute(
                "aria-label",
                `Edit inventory for ${record.sku_id} at ${record.store_id}`
            );

            editButton.addEventListener("click", () => editInventory(record));
            actionCell.appendChild(editButton);

            row.append(
                createCell(record.sku_id),
                productCell,
                createCell(record.category),
                createCell(`${record.store_name} (${record.store_id})`),
                createCell(numberFormat.format(record.on_hand), "text-end"),
                createCell(numberFormat.format(record.on_order), "text-end"),
                createCell(numberFormat.format(record.stock_position), "text-end fw-semibold"),
                createCell(record.updated_at.replace("T", " ")),
                actionCell
            );

            tableBody.appendChild(row);
        });

        pagination = result.pagination;

        const first = (pagination.page - 1) * pagination.per_page + 1;
        const last = first + result.records.length - 1;

        $("inventoryRecordCount").textContent =
            `Showing ${numberFormat.format(first)}-${numberFormat.format(last)} ` +
            `of ${numberFormat.format(pagination.total_records)} records`;

        $("inventoryPageInfo").textContent =
            `Page ${pagination.page} of ${pagination.total_pages}`;

        previousButton.disabled = !pagination.has_previous;
        nextButton.disabled = !pagination.has_next;
        historyContent.hidden = false;
    }

    async function loadInventory(page = 1) {
        debouncedSearch.cancel();

        const version = ++requestVersion;

        clearHistory();
        updateScope();
        showMessage(historyMessage, "info", "Loading inventory records...");

        const params = new URLSearchParams({
            page: String(page),
            per_page: pageSize.value
        });

        if (search.value.trim()) params.set("search", search.value.trim());
        if (selectedStore) params.set("store_id", selectedStore);

        try {
            const result = await api.get(`/inventory/records?${params}`);

            if (version !== requestVersion) return;

            validateResponse(result);

            if (result.pagination.total_pages > 0 &&
                page > result.pagination.total_pages) {
                loadInventory(result.pagination.total_pages);
                return;
            }

            renderSummary(result.summary);

            if (!result.records.length) {
                showMessage(historyMessage, "warning", "No inventory records match the selected filters.");
                return;
            }

            renderRecords(result);
            showMessage(historyMessage, "info", "");

        } catch (error) {
            if (version !== requestVersion) return;

            clearHistory();
            showMessage(historyMessage, "danger", `Unable to load inventory. ${error.message}`);
        }
    }

    const debouncedSearch = RetailFlowUtils.debounce(
        () => loadInventory(1), 300
    );

    form.addEventListener("submit", saveInventory);

    $("resetInventoryForm").addEventListener("click", () => resetForm());
    $("retryInventoryLookups").addEventListener("click", loadLookups);

    skuSelect.addEventListener("change", clearQuantities);
    storeSelect.addEventListener("change", clearQuantities);

    [onHand, onOrder].forEach(input => {
        input.addEventListener("input", updatePositionPreview);
    });

    $("inventoryFilterForm").addEventListener("submit", event => {
        event.preventDefault();
        loadInventory(1);
    });

    search.addEventListener("input", () => {
        requestVersion++;
        clearHistory();
        showMessage(historyMessage, "info", "Searching inventory...");
        debouncedSearch();
    });

    pageSize.addEventListener("change", () => loadInventory(1));

    $("clearInventoryFilters").addEventListener("click", () => {
        search.value = "";
        loadInventory(1);
    });

    previousButton.addEventListener("click", () => {
        if (pagination?.has_previous) loadInventory(pagination.page - 1);
    });

    nextButton.addEventListener("click", () => {
        if (pagination?.has_next) loadInventory(pagination.page + 1);
    });

    document.addEventListener("retailflow:storechange", event => {
        selectedStore = event.detail.storeId;

        if (!saving) resetForm();

        loadInventory(1);
    });

    loadLookups();
    loadInventory(1);
});
