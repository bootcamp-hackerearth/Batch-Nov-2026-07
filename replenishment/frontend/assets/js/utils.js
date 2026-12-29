
export function getStoredValue(key, fallback = null) {
    try {
        return localStorage.getItem(key) ?? fallback;
    } catch {
        return fallback;
    }
}

export function setStoredValue(key, value) {
    try {
        localStorage.setItem(key, String(value));
    } catch {
        // Continue without persistent preferences.
    }
}

export function removeStoredValue(key) {
    try {
        localStorage.removeItem(key);
    } catch {
        // Storage may be unavailable.
    }
}

export function formatNumber(value) {
    if (value === null || value === undefined) {
        return "—";
    }

    const number = Number(value);

    if (!Number.isFinite(number)) {
        return "—";
    }

    return new Intl.NumberFormat("en-IN", {
        maximumFractionDigits: 2
    }).format(number);
}

export function formatCurrency(value) {
    if (value === null || value === undefined) {
        return "—";
    }

    const number = Number(value);

    if (!Number.isFinite(number)) {
        return "—";
    }

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    }).format(number);
}

export function showMessage(element, message, type = "info") {
    element.className = `rf-message ${type}`;
    element.textContent = message;
    element.hidden = false;
}

export function clearMessage(element) {
    element.textContent = "";
    element.hidden = true;
}

export function createOption(value, label) {
    const option = document.createElement("option");

    option.value = value;
    option.textContent = label;

    return option;
}

export function debounce(callback, delay = 300) {
    let timer;

    return (...args) => {
        clearTimeout(timer);

        timer = setTimeout(() => {
            callback(...args);
        }, delay);
    };
}
