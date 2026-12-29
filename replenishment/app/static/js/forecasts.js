
"use strict";

document.addEventListener("DOMContentLoaded", () => {

    const form = document.getElementById("forecastForm");
    const horizon = document.getElementById("horizonWeeks");
    const button = document.getElementById("generateButton");
    const spinner = document.getElementById("forecastSpinner");
    const label = document.getElementById("generateLabel");
    const message = document.getElementById("forecastMessage");
    const status = document.getElementById("runStatus");
    const runId = document.getElementById("runId");
    const runHorizon = document.getElementById("runHorizon");
    const runCount = document.getElementById("runCount");
    const retry = document.getElementById("retryStatus");

    const storageKey = "retailflow-forecast-run";

    let currentRun = "";
    let busy = false;
    let timer;
    let attempts = 0;


    // Control form loading state
    function setBusy(value) {

        busy = value;

        button.disabled = value;
        horizon.disabled = value;
        spinner.hidden = !value;

        label.textContent = value
            ? "Processing..."
            : "Generate Forecast";

    }


    // Display feedback messages
    function showMessage(text, type = "info") {

        message.className = `alert alert-${type} mt-3 mb-0`;

        message.textContent = text;
        message.hidden = !text;

    }


    // Display forecast execution status
    function renderStatus(value) {

        const styles = {
            queued: "secondary",
            running: "info",
            completed: "success",
            failed: "danger"
        };

        status.className =
            `badge text-bg-${styles[value] || "secondary"}`;

        status.textContent =
            value.charAt(0).toUpperCase() + value.slice(1);

    }


    // Remember the current forecast run
    function saveRun(id) {

        try {

            sessionStorage.setItem(storageKey, id);

        } catch {

            // Optional persistence

        }

    }


    // Pause automatic status tracking
    function pauseTracking(text) {

        clearTimeout(timer);

        setBusy(true);

        spinner.hidden = true;

        label.textContent = "Status check paused";

        retry.hidden = false;

        showMessage(text, "warning");

    }


    // Retrieve forecast execution status
    async function pollStatus() {

        clearTimeout(timer);

        retry.hidden = true;

        try {

            const data = await RetailFlowAPI.get(
                `/forecasts/runs/${encodeURIComponent(currentRun)}`
            );

            const validStatuses = [
                "queued",
                "running",
                "completed",
                "failed"
            ];

            if (!data || !validStatuses.includes(data.status)) {

                throw new Error(
                    "Unexpected forecast status response."
                );

            }

            renderStatus(data.status);

            runId.textContent = data.run_id;

            runHorizon.textContent = data.horizon_weeks;

            runCount.textContent = data.forecast_count;


            // Stop polling when execution finishes
            if (
                data.status === "completed" ||
                data.status === "failed"
            ) {

                setBusy(false);

                if (data.status === "completed") {

                    showMessage(
                        "Forecast completed successfully.",
                        "success"
                    );

                } else {

                    showMessage(
                        "Forecast execution failed. Check the server logs.",
                        "danger"
                    );

                }

                return;

            }

            showMessage(
                "Forecast execution is in progress."
            );


            // Limit automatic polling attempts
            if (++attempts >= 150) {

                pauseTracking(
                    "Automatic tracking paused. The forecast may still be running. Retry the status check."
                );

                return;

            }


            // Check status again after two seconds
            timer = setTimeout(pollStatus, 2000);

        } catch (error) {

            if (error.status === 404) {

                currentRun = "";

                saveRun("");

                renderStatus("unknown");

                setBusy(false);

                showMessage(
                    "Forecast run not found. You may start a new run.",
                    "warning"
                );

            } else {

                pauseTracking(
                    `Unable to check status: ${error.message}`
                );

            }

        }

    }


    // Retry status tracking
    retry.addEventListener("click", () => {

        attempts = 0;

        setBusy(true);

        pollStatus();

    });


    // Handle forecast form submission
    form.addEventListener("submit", async event => {

        event.preventDefault();


        // Prevent repeated submissions
        if (busy || !form.reportValidity()) {

            return;

        }


        // Validate forecast horizon
        if (horizon.valueAsNumber !== 8) {

            showMessage(
                "Forecast horizon must be eight weeks.",
                "danger"
            );

            return;

        }

        setBusy(true);

        retry.hidden = true;

        showMessage("Submitting forecast request...");

        try {


            // Start forecast execution
            const data = await RetailFlowAPI.post(
                "/forecasts/runs",
                {
                    horizon_weeks: 8
                }
            );


            // Validate API response
            if (
                !data ||
                typeof data.run_id !== "string" ||
                !data.run_id
            ) {

                throw new Error(
                    "Forecast run ID missing from response."
                );

            }

            currentRun = data.run_id;

            saveRun(currentRun);

            runId.textContent = currentRun;

            runHorizon.textContent = "8";

            runCount.textContent = "—";

            renderStatus("queued");

            attempts = 0;


            // Begin status tracking
            await pollStatus();

        } catch (error) {

            setBusy(false);

            if (error.status === 409) {

                showMessage(
                    "Another forecast run is already in progress. Wait before trying again.",
                    "danger"
                );

            } else {

                showMessage(
                    `Unable to start forecast: ${error.message}`,
                    "danger"
                );

            }

        }

    });


    // Restore forecast tracking after page refresh
    try {

        currentRun =
            sessionStorage.getItem(storageKey) || "";

    } catch {

        // Optional persistence

    }

    if (currentRun) {

        setBusy(true);

        runId.textContent = currentRun;

        pollStatus();

    } else {

        setBusy(false);

    }

});
