
"use strict";

window.RetailFlowAPI = (() => {
    const BASE_URL = "/api/v1";

    async function request(endpoint, options = {}) {
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            ...options,
            headers: {
                "Accept": "application/json",
                ...options.headers
            }
        });

        const data = await response.json().catch(() => null);

        if (!response.ok) {
            const error = new Error(
                data?.error ||
                data?.message ||
                `Request failed (${response.status})`
            );

            error.status = response.status;
            error.data = data;
            throw error;
        }

        return data;
    }

    function get(endpoint) {
        return request(endpoint);
    }

    function post(endpoint, body) {
        return request(endpoint, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(body)
        });
    }

    function put(endpoint, body) {
        return request(endpoint, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(body)
        });
    }

    function upload(endpoint, formData) {
        return request(endpoint, {
            method: "POST",
            body: formData
        });
    }

    return { get, post, put, upload };
})();
