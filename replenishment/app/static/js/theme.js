// Light by default; the chosen theme is remembered on this browser.
(() => {
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  const saved = () => {
    try { return localStorage.getItem("theme") || "light"; } catch { return "light"; }
  };
  let choice = saved();

  const apply = () => {
    const theme = choice === "system" ? (system.matches ? "dark" : "light") : choice;
    document.documentElement.setAttribute("data-bs-theme", theme);
    document.querySelectorAll("[data-theme-value]").forEach((button) => {
      const selected = button.dataset.themeValue === choice;
      button.classList.toggle("active", selected);
      button.setAttribute("aria-pressed", selected);
    });
  };

  apply(); // before the page paints, so there is no flash
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.querySelectorAll("[data-theme-value]").forEach((button) => {
      button.addEventListener("click", () => {
        choice = button.dataset.themeValue;
        try { localStorage.setItem("theme", choice); } catch { /* storage blocked */ }
        apply();
      });
    });
  });
})();
