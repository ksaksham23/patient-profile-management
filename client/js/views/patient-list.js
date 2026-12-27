import { api } from "../api.js";
import { formatDate, h, message } from "../dom.js";

const PAGE_SIZE = 20;

export function patientListView(container, { notice, isCurrent }) {
  document.title = "Patients - Patient Profiles";
  let query = "";
  let offset = 0;
  let latest = 0;
  let timer;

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
    h("div", { class: "search" }, h("label", { for: "search" }, "Search patients"), search),
    results);

  async function load() {
    const request = ++latest;
    if (!results.hasChildNodes()) results.replaceChildren(h("p", { class: "quiet" }, "Loading patients…"));
    try {
      const page = await api("GET", `/patients?${new URLSearchParams({ q: query, limit: PAGE_SIZE, offset })}`);
      if (request === latest && isCurrent()) draw(page);
    } catch (error) {
      if (request !== latest || !isCurrent()) return;
      results.replaceChildren(message("error", error.message,
        h("button", { type: "button", onclick: load }, "Try again")));
    }
  }

  function draw({ items, total }) {
    if (!total) {
      results.replaceChildren(h("p", { class: "empty" }, query
        ? `No patients match “${query}”. Check the spelling or search by MRN.`
        : "No patients yet. Add the first patient to begin."));
      return;
    }
    const move = (step) => () => { offset += step; load(); };
    results.replaceChildren(
      h("table", {},
        h("thead", {}, h("tr", {}, ["Name", "MRN", "Date of birth", "Allergies"].map((t) => h("th", { scope: "col" }, t)))),
        h("tbody", {}, items.map((p) => h("tr", {},
          h("td", {}, h("a", { href: `#/patients/${p.id}` }, p.full_name)),
          h("td", { class: "mrn" }, p.mrn),
          h("td", {}, formatDate(p.date_of_birth)),
          h("td", { class: p.allergies ? "allergy" : "quiet" }, p.allergies ?? "None recorded"))))),
      h("div", { class: "pager" },
        h("span", {}, `${offset + 1}–${offset + items.length} of ${total}`),
        total > PAGE_SIZE && h("button", { type: "button", disabled: offset === 0, onclick: move(-PAGE_SIZE) }, "Previous"),
        total > PAGE_SIZE && h("button", { type: "button", disabled: offset + items.length >= total, onclick: move(PAGE_SIZE) }, "Next")));
  }

  load();
}
