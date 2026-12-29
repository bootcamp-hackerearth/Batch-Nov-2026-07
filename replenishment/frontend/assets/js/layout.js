
import { CONFIG } from "./config.js";

import {
    getStoredValue,
    setStoredValue
} from "./utils.js";

const planningPages = [
    {
        id: "dashboard",
        title: "Dashboard",
        icon: "grid-1x2",
        href: "index.html"
    },
    {
        id: "sales",
        title: "Sales",
        icon: "bar-chart-line",
        href: "sales.html"
    },
    {
        id: "forecasts",
        title: "Forecasts",
        icon: "graph-up-arrow",
        href: "forecasts.html"
    },
    {
        id: "accuracy",
        title: "Accuracy",
        icon: "bullseye",
        href: "accuracy.html"
    }
];

const operationPages = [
    {
        id: "inventory",
        title: "Inventory",
        icon: "boxes",
        href: "inventory.html"
    },
    {
        id: "recommendations",
        title: "Replenishment",
        icon: "arrow-left-right",
        href: "recommendations.html"
    },
    {
        id: "orders",
        title: "Purchase orders",
        icon: "receipt",
        href: "orders.html"
    },
    {
        id: "approvals",
        title: "Approvals & audit",
        icon: "clipboard-check",
        href: "approvals.html"
    }
];

const allPages = [
    ...planningPages,
    ...operationPages
];

function brandMarkup() {
    return `
        <a class="brand" href="index.html"
           aria-label="RetailFlow home">

            <span class="brand-icon">
                <i class="bi bi-graph-up-arrow"
                   aria-hidden="true"></i>
            </span>

            <span class="brand-name">RetailFlow</span>
        </a>
    `;
}

function navMarkup(pages, activePage) {
    return pages.map((page) => {
        const active = page.id === activePage;

        return `
            <a href="${page.href}"
               class="sidebar-link ${active ? "active" : ""}"
               title="${page.title}"
               aria-label="${page.title}"
               ${active ? 'aria-current="page"' : ""}>

                <i class="bi bi-${page.icon}"
                   aria-hidden="true"></i>

                <span class="nav-label">
                    ${page.title}
                </span>
            </a>
        `;
    }).join("");
}

function navigationMarkup(activePage) {
    return `
        <nav aria-label="Main navigation">

            <div class="nav-group-title">Planning</div>

            <div class="sidebar-nav">
                ${navMarkup(planningPages, activePage)}
            </div>

            <div class="nav-group-title">Operations</div>

            <div class="sidebar-nav">
                ${navMarkup(operationPages, activePage)}
            </div>

        </nav>
    `;
}

function profileMarkup() {
    return `
        <div class="sidebar-profile">

            <span class="profile-avatar"
                  aria-hidden="true">MS</span>

            <div class="profile-details">
                <div class="profile-name">Shameem</div>
                <div class="profile-role">
                    Planner · POD 07
                </div>
            </div>

        </div>
    `;
}

function bottomLink(id, title, icon, activePage) {
    const page = allPages.find((item) => item.id === id);

    return `
        <a href="${page.href}"
           class="mobile-bottom-link
                  ${id === activePage ? "active" : ""}"
           ${id === activePage ? 'aria-current="page"' : ""}>

            <i class="bi bi-${icon}"
               aria-hidden="true"></i>

            <span>${title}</span>
        </a>
    `;
}

export function initLayout() {
    const activePage = document.body.dataset.page;

    const sidebar = document.getElementById("sidebar");
    const header = document.getElementById("appHeader");
    const footer = document.getElementById("appFooter");
    const drawer = document.getElementById("mobileDrawer");
    const bottom = document.getElementById("mobileBottomNav");

    sidebar.innerHTML = `
        ${brandMarkup()}
        ${navigationMarkup(activePage)}
        ${profileMarkup()}
    `;

    header.innerHTML = `
        <button id="sidebarToggle"
                class="icon-button"
                type="button"
                aria-label="Toggle navigation"
                aria-controls="sidebar"
                aria-expanded="true">

            <i class="bi bi-list" aria-hidden="true"></i>
        </button>

        <div class="mobile-brand">
            <span class="brand-icon">
                <i class="bi bi-graph-up-arrow"
                   aria-hidden="true"></i>
            </span>
            RetailFlow
        </div>

        <div class="store-control">

            <label for="globalStoreSelect"
                   class="control-label">
                Workspace store
            </label>

            <select id="globalStoreSelect"
                    class="form-select form-select-sm"
                    disabled>

                <option value="">Loading stores...</option>
            </select>

        </div>

        <div class="topbar-actions">

            <div class="connection-status"
                 id="connectionStatus"
                 data-state="checking"
                 role="status">

                <span class="connection-dot"></span>
                <span id="connectionText">Connecting</span>
            </div>

            <label for="themeSelect"
                   class="visually-hidden">
                Theme preference
            </label>

            <select id="themeSelect"
                    class="form-select theme-select">

                <option value="light">Light</option>
                <option value="dark">Dark</option>
                <option value="system">System</option>

            </select>

        </div>
    `;

    footer.innerHTML = `
        <span>
            RetailFlow · Demand Forecasting & Replenishment
        </span>
        <span>UST Capstone · POD 07 · Sprint 3</span>
    `;

    drawer.innerHTML = `
        <div class="offcanvas-header">

            <h2 class="offcanvas-title fs-5"
                id="mobileDrawerTitle">
                RetailFlow
            </h2>

            <button type="button"
                    class="btn-close"
                    data-bs-dismiss="offcanvas"
                    aria-label="Close navigation">
            </button>

        </div>

        <div class="offcanvas-body">
            ${navigationMarkup(activePage)}
            ${profileMarkup()}
        </div>
    `;

    bottom.innerHTML = `
        ${bottomLink(
            "dashboard", "Home", "grid-1x2", activePage
        )}

        ${bottomLink(
            "forecasts", "Forecast", "graph-up-arrow",
            activePage
        )}

        ${bottomLink(
            "inventory", "Stock", "boxes", activePage
        )}

        <button type="button"
                class="mobile-bottom-link"
                data-bs-toggle="offcanvas"
                data-bs-target="#mobileDrawer"
                aria-controls="mobileDrawer">

            <i class="bi bi-list" aria-hidden="true"></i>
            <span>More</span>

        </button>
    `;

    initSidebar();
}

function initSidebar() {
    const shell = document.getElementById("appShell");
    const toggle = document.getElementById("sidebarToggle");
    const drawer = document.getElementById("mobileDrawer");

    const mobile = window.matchMedia(
        "(max-width: 767px)"
    );

    function updateSidebar(collapsed) {
        shell.classList.toggle(
            "sidebar-collapsed",
            collapsed
        );

        toggle.setAttribute(
            "aria-expanded",
            String(!collapsed)
        );
    }

    function updateToggleTarget() {
        toggle.setAttribute(
            "aria-controls",
            mobile.matches ? "mobileDrawer" : "sidebar"
        );

        if (mobile.matches) {
            toggle.setAttribute("aria-expanded", "false");
        } else {
            updateSidebar(
                shell.classList.contains("sidebar-collapsed")
            );
        }
    }

    updateSidebar(
        getStoredValue(
            CONFIG.STORAGE.SIDEBAR,
            "expanded"
        ) === "collapsed"
    );

    updateToggleTarget();

    toggle.addEventListener("click", () => {
        if (mobile.matches) {
            bootstrap.Offcanvas
                .getOrCreateInstance(drawer)
                .show();

            return;
        }

        const collapsed = !shell.classList.contains(
            "sidebar-collapsed"
        );

        updateSidebar(collapsed);

        setStoredValue(
            CONFIG.STORAGE.SIDEBAR,
            collapsed ? "collapsed" : "expanded"
        );
    });

    drawer.addEventListener("shown.bs.offcanvas", () => {
        toggle.setAttribute("aria-expanded", "true");
    });

    drawer.addEventListener("hidden.bs.offcanvas", () => {
        updateToggleTarget();
    });

    mobile.addEventListener("change", () => {
        if (!mobile.matches) {
            bootstrap.Offcanvas
                .getInstance(drawer)
                ?.hide();
        }

        updateToggleTarget();
    });
}
