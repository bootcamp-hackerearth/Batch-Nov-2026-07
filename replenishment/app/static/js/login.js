const form = document.getElementById("login-form");
const message = document.getElementById("message");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  form.classList.add("was-validated");
  if (!form.checkValidity()) return;

  const button = form.querySelector("button");
  button.disabled = true;
  message.className = "d-none";
  try {
    const userId = form.elements.user_id.value.trim();
    const data = await api("/auth/login", { user_id: userId, password: form.elements.password.value });
    session.save(userId, data);
    window.location.assign("/dashboard");
  } catch (error) {
    message.className = "alert alert-danger";
    message.textContent = error.message;
    button.disabled = false;
  }
});
