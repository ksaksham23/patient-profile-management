import { api } from "../api.js";
import { field, form, h, message } from "../dom.js";

export function staffView(container, { notice, go }) {
  document.title = "Add staff - Patient Profiles";
  container.append(
    h("h1", {}, "Add staff"),
    notice ? message("success", notice) : "",
    form({
      submit: "Create account",
      busy: "Creating…",
      onsubmit: async (values) => {
        try {
          const created = await api("POST", "/users", values);
          go("#/staff", `Account created for ${created.email}.`);
        } catch (error) {
          if (error.status === 409) error.fields = { email: error.message };
          throw error;
        }
      },
    },
    field("Full name", "full_name", { maxlength: 120, required: true, autocomplete: "off" }),
    field("Email", "email", { type: "email", required: true, autocomplete: "off" }),
    field("Role", "role", { options: [["clinician", "Clinician"], ["admin", "Administrator"]], required: true }),
    field("Temporary password", "password", {
      type: "password", maxlength: 128, required: true, autocomplete: "new-password", hint: "At least 10 characters",
    })));
}
