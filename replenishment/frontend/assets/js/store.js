
import { CONFIG } from "./config.js";
import { api } from "./api.js";

import {
    getStoredValue,
    setStoredValue,
    createOption
} from "./utils.js";

let stores = [];
let selectedStore = "";

export function getStores() {
    return [...stores];
}

export function getSelectedStore() {
    return selectedStore;
}

export function getStoreLabel(store) {
    return `${store.store_id} · ${store.region}`;
}

function setConnectionState(state, message) {
    const element = document.getElementById(
        "connectionStatus"
    );

    const text = document.getElementById(
        "connectionText"
    );

    element.dataset.state = state;
    text.textContent = message;
}

export async function initStore() {
    const selector = document.getElementById(
        "globalStoreSelect"
    );

    selector.disabled = true;

    setConnectionState("checking", "Connecting");

    try {
        const response = await api.getStores();

        if (!Array.isArray(response)) {
            throw new Error("Invalid store response.");
        }

        stores = response;

        selector.replaceChildren(
            createOption("", "All Stores")
        );

        stores.forEach((store) => {
            selector.append(
                createOption(
                    store.store_id,
                    getStoreLabel(store)
                )
            );
        });

        const saved = getStoredValue(
            CONFIG.STORAGE.STORE,
            ""
        );

        selectedStore = stores.some(
            (store) => store.store_id === saved
        ) ? saved : "";

        selector.value = selectedStore;
        selector.disabled = false;

        setConnectionState("online", "API connected");

        selector.addEventListener("change", () => {
            selectedStore = selector.value;

            setStoredValue(
                CONFIG.STORAGE.STORE,
                selectedStore
            );

            document.dispatchEvent(
                new CustomEvent("retailflow:storechange", {
                    detail: {
                        storeId: selectedStore
                    }
                })
            );
        });

        return true;

    } catch (error) {
        stores = [];
        selectedStore = "";

        selector.replaceChildren(
            createOption("", "Stores unavailable")
        );

        setConnectionState("offline", "API unavailable");

        return false;
    }
}
