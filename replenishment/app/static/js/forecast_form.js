const form = document.getElementById("run-form");
const message = document.getElementById("message");
const button = form.querySelector("button[type=submit]");

const show = (type, text) => {
  message.className = `alert alert-${type} mt-3 mb-0`;
  message.textContent = text;
};

if (session.role !== "planner") {
  button.disabled = true;
  show("warning", "Only a planner can start a forecast run.");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  form.classList.add("was-validated");
  if (!form.checkValidity()) return;

  button.disabled = true; // no double submission
  show("info", "Forecast is running. Please wait.");
  try {
    const run = await api("/forecasts/runs", {
      horizon_weeks: Number(form.elements.horizon_weeks.value),
    });
    show("success", `Forecast run finished. Run ID: ${run.run_id}`);
  } catch (error) {
    show("danger", error.message);
  } finally {
    button.disabled = false;
  }
});
