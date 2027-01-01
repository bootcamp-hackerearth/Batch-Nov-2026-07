// Shared navigation, written once and used by every page.
(() => {
  if (!session.token) {
    window.location.replace("/login");
    return;
  }

  const signOut = document.createElement("button");
  signOut.type = "button";
  signOut.className = "btn btn-outline-primary";
  signOut.title = `Signed in as ${session.user} (${session.role})`;
  signOut.textContent = "Sign out";
  signOut.addEventListener("click", () => {
    session.clear();
    window.location.assign("/login");
  });
  document.querySelector(".app-header").append(signOut);

  const current = document.body.dataset.page;
  const groups = {
    Planning: [
      ["dashboard", "Dashboard", "grid"],
      [null, "Sales", "bar-chart"],
      ["forecasts", "Forecasts", "graph-up-arrow"],
      ["accuracy", "Accuracy", "check-circle"],
    ],
    Operations: [
      [null, "Inventory", "box-seam"],
      ["recommendations", "Replenishment", "arrow-left-right"],
      [null, "Purchase orders", "receipt"],
      [null, "Approvals & audit", "clipboard-check"],
    ],
  };

  const link = ([key, label, icon]) => {
    const inner = `<i class="bi bi-${icon}" aria-hidden="true"></i><span class="d-md-none d-lg-inline">${label}</span>`;
    if (!key) {
      return `<li class="nav-item"><span class="nav-link disabled d-flex gap-2" aria-disabled="true" title="${label} (coming later)">${inner}</span></li>`;
    }
    const active = key === current;
    return `<li class="nav-item"><a class="nav-link d-flex gap-2${active ? " active" : ""}" href="/${key}" aria-label="${label}" title="${label}"${active ? ' aria-current="page"' : ""}>${inner}</a></li>`;
  };

  document.getElementById("main-nav").innerHTML = Object.entries(groups)
    .map(([heading, items]) =>
      `<p class="small text-uppercase text-body-secondary mb-1 mt-3 d-md-none d-lg-block">${heading}</p>` +
      `<ul class="nav nav-pills flex-column gap-1">${items.map(link).join("")}</ul>`)
    .join("");

  const shortcuts = [["dashboard", "Home", "grid"], ["forecasts", "Forecast", "graph-up-arrow"],
    ["recommendations", "Replenish", "arrow-left-right"]];
  document.getElementById("bottom-nav").innerHTML = shortcuts
    .map(([key, label, icon]) =>
      `<a class="nav-link${key === current ? " active" : ""}" href="/${key}"><i class="bi bi-${icon} d-block" aria-hidden="true"></i>${label}</a>`)
    .join("") +
    '<button class="nav-link" type="button" data-bs-toggle="offcanvas" data-bs-target="#sidebar"><i class="bi bi-list d-block" aria-hidden="true"></i>More</button>';
})();
