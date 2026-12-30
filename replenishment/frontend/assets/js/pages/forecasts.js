
import { CONFIG } from "../config.js";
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
    clearMessage,
    getStoredValue,
    setStoredValue,
    removeStoredValue
} from "../utils.js";

import {
    validateForecastForm
} from "../validation.js";

export async function initForecastPage(storeReady) {

    const form = document.getElementById("forecastForm");

    const fields = document.getElementById("forecastFields");

    const categorySelect = document.getElementById(
        "categorySelect"
    );

    const skuSelect = document.getElementById("skuSelect");

    const storeSelect = document.getElementById(
        "forecastStoreSelect"
    );

    const generateButton = document.getElementById(
        "generateButton"
    );

    const retryButton = document.getElementById(
        "retryCatalogueButton"
    );

    const message = document.getElementById(
        "forecastMessage"
    );

    const statusBadge = document.getElementById("runStatus");

    const statusMessage = document.getElementById(
        "runStatusMessage"
    );

    const spinner = document.getElementById("runSpinner");

    const details = document.getElementById("runDetails");

    const refreshButton = document.getElementById(
        "refreshRunButton"
    );

    let products = [];
    let stores = getStores();

    let catalogueReady = false;
    let submitting = false;
    let checkingStatus = false;
    let activeRun = false;
    let statusUnknown = false;
    let runContext = null;
    let pollTimer = null;

    const generateMarkup = generateButton.innerHTML;

    function updateControls() {
        fields.disabled =
            !catalogueReady ||
            submitting ||
            activeRun ||
            statusUnknown;

        generateButton.disabled =
            !catalogueReady ||
            submitting ||
            activeRun ||
            statusUnknown;

        refreshButton.disabled = checkingStatus;
    }

    function renderProducts() {
        const category = categorySelect.value;
        const previousSku = skuSelect.value;

        const filtered = products.filter((product) => {
            return !category || product.category === category;
        });

        skuSelect.replaceChildren(
            createOption("", "Select product")
        );

        filtered.forEach((product) => {
            skuSelect.append(
                createOption(
                    product.sku_id,
                    `${product.sku_id} · ${product.product_name}`
                )
            );
        });

        if (filtered.some(
            (product) => product.sku_id === previousSku
        )) {
            skuSelect.value = previousSku;
        }

        if (filtered.length === 0) {
            skuSelect.replaceChildren(
                createOption("", "No products available")
            );
        }
    }

    function renderCatalogue() {
        const categories = [
            ...new Set(
                products.map((product) => product.category)
            )
        ].filter(Boolean).sort();

        categorySelect.replaceChildren(
            createOption("", "All categories")
        );

        categories.forEach((category) => {
            categorySelect.append(
                createOption(category, category)
            );
        });

        storeSelect.replaceChildren(
            createOption("", "Select store")
        );

        stores.forEach((store) => {
            storeSelect.append(
                createOption(
                    store.store_id,
                    getStoreLabel(store)
                )
            );
        });

        storeSelect.value = getSelectedStore();

        renderProducts();
    }

    async function loadCatalogue() {
        catalogueReady = false;

        updateControls();

        retryButton.hidden = true;

        showMessage(
            message,
            "Loading products and stores...",
            "info"
        );

        try {
            if (!storeReady) {
                throw new Error(
                    "Stores could not be loaded. " +
                    "Start the backend and reload this page."
                );
            }

            products = await api.getProducts();

            if (!Array.isArray(products)) {
                throw new Error("Invalid product response.");
            }

            stores = getStores();

            if (!products.length || !stores.length) {
                showMessage(
                    message,
                    "No products or stores are available.",
                    "warning"
                );

                retryButton.hidden = false;

                return;
            }

            renderCatalogue();

            catalogueReady = true;

            clearMessage(message);

        } catch (error) {
            showMessage(
                message,
                error.message,
                "error"
            );

            retryButton.hidden = false;

        } finally {
            updateControls();
        }
    }

    function stopPolling() {
        if (pollTimer !== null) {
            clearTimeout(pollTimer);
            pollTimer = null;
        }
    }

    function schedulePolling() {
        stopPolling();

        if (activeRun && !statusUnknown) {
            pollTimer = setTimeout(
                refreshRunStatus,
                CONFIG.POLL_INTERVAL
            );
        }
    }

    function saveRunContext() {
        setStoredValue(
            CONFIG.STORAGE.FORECAST_RUN,
            JSON.stringify(runContext)
        );
    }

    function restoreRunContext() {
        const saved = getStoredValue(
            CONFIG.STORAGE.FORECAST_RUN
        );

        if (!saved) {
            return null;
        }

        try {
            const context = JSON.parse(saved);

            if (
                typeof context.runId !== "string" ||
                !context.runId
            ) {
                return null;
            }

            return context;

        } catch {
            return null;
        }
    }

    function renderRunStatus(run) {
        const states = {
            queued: {
                label: "Queued",
                style: "warning",
                message:
                    "Forecast request accepted. " +
                    "Waiting for the forecast processor."
            },

            running: {
                label: "Running",
                style: "info",
                message:
                    "The backend is processing the forecast."
            },

            completed: {
                label: "Completed",
                style: "success",
                message:
                    "The backend reports that the forecast " +
                    "run completed successfully."
            },

            failed: {
                label: "Failed",
                style: "danger",
                message:
                    "The forecast run failed. " +
                    "Review the backend logs before retrying."
            }
        };

        const state = states[run.status];

        if (!state) {
            throw new Error(
                `Unexpected forecast status: ${run.status}`
            );
        }

        activeRun =
            run.status === "queued" ||
            run.status === "running";

        statusUnknown = false;

        statusBadge.className =
            `status-pill status-${state.style}`;

        statusBadge.textContent = state.label;

        statusMessage.textContent = state.message;

        spinner.hidden = !activeRun;
        details.hidden = false;
        refreshButton.hidden = false;

        document.getElementById(
            "runIdValue"
        ).textContent = run.run_id || runContext.runId;

        document.getElementById(
            "runHorizonValue"
        ).textContent = `${
            run.horizon_weeks ?? CONFIG.FORECAST_HORIZON
        } weeks`;

        document.getElementById(
            "runRecordsValue"
        ).textContent = formatNumber(
            run.forecast_records
        );

        document.getElementById(
            "runSelectionValue"
        ).textContent =
            `${runContext.skuId} / ${runContext.storeId}`;

        runContext.status = run.status;

        saveRunContext();

        updateControls();

        if (run.status === "completed") {
            showMessage(
                message,
                "Forecast generation completed.",
                "success"
            );

            stopPolling();

            document.dispatchEvent(
                new CustomEvent("retailflow:forecastcompleted", {
                    detail: { ...runContext }
                })
            );

        } else if (run.status === "failed") {
            showMessage(
                message,
                "Forecast generation failed. " +
                "Check the backend logs.",
                "error"
            );

            stopPolling();
        }
    }

    async function refreshRunStatus() {
        if (!runContext || checkingStatus) {
            return;
        }

        stopPolling();

        checkingStatus = true;

        updateControls();

        try {
            const run = await api.getForecastRun(
                runContext.runId
            );

            renderRunStatus(run);

        } catch (error) {
            stopPolling();

            spinner.hidden = true;

            if (error.status === 404) {
                activeRun = false;
                statusUnknown = false;

                runContext = null;

                removeStoredValue(
                    CONFIG.STORAGE.FORECAST_RUN
                );

                statusBadge.className =
                    "status-pill status-warning";

                statusBadge.textContent = "Run unavailable";

                statusMessage.textContent =
                    "The saved forecast run no longer exists.";

                details.hidden = true;
                refreshButton.hidden = true;

            } else {
                statusUnknown = true;

                statusBadge.className =
                    "status-pill status-warning";

                statusBadge.textContent = "Status unavailable";

                statusMessage.textContent =
                    "Unable to verify the run status. " +
                    "Refresh the status before starting another run.";

                refreshButton.hidden = false;
            }

            showMessage(
                message,
                error.message,
                "error"
            );

        } finally {
            checkingStatus = false;

            updateControls();

            schedulePolling();
        }
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (
            submitting ||
            activeRun ||
            statusUnknown ||
            !catalogueReady
        ) {
            return;
        }

        clearMessage(message);

        if (!form.reportValidity()) {
            return;
        }

        const validation = validateForecastForm(
            form,
            products,
            stores
        );

        if (!validation.valid) {
            showMessage(
                message,
                validation.message,
                "error"
            );

            return;
        }

        const confirmed = window.confirm(
            "Generate a new eight-week forecast " +
            "for all eligible products and stores?"
        );

        if (!confirmed) {
            return;
        }

        const {
            skuId,
            storeId,
            horizonWeeks
        } = validation.data;

        submitting = true;

        generateButton.innerHTML = `
            <span class="spinner-border spinner-border-sm me-2"
                  aria-hidden="true"></span>
            Submitting...
        `;

        updateControls();

        try {
            const run = await api.startForecastRun(
                horizonWeeks
            );

            if (!run?.run_id) {
                throw new Error(
                    "The response did not include a run ID. " +
                    "Check the backend before retrying."
                );
            }

            runContext = {
                runId: run.run_id,
                skuId,
                storeId,
                status: run.status
            };

            saveRunContext();

            renderRunStatus(run);

            showMessage(
                message,
                "Forecast request accepted by the backend.",
                "info"
            );

            await refreshRunStatus();

        } catch (error) {
            if (error.status === 409) {
                showMessage(
                    message,
                    "A forecast run is already in progress. " +
                    "Complete the existing run before retrying.",
                    "warning"
                );

            } else {
                showMessage(
                    message,
                    error.message +
                    " Verify whether a run was queued " +
                    "before submitting again.",
                    "error"
                );
            }

        } finally {
            submitting = false;

            generateButton.innerHTML = generateMarkup;

            updateControls();
        }
    });

    categorySelect.addEventListener(
        "change",
        renderProducts
    );

    form.addEventListener("reset", () => {
        setTimeout(() => {
            categorySelect.value = "";
            storeSelect.value = getSelectedStore();

            renderProducts();

            skuSelect.value = "";

            clearMessage(message);
        }, 0);
    });

    document.addEventListener(
        "retailflow:storechange",
        (event) => {
            storeSelect.value = event.detail.storeId;
        }
    );

    refreshButton.addEventListener(
        "click",
        refreshRunStatus
    );

    retryButton.addEventListener("click", () => {
        if (!storeReady) {
            window.location.reload();
        } else {
            loadCatalogue();
        }
    });

    window.addEventListener("pagehide", stopPolling);

    window.addEventListener("pageshow", (event) => {
        if (event.persisted && runContext) {
            refreshRunStatus();
        }
    });

    runContext = restoreRunContext();

    if (runContext) {
        statusUnknown = true;
    }

    updateControls();

    await loadCatalogue();

    if (runContext) {
        await refreshRunStatus();
    }
}
