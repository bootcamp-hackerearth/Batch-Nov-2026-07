import { CONFIG } from "./config.js";

export class ApiError extends Error {
    constructor(message, status = 0, data = null) {
        super(message);

        this.name = "ApiError";
        this.status = status;
        this.data = data;
    }
}

export async function apiRequest(
    endpoint,
    {
        method = "GET",
        params = {},
        body,
        headers = {}
    } = {}
) {
    const url = new URL(
        `${CONFIG.API_BASE_URL}${endpoint}`
    );

    Object.entries(params).forEach(([key, value]) => {
        if (
            value !== null &&
            value !== undefined &&
            value !== ""
        ) {
            url.searchParams.set(key, value);
        }
    });

    const controller = new AbortController();

    const timeout = setTimeout(
        () => controller.abort(),
        CONFIG.REQUEST_TIMEOUT
    );

    const options = {
        method,
        headers: {
            Accept: "application/json",
            ...headers
        },
        signal: controller.signal
    };

    if (body instanceof FormData) {
        options.body = body;
    } else if (body !== undefined) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(body);
    }

    try {
        const response = await fetch(url, options);
        const text = await response.text();

        let data = null;

        if (text) {
            try {
                data = JSON.parse(text);
            } catch {
                throw new ApiError(
                    "The server returned an unexpected response.",
                    response.status
                );
            }
        }

        if (!response.ok) {
            throw new ApiError(
                data?.message ||
                data?.error ||
                `Request failed with HTTP ${response.status}.`,
                response.status,
                data
            );
        }

        return data;

    } catch (error) {
        if (error instanceof ApiError) {
            throw error;
        }

        if (error.name === "AbortError") {
            throw new ApiError(
                "The request timed out. Check the server before retrying."
            );
        }

        throw new ApiError(
            "Unable to connect to the backend. Check Flask and CORS."
        );

    } finally {
        clearTimeout(timeout);
    }
}

export const api = {
    getProducts(params = {}) {
        return apiRequest("/products", { params });
    },

    getStores() {
        return apiRequest("/stores");
    },

    getDashboard(storeId = "") {
        return apiRequest("/dashboard", {
            params: {
                store_id: storeId
            }
        });
    },

    startForecastRun(horizonWeeks) {
        return apiRequest("/forecasts/runs", {
            method: "POST",
            body: {
                horizon_weeks: horizonWeeks
            }
        });
    },

    getForecastRun(runId) {
        return apiRequest(
            `/forecasts/runs/${encodeURIComponent(runId)}`
        );
    },

    getForecasts(params = {}) {
        return apiRequest("/forecasts", { params });
    },

    getAccuracy(category) {
        return apiRequest("/accuracy", {
            params: { category }
        });
    },

    getHoldoutAccuracy(params = {}) {
        return apiRequest("/accuracy/holdout", { params });
    },

    getForecastComparison(params = {}) {
        return apiRequest("/forecasts/comparison", { params });
    }
};