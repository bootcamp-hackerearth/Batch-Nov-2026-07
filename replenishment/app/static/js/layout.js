
"use strict";

window.RetailFlowLayout = (() => {

    const STORE_STORAGE_KEY = "retailflow-store";

    let selectedStore = "";

    function getSelectedStore() {
        return selectedStore;
    }

    function getSavedStore() {
        try {
            return localStorage.getItem(STORE_STORAGE_KEY) || "";
        } catch {
            return "";
        }
    }

    function saveStore(storeId) {
        try {
            localStorage.setItem(STORE_STORAGE_KEY, storeId);
        } catch (error) {
            console.warn("Unable to save store preference.", error);
        }
    }

    function notifyStoreChange() {
        document.dispatchEvent(
            new CustomEvent("retailflow:storechange", {
                detail: {
                    storeId: selectedStore
                }
            })
        );
    }

    function createOption(value, label) {
        const option = document.createElement("option");

        option.value = value;
        option.textContent = label;

        return option;
    }

    function showStoreStatus(message, isError = false) {

        const status = document.getElementById("storeStatus");

        if (!status) {
            return;
        }

        status.textContent = message;
        status.hidden = !message;

        status.classList.toggle("text-danger", isError);
    }

    async function loadStores() {

        const selector = document.getElementById("globalStore");

        if (!selector) {
            return;
        }

        selector.disabled = true;

        selector.replaceChildren(
            createOption("", "Loading stores...")
        );

        showStoreStatus("Loading stores...");

        try {

            const stores = await RetailFlowAPI.get("/stores");

            if (!Array.isArray(stores)) {
                throw new Error("Invalid store response.");
            }

            selector.replaceChildren(
                createOption("", "All Stores")
            );

            stores.forEach(store => {

                const label =
                    `${store.store_name} (${store.store_id})`;

                selector.appendChild(
                    createOption(store.store_id, label)
                );

            });

            const savedStore = getSavedStore();

            const storeExists = stores.some(
                store => store.store_id === savedStore
            );

            selectedStore = storeExists ? savedStore : "";

            selector.value = selectedStore;

            saveStore(selectedStore);

            selector.disabled = stores.length === 0;

            showStoreStatus(
                stores.length === 0 ? "No stores available." : ""
            );

            notifyStoreChange();

        } catch (error) {

            selectedStore = "";

            selector.replaceChildren(
                createOption("", "Stores unavailable")
            );

            selector.disabled = true;

            showStoreStatus("Unable to load stores.", true);

            console.error("Store loading failed:", error);

        }

    }

    document.addEventListener("DOMContentLoaded", () => {

        const selector = document.getElementById("globalStore");

        if (!selector) {
            return;
        }

        selector.addEventListener("change", () => {

            selectedStore = selector.value;

            saveStore(selectedStore);

            notifyStoreChange();

        });

        loadStores();

    });

    return {
        getSelectedStore,
        loadStores
    };

})();
