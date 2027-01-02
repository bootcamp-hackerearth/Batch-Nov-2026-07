
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);

    const importForm = $("salesImportForm");
    const fileInput = $("salesFile");
    const importButton = $("importSalesButton");
    const importMessage = $("importMessage");
    const importReasons = $("importReasons");

    const filterForm = $("salesFilterForm");
    const salesType = $("salesType");
    const searchInput = $("salesSearch");
    const startDate = $("salesStartDate");
    const endDate = $("salesEndDate");
    const pageSize = $("salesPageSize");
    const historyMessage = $("salesHistoryMessage");
    const historyContent = $("salesHistoryContent");
    const tableBody = $("salesTableBody");
    const previousButton = $("previousSalesPage");
    const nextButton = $("nextSalesPage");

    const MAX_FILE_SIZE = 5 * 1024 * 1024;
    const CSV_HEADER = "sku_id,store_id,sale_date,units,net_sales";

    const numberFormat = new Intl.NumberFormat("en-IN");
    const currencyFormat = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    });

    let importing = false;
    let selectedStore = RetailFlowLayout.getSelectedStore();
    let currentPage = 1;
    let requestVersion = 0;
    let pagination = null;

    function showMessage(element, type, message) {
        element.className = `alert alert-${type} mb-3`;
        element.textContent = message;
        element.hidden = !message;
    }

    function showImportReasons(reasons = []) {
        importReasons.replaceChildren();

        if (!Array.isArray(reasons)) {
            importReasons.hidden = true;
            return;
        }

        reasons.forEach(reason => {
            const item = document.createElement("li");
            item.textContent = String(reason);
            importReasons.appendChild(item);
        });

        importReasons.hidden = reasons.length === 0;
    }

    function setImportLoading(loading) {
        importing = loading;
        importButton.disabled = loading;
        fileInput.disabled = loading;
        $("importSpinner").hidden = !loading;
        $("importLabel").textContent = loading
            ? "Importing..."
            : "Import sales";
    }

    function validateFile(file) {
        if (!file) {
            return "Select a CSV file.";
        }
        if (!file.name.toLowerCase().endsWith(".csv")) {
            return "Only CSV files are supported.";
        }
        if (file.size === 0) {
            return "The selected file is empty.";
        }
        if (file.size > MAX_FILE_SIZE) {
            return "The CSV file must not exceed 5 MB.";
        }
        return "";
    }

    async function importSales(event) {
        event.preventDefault();

        if (importing) return;

        showImportReasons();
        showMessage(importMessage, "info", "");

        const file = fileInput.files[0];
        const validationError = validateFile(file);

        if (validationError) {
            showMessage(importMessage, "danger", validationError);
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        setImportLoading(true);
        showMessage(importMessage, "info", "Uploading and validating sales data...");

        try {
            const result = await RetailFlowAPI.upload(
                "/sales/import", formData
            );

            if (
                !result ||
                !Number.isInteger(result.rows_loaded) ||
                !Number.isInteger(result.rows_rejected) ||
                result.rows_loaded < 0 ||
                result.rows_rejected < 0
            ) {
                throw new Error("Unexpected import response. Refresh sales history before retrying.");
            }

            showImportReasons(result.reasons);

            if (result.rows_loaded === 0) {
                showMessage(
                    importMessage,
                    result.rows_rejected > 0 ? "danger" : "warning",
                    result.rows_rejected > 0
                        ? `No sales saved. ${result.rows_rejected} rows rejected.`
                        : "No sales records were found in the CSV."
                );
                return;
            }

            const message =
                `${numberFormat.format(result.rows_loaded)} CSV rows loaded. ` +
                `${numberFormat.format(result.rows_rejected)} rows rejected.`;

            showMessage(
                importMessage,
                result.rows_rejected > 0 ? "warning" : "success",
                message
            );

            importForm.reset();
            loadSalesHistory(1);

        } catch (error) {
            const uncertain = !error.status || error.status >= 500;

            showMessage(
                importMessage,
                uncertain ? "warning" : "danger",
                uncertain
                    ? `${error.message}. Check sales history before retrying.`
                    : error.message
            );

            showImportReasons(error.data?.reasons);

            if (uncertain) loadSalesHistory(1);
        } finally {
            setImportLoading(false);
        }
    }

    function downloadTemplate() {
        const blob = new Blob([CSV_HEADER + "\r\n"], {
            type: "text/csv;charset=utf-8"
        });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        link.href = url;
        link.download = "sales_template.csv";
        document.body.appendChild(link);
        link.click();
        link.remove();

        setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    function clearHistory() {
        historyContent.hidden = true;
        tableBody.replaceChildren();
        pagination = null;
        previousButton.disabled = true;
        nextButton.disabled = true;
    }

    function updateScope() {
        const storeSelect = $("globalStore");
        const storeName = selectedStore
            ? storeSelect.selectedOptions[0]?.textContent || selectedStore
            : "all stores";

        $("salesScope").textContent = `Showing records for ${storeName}.`;

        const weekly = salesType.value === "weekly";

        $("salesDateHelp").textContent = weekly
            ? "Dates filter the Monday start date of each sales week."
            : "Dates filter individual daily sales records.";

        $("salesDateHeading").textContent = weekly
            ? "Week start"
            : "Sale date";

        $("salesPromoHeading").hidden = !weekly;
        $("salesHolidayHeading").hidden = !weekly;
    }

    function validateHistory(result, type) {
        if (!result || !Array.isArray(result.records) || !result.pagination) {
            throw new Error("Invalid sales history response.");
        }

        const info = result.pagination;
        const fields = ["page", "per_page", "total_records", "total_pages"];

        if (
            fields.some(field =>
                !Number.isInteger(info[field]) || info[field] < 0
            ) ||
            info.page < 1 ||
            info.per_page < 1 ||
            info.per_page > 100 ||
            result.records.length > info.per_page ||
            typeof info.has_next !== "boolean" ||
            typeof info.has_previous !== "boolean"
        ) {
            throw new Error("Invalid pagination information.");
        }

        const dateKey = type === "weekly" ? "week_start" : "sale_date";

        result.records.forEach(record => {
            const stringFields = [
                "sku_id", "product_name", "store_id", "store_name", dateKey
            ];

            if (
                stringFields.some(field => typeof record[field] !== "string") ||
                !Number.isInteger(record.units) ||
                record.units < 0 ||
                (record.net_sales !== null &&
                    (!Number.isFinite(record.net_sales) || record.net_sales < 0))
            ) {
                throw new Error("Invalid sales record received.");
            }
        });
    }

    function createCell(value, className = "") {
        const cell = document.createElement("td");
        cell.textContent = value;
        cell.className = className;
        return cell;
    }

    function renderHistory(result, type) {
        tableBody.replaceChildren();

        const weekly = type === "weekly";

        result.records.forEach(record => {
            const row = document.createElement("tr");

            row.append(
                createCell(weekly ? record.week_start : record.sale_date),
                createCell(record.sku_id),
                createCell(record.product_name),
                createCell(`${record.store_name} (${record.store_id})`),
                createCell(numberFormat.format(record.units), "text-end"),
                createCell(
                    record.net_sales === null
                        ? "—"
                        : currencyFormat.format(record.net_sales),
                    "text-end"
                )
            );

            if (weekly) {
                row.append(
                    createCell(record.promo_flag == null ? "—" : record.promo_flag ? "Yes" : "No"),
                    createCell(record.holiday_flag == null ? "—" : record.holiday_flag ? "Yes" : "No")
                );
            }

            tableBody.appendChild(row);
        });

        pagination = result.pagination;
        currentPage = pagination.page;

        const first = (currentPage - 1) * pagination.per_page + 1;
        const last = first + result.records.length - 1;

        $("salesRecordCount").textContent =
            `Showing ${numberFormat.format(first)}–${numberFormat.format(last)} ` +
            `of ${numberFormat.format(pagination.total_records)} records`;

        $("salesPageInfo").textContent =
            `Page ${numberFormat.format(currentPage)} of ` +
            numberFormat.format(pagination.total_pages);

        previousButton.disabled = !pagination.has_previous;
        nextButton.disabled = !pagination.has_next;
        historyContent.hidden = false;
    }

    async function loadSalesHistory(page = 1) {
        debouncedSearch.cancel();

        const version = ++requestVersion;
        const type = salesType.value;

        clearHistory();
        updateScope();

        if (
            startDate.value &&
            endDate.value &&
            startDate.value > endDate.value
        ) {
            showMessage(
                historyMessage, "danger",
                "Start date cannot be after end date."
            );
            return;
        }

        if (!filterForm.checkValidity()) {
            showMessage(historyMessage, "danger", "Check the filter values.");
            return;
        }

        const params = new URLSearchParams({
            page: String(page),
            per_page: pageSize.value
        });

        if (searchInput.value.trim()) {
            params.set("search", searchInput.value.trim());
        }
        if (selectedStore) params.set("store_id", selectedStore);
        if (startDate.value) params.set("start_date", startDate.value);
        if (endDate.value) params.set("end_date", endDate.value);

        showMessage(historyMessage, "info", "Loading sales history...");

        try {
            const result = await RetailFlowAPI.get(
                `/sales/${type}?${params.toString()}`
            );

            if (version !== requestVersion) return;

            validateHistory(result, type);

            if (
                result.pagination.total_pages > 0 &&
                page > result.pagination.total_pages
            ) {
                loadSalesHistory(result.pagination.total_pages);
                return;
            }

            if (result.records.length === 0) {
                showMessage(
                    historyMessage, "warning",
                    "No sales records match the selected filters."
                );
                return;
            }

            renderHistory(result, type);
            showMessage(historyMessage, "info", "");

        } catch (error) {
            if (version !== requestVersion) return;

            clearHistory();
            showMessage(
                historyMessage, "danger",
                `Unable to load sales history. ${error.message}`
            );
        }
    }

    const debouncedSearch = RetailFlowUtils.debounce(
        () => loadSalesHistory(1), 300
    );

    importForm.addEventListener("submit", importSales);

    fileInput.addEventListener("change", () => {
        showImportReasons();
        showMessage(importMessage, "info", "");
    });

    $("downloadTemplate").addEventListener("click", downloadTemplate);

    filterForm.addEventListener("submit", event => {
        event.preventDefault();
        loadSalesHistory(1);
    });

    searchInput.addEventListener("input", () => {
        requestVersion++;
        clearHistory();
        showMessage(historyMessage, "info", "Searching sales records...");
        debouncedSearch();
    });

    [salesType, startDate, endDate, pageSize].forEach(element => {
        element.addEventListener("change", () => loadSalesHistory(1));
    });

    $("clearSalesFilters").addEventListener("click", () => {
        searchInput.value = "";
        startDate.value = "";
        endDate.value = "";
        loadSalesHistory(1);
    });

    previousButton.addEventListener("click", () => {
        if (pagination?.has_previous) {
            loadSalesHistory(currentPage - 1);
        }
    });

    nextButton.addEventListener("click", () => {
        if (pagination?.has_next) {
            loadSalesHistory(currentPage + 1);
        }
    });

    document.addEventListener("retailflow:storechange", event => {
        selectedStore = event.detail.storeId;
        loadSalesHistory(1);
    });

    loadSalesHistory(1);
});
