
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = id => document.getElementById(id);
    const content = $("dashboardContent");
    const message = $("dashboardMessage");
    const refreshButton = $("refreshDashboard");
    const chartSection = $("recommendationChartSection");
    const chartMessage = $("dashboardChartMessage");

    const numberFormatter = new Intl.NumberFormat("en-IN");

    let loading = false;
    let chart = null;
    let currentSummary = null;

    const countFields = {
        totalSkus: "total_skus",
        activeSkus: "active_skus",
        totalStores: "total_stores",
        totalWeeklySales: "total_weekly_sales",
        totalDailySales: "total_daily_sales",
        latestForecastCount: "latest_forecast_count",
        completedForecastRuns: "completed_forecast_runs",
        totalForecastRuns: "total_forecast_runs",
        forecastCompletedCount: "completed_forecast_runs",
        totalRecommendations: "total_recommendations",
        dashboardPending: "pending_recommendations",
        dashboardApproved: "approved_recommendations",
        dashboardAutoApproved: "auto_approved_recommendations",
        dashboardRejected: "rejected_recommendations"
    };

    const runStatuses = {
        queued: ["Queued", "text-bg-secondary"],
        running: ["Running", "text-bg-info"],
        completed: ["Completed", "text-bg-success"],
        failed: ["Failed", "text-bg-danger"]
    };

    function showMessage(type, text) {
        message.className = `alert alert-${type}`;
        message.textContent = text;
        message.hidden = false;
    }

    function setLoading(value) {
        loading = value;
        refreshButton.disabled = value;
        $("dashboardSpinner").hidden = !value;
        $("dashboardRefreshIcon").hidden = value;
        $("dashboardRefreshLabel").textContent = value
            ? "Loading..."
            : "Refresh";
        content.setAttribute("aria-busy", String(value));
    }

    function validateSummary(data) {
        if (!data || typeof data !== "object") return false;

        const validCounts = Object.values(countFields).every(field =>
            Number.isInteger(data[field]) && data[field] >= 0
        );

        if (!validCounts) return false;

        const statusTotal =
            data.pending_recommendations +
            data.approved_recommendations +
            data.auto_approved_recommendations +
            data.rejected_recommendations;

        if (
            statusTotal !== data.total_recommendations ||
            data.active_skus > data.total_skus ||
            data.completed_forecast_runs > data.total_forecast_runs
        ) {
            return false;
        }

        const run = data.latest_forecast_run;

        if (run === null) return true;

        return Boolean(
            run &&
            typeof run.run_id === "string" &&
            run.run_id.length > 0 &&
            Object.prototype.hasOwnProperty.call(runStatuses, run.status) &&
            Number.isInteger(run.horizon_weeks) &&
            run.horizon_weeks > 0 &&
            typeof run.created_at === "string" &&
            run.created_at.length > 0
        );
    }

    function renderMetrics(data) {
        Object.entries(countFields).forEach(([elementId, field]) => {
            $(elementId).textContent = numberFormatter.format(data[field]);
        });
    }

    function renderLatestRun(run) {
        $("noForecastRun").hidden = run !== null;
        $("latestRunDetails").hidden = run === null;

        if (!run) return;

        const [label, className] = runStatuses[run.status];
        const status = $("latestRunStatus");

        status.className = `badge ${className}`;
        status.textContent = label;

        $("latestRunId").textContent = run.run_id;
        $("latestRunHorizon").textContent = `${run.horizon_weeks} weeks`;

        // Preserve the server timestamp without assuming a timezone.
        $("latestRunCreatedAt").textContent =
            run.created_at.replace("T", " ");
    }

    function destroyChart() {
        if (chart) {
            chart.destroy();
            chart = null;
        }
    }

    function showChartMessage(text) {
        chartSection.hidden = true;
        chartMessage.textContent = text;
        chartMessage.hidden = false;
    }

    function renderChart(data) {
        destroyChart();
        chartMessage.hidden = true;

        if (data.total_recommendations === 0) {
            showChartMessage("No recommendations available for the chart.");
            return;
        }

        if (typeof Chart === "undefined") {
            showChartMessage(
                "Chart unavailable. Recommendation counts are displayed below."
            );
            return;
        }

        const styles = getComputedStyle($("mainContent"));
        const themeColor = name => styles.getPropertyValue(name).trim();

        const labels = [
            "Pending approval",
            "Approved",
            "Auto approved",
            "Rejected"
        ];

        const values = [
            data.pending_recommendations,
            data.approved_recommendations,
            data.auto_approved_recommendations,
            data.rejected_recommendations
        ];

        chartSection.hidden = false;

        try {
            chart = new Chart($("recommendationChart"), {
                type: "doughnut",
                data: {
                    labels,
                    datasets: [{
                        data: values,
                        backgroundColor: [
                            themeColor("--dashboard-pending"),
                            themeColor("--dashboard-approved"),
                            themeColor("--dashboard-auto-approved"),
                            themeColor("--dashboard-rejected")
                        ],
                        borderColor: themeColor("--app-surface"),
                        borderWidth: 3,
                        hoverOffset: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "68%",
                    animation: false,
                    plugins: {
                        legend: {
                            display: false
                        },
                        tooltip: {
                            callbacks: {
                                label(context) {
                                    const value = context.raw;
                                    const percentage =
                                        value / data.total_recommendations * 100;

                                    return `${context.label}: ${numberFormatter.format(value)} (${percentage.toFixed(1)}%)`;
                                }
                            }
                        }
                    }
                }
            });
        } catch (error) {
            destroyChart();
            showChartMessage(
                "Unable to display the chart. Recommendation counts are still available."
            );
            console.error("Dashboard chart error:", error);
        }
    }

    async function loadDashboard() {
        if (loading) return;

        setLoading(true);
        destroyChart();
        currentSummary = null;
        content.hidden = true;

        showMessage("info", "Loading dashboard statistics...");

        try {
            const data = await RetailFlowAPI.get("/dashboard/summary");

            if (!validateSummary(data)) {
                throw new Error("Invalid dashboard summary data");
            }

            currentSummary = data;

            renderMetrics(data);
            renderLatestRun(data.latest_forecast_run);

            content.hidden = false;
            renderChart(data);

            $("dashboardUpdatedAt").textContent =
                `Last refreshed: ${new Date().toLocaleString("en-IN")}`;

            const empty =
                data.total_skus === 0 &&
                data.total_stores === 0 &&
                data.total_daily_sales === 0 &&
                data.total_weekly_sales === 0 &&
                data.total_forecast_runs === 0 &&
                data.total_recommendations === 0;

            if (empty) {
                showMessage("warning", "No business data is available yet.");
            } else {
                message.hidden = true;
            }
        } catch (error) {
            currentSummary = null;
            destroyChart();
            content.hidden = true;

            showMessage(
                "danger",
                `Unable to load dashboard statistics. ${error.message}. Please refresh to retry.`
            );
        } finally {
            setLoading(false);
        }
    }

    refreshButton.addEventListener("click", loadDashboard);

    // Redraw the chart whenever the application theme changes.
    const themeObserver = new MutationObserver(() => {
        if (currentSummary && !content.hidden) {
            renderChart(currentSummary);
        }
    });

    themeObserver.observe(document.documentElement, {
        attributes: true,
        attributeFilter: ["data-bs-theme"]
    });

    loadDashboard();
});
