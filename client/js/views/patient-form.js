import { api } from "../api.js";
import { field, form, h, message } from "../dom.js";

const GENDERS = [["", "Not recorded"], ["female", "Female"], ["male", "Male"], ["other", "Other"]];
const BLOOD_GROUPS = [["", "Not recorded"], ...["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"].map((g) => [g, g])];

export async function patientFormView(container, { id, go, isCurrent }) {
  const title = id ? "Edit patient" : "Add patient";
  document.title = `${title} - Patient Profiles`;
  const back = id ? `#/patients/${id}` : "#/patients";
  let patient = {};
  container.append(h("h1", {}, title));

  if (id) {
    const loading = h("p", { class: "quiet" }, "Loading patient…");
    container.append(loading);
    try {
      patient = await api("GET", `/patients/${id}`);
    } catch (error) {
      loading.replaceWith(message("error", error.message, h("a", { href: "#/patients" }, "Back to patients")));
      return;
    }
    if (!isCurrent()) return;
    loading.remove();
  }

  const today = new Date().toISOString().slice(0, 10);
  container.append(form({
    submit: id ? "Save changes" : "Add patient",
    busy: "Saving…",
    cancel: h("a", { href: back, class: "button" }, "Cancel"),
    onsubmit: async (values) => {
      try {
        const saved = id
          ? await api("PUT", `/patients/${id}`, values)
          : await api("POST", "/patients", values);
        go(`#/patients/${saved.id}`, `${saved.mrn} saved.`);
      } catch (error) {
        if (error.status === 409) error.fields = { mrn: error.message };
        throw error;
      }
    },
  },
  h("div", { class: "form-grid" },
    field("Full name", "full_name", { value: patient.full_name, maxlength: 120, required: true, autocomplete: "off" }),
    field("Medical record number (MRN)", "mrn", {
      value: patient.mrn, maxlength: 30, required: true, autocomplete: "off", hint: "Letters, numbers and hyphens, such as MRN-1006",
    }),
    field("Date of birth", "date_of_birth", { type: "date", value: patient.date_of_birth, min: "1900-01-01", max: today, required: true }),
    field("Gender", "gender", { options: GENDERS, value: patient.gender }),
    field("Phone", "phone", { type: "tel", value: patient.phone, maxlength: 30, autocomplete: "off" }),
    field("Blood group", "blood_group", { options: BLOOD_GROUPS, value: patient.blood_group }),
    field("Allergies", "allergies", { type: "textarea", value: patient.allergies, maxlength: 500, rows: 2, hint: "Leave blank if there are none." }),
    field("Emergency contact", "emergency_contact", { type: "textarea", value: patient.emergency_contact, maxlength: 200, rows: 2, hint: "Name, relationship and phone number" }))));
}
