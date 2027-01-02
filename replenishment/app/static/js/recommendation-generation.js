"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);

    const form = $("generationForm");
    const fields = $("generationFields");
    const skuSelect = $("generationSku");
    const storeSelect = $("generationStore");
    const generateButton = $("generateRecommendationButton");
    const lookupMessage = $("generationLookupMessage");
    const inventoryMessage = $("generationInventoryMessage");
    const inventoryPreview = $("generationInventoryPreview");
    const resultMessage = $("generationResult");
    const retryButton = $("retryGenerationLookups");

    const numberFormat = new Intl.NumberFormat("en-IN");
    const currencyFormat = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    });

    const statusLabels = {
        pending: "Pending approval",
        approved: "Approved",
        auto_approved: "Auto approved",
        rejected: "Rejected"
    };

    let lookupsReady = false;
    let generating = false;
    let inventoryLoading = false;
    let inventoryVersion = 0;
    let currentInventory = null;
    let workspaceStore = RetailFlowLayout.getSelectedStore();

    function showMessage(element, type, message) {
        element.className = `alert alert-${type} mb-3`;
        element.textContent = message;
        element.hidden = !message;
    }

    function hideMessage(element) {
        element.hidden = true;
        element.textContent = "";
    }

    function updateControls() {
        fields.disabled = !lookupsReady || generating;
        storeSelect.disabled = Boolean(workspaceStore);

        generateButton.disabled = (
            !lookupsReady ||
            generating ||
            inventoryLoading ||
            !currentInventory
        );

        $("generationSpinner").hidden = !generating;
        $("generationIcon").hidden = generating;
        $("generationButtonLabel").textContent = generating
            ? "Generating..."
            : "Generate recommendation";
    }

    function populateSelect(select, records, idKey, nameKey, placeholder) {
        select.replaceChildren(new Option(placeholder, ""));

        records.forEach(record => {
            select.add(new Option(
                `${record[idKey]} — ${record[nameKey]}`,
                record[idKey]
            ));
        });
    }

    function applyWorkspaceStore() {
        if (workspaceStore) {
            storeSelect.value = workspaceStore;
        }

        updateControls();
    }

    async function loadLookups() {
        lookupsReady = false;
        retryButton.hidden = true;
        updateControls();

        showMessage(
            lookupMessage, "info",
            "Loading products and stores..."
        );

        try {
            const [products, stores] = await Promise.all([
                RetailFlowAPI.get("/skus"),
                RetailFlowAPI.get("/stores")
            ]);

            if (
                !Array.isArray(products) ||
                !Array.isArray(stores)
            ) {
                throw new Error("Invalid product or store data");
            }

            if (!products.length || !stores.length) {
                showMessage(
                    lookupMessage, "warning",
                    "Active products and stores are required."
                );
                retryButton.hidden = false;
                return;
            }

            populateSelect(
                skuSelect, products,
                "sku_id", "product_name",
                "Select a product"
            );

            populateSelect(
                storeSelect, stores,
                "store_id", "store_name",
                "Select a store"
            );

            lookupsReady = true;
            workspaceStore = RetailFlowLayout.getSelectedStore();

            applyWorkspaceStore();
            hideMessage(lookupMessage);
            await loadInventory();

        } catch (error) {
            showMessage(
                lookupMessage, "danger",
                error.message || "Unable to load products and stores."
            );
            retryButton.hidden = false;

        } finally {
            updateControls();
        }
    }

    function clearInventory() {
        currentInventory = null;
        inventoryPreview.hidden = true;

        [
            "generationOnHand",
            "generationOnOrder",
            "generationStockPosition",
            "generationInventoryUpdated"
        ].forEach(id => {
            $(id).textContent = "—";
        });
    }

    function validQuantity(value) {
        return Number.isInteger(value) && value >= 0;
    }

    function renderInventory(stock) {
        $("generationOnHand").textContent =
            numberFormat.format(stock.on_hand);

        $("generationOnOrder").textContent =
            numberFormat.format(stock.on_order);

        $("generationStockPosition").textContent =
            numberFormat.format(stock.on_hand + stock.on_order);

        const updated = new Date(stock.updated_at);

        $("generationInventoryUpdated").textContent =
            stock.updated_at && !Number.isNaN(updated.getTime())
                ? updated.toLocaleString("en-IN")
                : "Unavailable";

        inventoryPreview.hidden = false;
        hideMessage(inventoryMessage);
    }

    async function loadInventory() {
        const version = ++inventoryVersion;
        const skuId = skuSelect.value;
        const storeId = storeSelect.value;

        clearInventory();
        inventoryLoading = false;
        updateControls();

        if (!skuId || !storeId) {
            showMessage(
                inventoryMessage, "info",
                "Select a product and store to view saved inventory."
            );
            return;
        }

        inventoryLoading = true;
        updateControls();

        showMessage(
            inventoryMessage, "info",
            "Loading saved inventory..."
        );

        try {
            const records = await RetailFlowAPI.get("/inventory");

            if (version !== inventoryVersion) return;

            if (!Array.isArray(records)) {
                throw new Error("Invalid inventory response");
            }

            const stock = records.find(record =>
                record.sku_id === skuId &&
                record.store_id === storeId
            );

            if (!stock) {
                showMessage(
                    inventoryMessage, "warning",
                    "No inventory record found. Update stock on the Inventory page first."
                );
                return;
            }

            if (
                !validQuantity(stock.on_hand) ||
                !validQuantity(stock.on_order)
            ) {
                throw new Error("Invalid saved inventory quantities");
            }

            currentInventory = stock;
            renderInventory(stock);

        } catch (error) {
            if (version !== inventoryVersion) return;

            showMessage(
                inventoryMessage, "danger",
                `${error.message || "Unable to retrieve inventory."} Change the selection or reset the form to retry.`
            );

        } finally {
            if (version === inventoryVersion) {
                inventoryLoading = false;
                updateControls();
            }
        }
    }

    function selectionChanged() {
        hideMessage(resultMessage);
        loadInventory();
    }

    function refreshRecommendations(recId = "") {
        if (recId) {
            $("recommendationStatus").value = "all";
            $("recommendationSearch").value = recId;

            $("recommendationSearch").dispatchEvent(
                new Event("input", { bubbles: true })
            );
        }

        document.dispatchEvent(
            new CustomEvent("retailflow:recommendationgenerated")
        );
    }

    function validateResult(result, skuId, storeId) {
        return (
            result &&
            typeof result.rec_id === "string" &&
            result.rec_id.length > 0 &&
            result.sku_id === skuId &&
            result.store_id === storeId &&
            validQuantity(result.order_qty) &&
            Number.isFinite(result.order_value) &&
            result.order_value >= 0 &&
            ["pending", "auto_approved"].includes(result.status) &&
            result.inventory_source === "saved" &&
            validQuantity(result.on_hand) &&
            validQuantity(result.on_order)
        );
    }

    form.addEventListener("submit", async event => {
        event.preventDefault();

        if (generating || inventoryLoading || !currentInventory) {
            return;
        }

        if (!form.reportValidity()) return;

        const skuId = skuSelect.value;
        const storeId = storeSelect.value;

        const confirmed = window.confirm(
            `Generate a replenishment recommendation for ${skuId} at ${storeId}?\n\n` +
            "The backend will use the latest saved inventory and completed forecast."
        );

        if (!confirmed) return;

        generating = true;
        updateControls();

        showMessage(
            resultMessage, "info",
            "Calculating replenishment requirements..."
        );

        try {
            const result = await RetailFlowAPI.post(
                "/recommendations/generate",
                {
                    sku_id: skuId,
                    store_id: storeId
                }
            );

            if (result?.message === "Replenishment is not required") {
                showMessage(
                    resultMessage, "info",
                    `${skuId} / ${storeId}: Replenishment is not required. Saved stock is sufficient.`
                );
                return;
            }

            if (!validateResult(result, skuId, storeId)) {
                throw new Error("Unexpected generation response");
            }

            showMessage(
                resultMessage, "success",
                `Recommendation generated successfully for ${skuId} / ${storeId}. ` +
                `Order quantity: ${numberFormat.format(result.order_qty)} units. ` +
                `Order value: ${currencyFormat.format(result.order_value)}. ` +
                `Status: ${statusLabels[result.status]}. ` +
                `Stock used: ${numberFormat.format(result.on_hand)} on hand and ` +
                `${numberFormat.format(result.on_order)} on order.`
            );

            refreshRecommendations(result.rec_id);

        } catch (error) {
            if (error.status === 409) {
                const existing = error.data;
                const status = statusLabels[existing?.status] || "Active";

                showMessage(
                    resultMessage, "warning",
                    `${skuId} / ${storeId}: ${error.message}. Status: ${status}.`
                );

                refreshRecommendations(existing?.rec_id || "");

            } else if (!error.status || error.status >= 500) {
                showMessage(
                    resultMessage, "danger",
                    "Unable to confirm the generation result. Check the recommendations table before retrying."
                );

                refreshRecommendations();

            } else {
                showMessage(
                    resultMessage, "danger",
                    error.message || "Unable to generate recommendation."
                );
            }

        } finally {
            generating = false;
            workspaceStore = RetailFlowLayout.getSelectedStore();

            applyWorkspaceStore();
            await loadInventory();
        }
    });

    skuSelect.addEventListener("change", selectionChanged);
    storeSelect.addEventListener("change", selectionChanged);

    $("refreshGenerationInventory").addEventListener("click", () => {
        if (!generating) selectionChanged();
    });

    $("resetGenerationForm").addEventListener("click", () => {
        if (generating) return;

        skuSelect.value = "";
        storeSelect.value = workspaceStore || "";
        hideMessage(resultMessage);
        loadInventory();
    });

    retryButton.addEventListener("click", loadLookups);

    document.addEventListener("retailflow:storechange", event => {
        workspaceStore = event.detail.storeId || "";

        if (!lookupsReady || generating) return;

        storeSelect.value = workspaceStore;
        applyWorkspaceStore();
        selectionChanged();
    });

    loadLookups();
});