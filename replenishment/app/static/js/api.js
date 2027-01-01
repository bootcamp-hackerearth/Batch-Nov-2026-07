// One place for the token and for calls to /api/v1.
const session = {
  get token() { return sessionStorage.getItem("token"); },
  get role() { return sessionStorage.getItem("role"); },
  get user() { return sessionStorage.getItem("user"); },
  save(user, { token, role }) {
    sessionStorage.setItem("user", user);
    sessionStorage.setItem("token", token);
    sessionStorage.setItem("role", role);
  },
  clear() { sessionStorage.clear(); },
};

async function api(path, body) {
  const headers = {};
  if (session.token) headers.Authorization = `Bearer ${session.token}`;
  if (body) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method: body ? "POST" : "GET",
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("Cannot reach the server. Check that it is running.");
  }

  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && path !== "/auth/login") {
    session.clear();
    window.location.assign("/login");
  }
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}
