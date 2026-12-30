import { formatNumber } from "./utils.js";

const SVG_NS = "http://www.w3.org/2000/svg";

const seriesClasses = [
    "chart-primary",
    "chart-secondary",
    "chart-tertiary"
];

function svgElement(tag, attributes = {}, content = "") {
    const element = document.createElementNS(SVG_NS, tag);

    Object.entries(attributes).forEach(([key, value]) => {
        element.setAttribute(key, value);
    });

    if (content !== "") {
        element.textContent = content;
    }

    return element;
}

function numeric(value) {
    return value !== null &&
        value !== undefined &&
        value !== "" &&
        Number.isFinite(Number(value));
}

export function renderChart(
    container,
    rows,
    series,
    {
        labelKey = "week_start",
        type = "line",
        suffix = "",
        title = "Data chart"
    } = {}
) {
    container.replaceChildren();

    if (!rows.length) {
        container.textContent = "No chart data available.";
        return;
    }

    const values = rows.flatMap(row =>
        series.map(item => row[item.key])
    ).filter(numeric).map(Number);

    if (!values.length) {
        container.textContent = "No numeric chart data available.";
        return;
    }

    const width = 840;
    const height = 300;

    const margin = {
        top: 20,
        right: 24,
        bottom: 65,
        left: 65
    };

    const plotWidth = width - margin.left - margin.right;
    const plotHeight = height - margin.top - margin.bottom;

    const maximum = Math.max(...values, 1) * 1.1;

    const y = value =>
        margin.top + plotHeight -
        Number(value) / maximum * plotHeight;

    const step = plotWidth / rows.length;

    const x = index =>
        margin.left + step * (index + 0.5);

    const svg = svgElement("svg", {
        viewBox: `0 0 ${width} ${height}`,
        role: "img",
        "aria-label": title
    });

    for (let index = 0; index <= 4; index++) {
        const value = maximum * index / 4;
        const position = y(value);

        svg.append(svgElement("line", {
            x1: margin.left,
            x2: width - margin.right,
            y1: position,
            y2: position,
            class: "chart-axis"
        }));

        svg.append(svgElement("text", {
            x: margin.left - 8,
            y: position + 4,
            "text-anchor": "end",
            class: "chart-label"
        }, `${formatNumber(value)}${suffix}`));
    }

    rows.forEach((row, index) => {
        const label = String(row[labelKey] ?? "");

        const shortLabel = /^\d{4}-\d{2}-\d{2}$/.test(label)
            ? label.slice(5)
            : label;

        svg.append(svgElement("text", {
            x: x(index),
            y: height - margin.bottom + 24,
            "text-anchor": "end",
            transform: `rotate(-25 ${x(index)} ${
                height - margin.bottom + 24
            })`,
            class: "chart-label"
        }, shortLabel));
    });

    series.forEach((item, seriesIndex) => {
        const className =
            seriesClasses[seriesIndex % seriesClasses.length];

        let path = "";
        let connected = false;

        rows.forEach((row, index) => {
            const value = row[item.key];

            if (!numeric(value)) {
                connected = false;
                return;
            }

            if (type === "bar") {
                const barWidth = step * 0.7 / series.length;

                const barX = x(index) - step * 0.35 +
                    seriesIndex * barWidth;

                const bar = svgElement("rect", {
                    x: barX,
                    y: y(value),
                    width: Math.max(barWidth - 3, 1),
                    height: Math.max(y(0) - y(value), 0),
                    rx: 3,
                    class: className
                });

                bar.append(svgElement(
                    "title",
                    {},
                    `${row[labelKey]}: ${item.label} ${
                        formatNumber(value)
                    }${suffix}`
                ));

                svg.append(bar);
            } else {
                path += `${connected ? "L" : "M"} ${
                    x(index)
                } ${y(value)} `;

                connected = true;

                const point = svgElement("circle", {
                    cx: x(index),
                    cy: y(value),
                    r: 4,
                    class: className
                });

                point.append(svgElement(
                    "title",
                    {},
                    `${row[labelKey]}: ${item.label} ${
                        formatNumber(value)
                    }${suffix}`
                ));

                svg.append(point);
            }
        });

        if (type === "line" && path) {
            const line = svgElement("path", {
                d: path,
                class: className,
                "stroke-width": 2.5,
                "stroke-linejoin": "round",
                "stroke-linecap": "round"
            });

            line.style.fill = "none";

            svg.append(line);
        }
    });

    container.append(svg);

    const legend = document.createElement("div");
    legend.className = "chart-legend";

    series.forEach((item, index) => {
        const label = document.createElement("span");

        const marker = svgElement("svg", {
            width: 12,
            height: 12,
            viewBox: "0 0 12 12"
        });

        marker.style.display = "inline-block";
        marker.style.width = "12px";
        marker.style.marginRight = "6px";

        marker.append(svgElement("rect", {
            width: 10,
            height: 10,
            rx: 2,
            class: seriesClasses[index % seriesClasses.length]
        }));

        label.append(marker, document.createTextNode(item.label));

        legend.append(label);
    });

    container.append(legend);
}

export function renderTableRows(body, rows, columns) {
    body.replaceChildren();

    rows.forEach(row => {
        const tr = document.createElement("tr");

        columns.forEach(column => {
            const td = document.createElement("td");

            const value = typeof column === "function"
                ? column(row)
                : row[column];

            if (value instanceof Node) {
                td.append(value);
            } else {
                td.textContent = value ?? "—";
            }

            tr.append(td);
        });

        body.append(tr);
    });
}

export function statusPill(label, type = "neutral") {
    const span = document.createElement("span");

    span.className = `status-pill status-${type}`;
    span.textContent = label;

    return span;
}

export function modelLabel(model) {
    const names = {
        lgbm_v1: "LightGBM",
        lightgbm: "LightGBM",
        seasonal_naive: "Seasonal naive",
        seasonal_naive_v1: "Seasonal naive"
    };

    return names[model] || model || "—";
}

export function formatPercent(value) {
    if (!numeric(value)) {
        return "—";
    }

    return `${Number(value).toFixed(2)}%`;
}

export function unwrapRows(response) {
    if (Array.isArray(response)) {
        return response;
    }

    if (Array.isArray(response?.value)) {
        return response.value;
    }

    throw new Error("Unexpected list response from the backend.");
}