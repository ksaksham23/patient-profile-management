import { api } from "../api.js";
import { field, form, formatDate, formatTime, h, message } from "../dom.js";

const ACTIONS = {
  create: "Created the record",
  view: "Viewed the profile",
  view_notes: "Viewed the visit notes",
  update: "Updated the profile",
  add_note: "Added a visit note",
  archive: "Archived the record",
};

export async function patientView(container, { id, user, notice, go, isCurrent }) {
  document.title = "Patient - Patient Profiles";
  const loading = h("p", { class: "quiet" }, "Loading patient…");
  container.append(h("a", { href: "#/patients", class: "back" }, "All patients"), loading);

  let patient, notes;
  try {
    [patient, notes] = await Promise.all([
      api("GET", `/patients/${id}`),
      api("GET", `/patients/${id}/notes`),
    ]);
  } catch (error) {
    loading.replaceWith(message("error", error.message));
    return;
  }
  if (!isCurrent()) return;
  document.title = `${patient.mrn} - Patient Profiles`;

  const facts = [
    ["Date of birth", formatDate(patient.date_of_birth)],
    ["Gender", patient.gender && patient.gender[0].toUpperCase() + patient.gender.slice(1)],
    ["Blood group", patient.blood_group],
    ["Phone", patient.phone],
    ["Emergency contact", patient.emergency_contact],
    ["Last updated", formatTime(patient.updated_at)],
  ];
  const archivePanel = h("div");

  loading.replaceWith(
    notice ? message("success", notice) : "",
    h("div", { class: "heading" },
      h("div", {}, h("h1", {}, patient.full_name), h("p", { class: "mrn" }, patient.mrn)),
      h("div", { class: "actions" },
        h("a", { href: `#/patients/${id}/edit`, class: "button" }, "Edit details"),
        user.role === "admin" && h("button", { type: "button", class: "danger", onclick: confirmArchive }, "Archive"))),
    archivePanel,
    patient.allergies
      ? h("p", { class: "allergy-banner" }, h("strong", {}, "Allergies: "), patient.allergies)
      : h("p", { class: "allergy-banner none" }, "No allergies recorded. Confirm with the patient."),
    h("dl", { class: "facts" }, facts.map(([name, value]) =>
      h("div", {}, h("dt", {}, name), h("dd", { class: value ? null : "quiet" }, value || "Not recorded")))),
    notesSection(id, notes),
    user.role === "admin" ? auditSection(id) : "");

  function confirmArchive() {
    if (archivePanel.hasChildNodes()) return;
    const status = h("div");
    const keep = h("button", { type: "button", onclick: () => archivePanel.replaceChildren() }, "Keep patient");
    const archive = h("button", {
      type: "button", class: "danger solid",
      onclick: async () => {
        archive.disabled = true;
        try {
          await api("DELETE", `/patients/${id}`);
          go("#/patients", `${patient.mrn} archived.`);
        } catch (error) {
          archive.disabled = false;
          status.replaceChildren(message("error", error.message));
        }
      },
    }, "Archive patient");
    archivePanel.replaceChildren(h("section", { class: "confirm", "aria-label": "Confirm archive" },
      h("p", {}, `Archive ${patient.full_name}? The record will leave the patient list, and it cannot be restored from this application. Visit notes are kept in the database.`),
      status, h("div", { class: "actions" }, archive, keep)));
    keep.focus();
  }
}

function notesSection(id, notes) {
  const list = h("ol", { class: "notes" });
  const empty = h("p", { class: "empty" }, "No visit notes yet.");
  const add = (note) => {
    empty.remove();
    list.append(h("li", {},
      h("p", { class: "meta" }, h("strong", {}, note.author_name), ` ${formatTime(note.created_at)}`),
      h("p", { class: "note-text" }, note.summary),
      note.diagnosis && h("p", {}, h("strong", {}, "Diagnosis: "), note.diagnosis)));
  };
  notes.forEach(add);
  return h("section", {},
    h("h2", {}, "Visit notes"),
    h("p", { class: "quiet" }, "Oldest first. Saved notes cannot be changed, so add a new note to correct one."),
    notes.length ? "" : empty, list,
    h("div", { class: "add-note" }, h("h3", {}, "Add a note"),
      form({
        submit: "Save note",
        busy: "Saving…",
        onsubmit: async (values, element) => {
          add(await api("POST", `/patients/${id}/notes`, values));
          element.reset();
        },
      },
      field("Summary", "summary", { type: "textarea", rows: 4, maxlength: 5000, required: true }),
      field("Diagnosis", "diagnosis", { maxlength: 300, autocomplete: "off" }))));
}

function auditSection(id) {
  const body = h("div");
  const load = async () => {
    body.replaceChildren(h("p", { class: "quiet" }, "Loading activity…"));
    try {
      const events = await api("GET", `/patients/${id}/audit`);
      body.replaceChildren(h("ul", { class: "audit" }, events.map((e) => h("li", {},
        h("span", {}, h("strong", {}, e.user_name), ` ${ACTIONS[e.action] ?? e.action}`),
        h("time", { datetime: e.created_at }, formatTime(e.created_at))))));
    } catch (error) {
      body.replaceChildren(message("error", error.message));
    }
  };
  return h("details", { class: "audit-panel", ontoggle: (event) => event.target.open && load() },
    h("summary", {}, "Access history"),
    h("p", { class: "quiet" }, "Latest 100 events, newest first."), body);
}
