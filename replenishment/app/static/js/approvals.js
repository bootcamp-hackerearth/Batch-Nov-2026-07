document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);

    const decisionSelect = $("historyDecision");
    const refreshButton = $("refreshHistory");
    const message = $("historyMessage");
    const content = $("historyContent");
    const tableBody = $("historyTableBody");

    const currency = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    });

    let requestVersion = 0;

    function showMessage(type, text) {
        message.className = `alert alert-${type}`;
        message.textContent = text;
    }

    function createCell(value) {
        const cell = document.createElement("td");
        cell.textContent = value ?? "—";
        return cell;
    }

    function createDecisionCell(decision) {
        const cell = document.createElement("td");
        const badge = document.createElement("span");

        badge.className = decision === "approve"
            ? "badge text-bg-success"
            : "badge text-bg-danger";

        badge.textContent = decision === "approve"
            ? "Approved"
            : "Rejected";

        cell.appendChild(badge);
        return cell;
    }

    function renderHistory(records) {
        const fragment = document.createDocumentFragment();

        records.forEach(record => {
            const row = document.createElement("tr");
            const reasonCell = createCell(record.reason);

            reasonCell.style.minWidth = "180px";
            reasonCell.style.overflowWrap = "anywhere";

            const date = new Date(record.decided_at);

            row.append(
                createCell(record.sku_id),
                createCell(record.product_name),
                createCell(`${record.store_name} (${record.store_id})`),
                createCell(record.order_qty),
                createCell(currency.format(record.order_value)),
                createDecisionCell(record.decision),
                createCell(record.approver),
                reasonCell,
                createCell(
                    Number.isNaN(date.getTime())
                        ? record.decided_at
                        : date.toLocaleString("en-IN")
                )
            );

            fragment.appendChild(row);
        });

        tableBody.replaceChildren(fragment);
    }

    async function loadHistory() {
        const version = ++requestVersion;

        const params = new URLSearchParams({
            decision: decisionSelect.value
        });

        const storeId = RetailFlowLayout.getSelectedStore();

        if (storeId) {
            params.set("store_id", storeId);
        }

        refreshButton.disabled = true;
        content.hidden = true;
        tableBody.replaceChildren();

        showMessage("info", "Loading approval history...");

        try {
            const records = await RetailFlowAPI.get(`/approvals?${params}`);

            if (version !== requestVersion) return;

            if (!Array.isArray(records) || records.some(record =>
                !record ||
                !["approve", "reject"].includes(record.decision) ||
                !Number.isFinite(record.order_value)
            )) {
                throw new Error("Invalid approval history");
            }

            if (!records.length) {
                showMessage("warning", "No approval history found.");
                return;
            }

            renderHistory(records);
            content.hidden = false;

            showMessage(
                "success",
                `${records.length} decision records loaded successfully.`
            );

        } catch (error) {
            if (version !== requestVersion) return;

            showMessage(
                "danger",
                `Unable to load approval history. ${error.message}`
            );

        } finally {
            if (version === requestVersion) {
                refreshButton.disabled = false;
            }
        }
    }

    decisionSelect.addEventListener("change", loadHistory);
    refreshButton.addEventListener("click", loadHistory);

    document.addEventListener("retailflow:storechange", loadHistory);
    document.addEventListener("retailflow:decisionchanged", loadHistory);

    loadHistory();
});