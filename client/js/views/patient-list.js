import { api } from "../api.js";
import { formatDate, h, message } from "../dom.js";
import { summaryPanel } from "./summary.js";

const PAGE_SIZE = 20;
const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];

export function patientListView(container, { user, notice, isCurrent }) {
  document.title = "Patients - Patient Profiles";
  let query = "";
  let offset = 0;
  let latest = 0;
  let timer;
  const filters = { archived: false, has_allergies: false, blood_group: null };
  const chips = h("div", { class: "filters", role: "group", "aria-label": "Filter patients" });

  const results = h("div", { "aria-live": "polite" });
  const search = h("input", {
    id: "search", type: "search", maxlength: 120, autocomplete: "off", placeholder: "Name or MRN",
    oninput: () => {
      clearTimeout(timer);
      timer = setTimeout(() => { query = search.value.trim(); offset = 0; load(); }, 250);
    },
  });

  container.append(
    h("div", { class: "heading" },
      h("h1", {}, "Patients"),
      h("a", { href: "#/patients/new", class: "button primary" }, "Add patient")),
    notice ? message("success", notice) : "",
    summaryPanel(user, isCurrent),
    h("div", { class: "search" }, h("label", { for: "search" }, "Search patients"), search),
    chips,
    results);

  function change(name, value, text) {
    filters[name] = value;
    offset = 0;
    drawChips();
    results.replaceChildren(); // old rows must not show under the new selection
    // The chips were redrawn, so put keyboard focus back on the one just used.
    [...chips.querySelectorAll("button")].find((b) => b.textContent === text)?.focus();
    load();
  }

  function drawChips() {
    const chip = (text, name, value, pressed) => h("button", {
      type: "button", class: "chip", "aria-pressed": String(pressed),
      onclick: () => change(name, value, text),
    }, text);
    chips.replaceChildren(
      user.role === "admin" ? h("div", { class: "chip-row" },
        chip("Active", "archived", false, !filters.archived),
        chip("Archived", "archived", true, filters.archived)) : "",
      h("div", { class: "chip-row" },
        chip("Has allergies", "has_allergies", !filters.has_allergies, filters.has_allergies),
        BLOOD_GROUPS.map((g) => chip(g, "blood_group", filters.blood_group === g ? null : g, filters.blood_group === g))));
  }

  async function load() {
    const request = ++latest;
    // A second click on the old pager would move the offset out of range.
    results.querySelectorAll(".pager button").forEach((b) => { b.disabled = true; });
    if (!results.hasChildNodes()) results.replaceChildren(h("p", { class: "quiet" }, "Loading patients…"));
    try {
      const params = new URLSearchParams({ q: query, limit: PAGE_SIZE, offset });
      for (const [name, value] of Object.entries(filters)) {
        if (value) params.set(name, value);
      }
      const archived = filters.archived;
      const page = await api("GET", `/patients?${params}`);
      if (request === latest && isCurrent()) draw(page, archived);
    } catch (error) {
      if (request !== latest || !isCurrent()) return;
      results.replaceChildren(message("error", error.message,
        h("button", { type: "button", onclick: load }, "Try again")));
    }
  }

  function draw({ items, total }, archived) {
    if (!total) {
      let empty = "No patients yet. Add the first patient to begin.";
      const filtered = filters.has_allergies || filters.blood_group;
      if (query && (filtered || archived)) empty = `No patients match “${query}” with these filters.`;
      else if (query) empty = `No patients match “${query}”. Check the spelling or search by MRN.`;
      else if (filtered) empty = "No patients match these filters.";
      else if (archived) empty = "No archived patients.";
      results.replaceChildren(h("p", { class: "empty" }, empty));
      return;
    }
    const move = (step) => () => { offset += step; load(); };
    results.replaceChildren(
      h("table", {},
        h("thead", {}, h("tr", {}, ["Name", "MRN", "Date of birth", "Allergies"].map((t) => h("th", { scope: "col" }, t)))),
        h("tbody", {}, items.map((p) => h("tr", {},
          // An archived profile cannot be opened, so it is not a link.
          h("td", {}, archived ? p.full_name : h("a", { href: `#/patients/${p.id}` }, p.full_name)),
          h("td", { class: "mrn" }, p.mrn),
          h("td", {}, formatDate(p.date_of_birth)),
          h("td", { class: p.allergies ? "allergy" : "quiet" }, p.allergies ?? "None recorded"))))),
      h("div", { class: "pager" },
        h("span", {}, `${offset + 1}–${offset + items.length} of ${total}`),
        total > PAGE_SIZE && h("button", { type: "button", disabled: offset === 0, onclick: move(-PAGE_SIZE) }, "Previous"),
        total > PAGE_SIZE && h("button", { type: "button", disabled: offset + items.length >= total, onclick: move(PAGE_SIZE) }, "Next")));
  }

  drawChips();
  load();
}
