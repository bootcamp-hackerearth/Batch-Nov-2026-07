
export const CONFIG = Object.freeze({
    APP_NAME: "RetailFlow",

    API_BASE_URL: "http://127.0.0.1:5000/api/v1",

    FORECAST_HORIZON: 8,

    APPROVAL_THRESHOLD: 50000,

    REQUEST_TIMEOUT: 30000,

    POLL_INTERVAL: 3000,

    STORAGE: Object.freeze({
        THEME: "retailflow.theme",
        STORE: "retailflow.store",
        SIDEBAR: "retailflow.sidebar",
        FORECAST_RUN: "retailflow.forecastRun"
    })
});
