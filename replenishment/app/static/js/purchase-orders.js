document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);
    const message = $("ordersMessage");
    const content = $("ordersContent");
    const tableBody = $("ordersTableBody");
    const refreshButton = $("refreshOrders");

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

    function createStatusCell(status) {
        const cell = document.createElement("td");
        const badge = document.createElement("span");

        badge.className = "badge text-bg-success";
        badge.textContent = status === "approved"
            ? "Approved"
            : "Auto approved";

        cell.appendChild(badge);
        return cell;
    }

    async function loadOrders() {
        const version = ++requestVersion;
        const params = new URLSearchParams({ status: "all" });
        const storeId = RetailFlowLayout.getSelectedStore();

        if (storeId) {
            params.set("store_id", storeId);
        }

        refreshButton.disabled = true;
        content.hidden = true;
        tableBody.replaceChildren();

        showMessage("info", "Loading records...");

        try {
            const [records, skus, stores] = await Promise.all([
                RetailFlowAPI.get(`/recommendations?${params}`),
                RetailFlowAPI.get("/skus"),
                RetailFlowAPI.get("/stores")
            ]);

            if (version !== requestVersion) return;

            const products = new Map(
                skus.map(sku => [sku.sku_id, sku.product_name])
            );

            const storeNames = new Map(
                stores.map(store => [store.store_id, store.store_name])
            );

            const orders = records.filter(record =>
                ["approved", "auto_approved"].includes(record.status)
            );

            if (!orders.length) {
                showMessage("warning", "No eligible purchase orders found.");
                return;
            }

            const fragment = document.createDocumentFragment();

            orders.forEach(record => {
                const row = document.createElement("tr");

                row.dataset.recId = record.rec_id;

                row.append(
                    createCell(record.sku_id),
                    createCell(products.get(record.sku_id) || "Name unavailable"),
                    createCell(storeNames.get(record.store_id) || record.store_id),
                    createCell(record.order_qty),
                    createCell(currency.format(record.order_value)),
                    createStatusCell(record.status)
                );

                fragment.appendChild(row);
            });

            tableBody.replaceChildren(fragment);
            content.hidden = false;

            showMessage(
                "success",
                `${orders.length} eligible order records loaded successfully.`
            );

        } catch (error) {
            if (version !== requestVersion) return;

            showMessage(
                "danger",
                `Unable to load records. ${error.message}`
            );
        } finally {
            if (version === requestVersion) {
                refreshButton.disabled = false;
            }
        }
    }

    refreshButton.addEventListener("click", loadOrders);
    document.addEventListener("retailflow:storechange", loadOrders);

    loadOrders();
});