import { api, session } from "../api.js";
import { field, form, h, message } from "../dom.js";

export function loginView(container, { notice, go }) {
  document.title = "Sign in - Patient Profiles";
  container.classList.add("login");
  container.append(
    h("h1", {}, "Patient Profiles"),
    h("p", { class: "lead" }, "Sign in with your clinic account."),
    notice ? message("info", notice) : "",
    form({
      submit: "Sign in",
      busy: "Signing in…",
      onsubmit: async (values) => {
        const result = await api("POST", "/auth/login", values);
        session.set({ token: result.access_token, role: result.role, name: result.full_name });
        go("#/patients");
      },
    },
    field("Email", "email", { type: "email", autocomplete: "username", required: true }),
    field("Password", "password", { type: "password", autocomplete: "current-password", required: true })),
    h("p", { class: "footnote" }, "Demonstration system. Fictional patients only."));
  container.querySelector("input").focus();
}
