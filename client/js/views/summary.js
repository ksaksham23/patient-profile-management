import { api } from "../api.js";
import { formatTime, h, message } from "../dom.js";
import { ACTIONS } from "./activity.js";

// Loads on its own, so a slow or failed summary never blocks the patient list.
export function summaryPanel(user, isCurrent) {
  const panel = h("section", { class: "summary", "aria-label": "Clinic summary" },
    h("p", { class: "quiet" }, "Loading summary…"));

  const tile = (label, value) =>
    h("div", { class: "tile" }, h("dt", {}, label), h("dd", {}, String(value)));

  async function load() {
    let stats;
    try {
      stats = await api("GET", "/stats");
    } catch (error) {
      if (isCurrent()) {
        panel.replaceChildren(message("error", `Summary not loaded. ${error.message}`,
          h("button", { type: "button", onclick: load }, "Try again")));
      }
      return;
    }
    if (!isCurrent()) return;
    const week = Object.entries(stats.activity_last_7_days);
    const groups = Object.entries(stats.blood_groups).sort();
    panel.replaceChildren(
      h("dl", { class: "tiles" },
        tile("Active patients", stats.active_patients),
        tile("Archived patients", stats.archived_patients),
        tile("Visit notes", stats.visit_notes)),
      groups.length ? h("p", { class: "quiet" },
        `Blood groups: ${groups.map(([group, n]) => `${group} (${n})`).join(", ")}.`) : "",
      h("p", { class: "quiet" }, week.length
        ? `Last 7 days: ${week.map(([action, n]) => `${ACTIONS[action] ?? action} (${n})`).join(", ")}.`
        : "No activity in the last 7 days."),
      stats.recent_activity?.length ? h("details", {},
        h("summary", {}, "Recent activity"),
        h("ul", { class: "audit" }, stats.recent_activity.map((e) => h("li", {},
          h("span", {}, h("strong", {}, e.user_name), ` ${ACTIONS[e.action] ?? e.action} `,
            h("span", { class: "mrn" }, e.mrn)),
          h("time", { datetime: e.created_at }, formatTime(e.created_at)))))) : "");
  }

  load();
  return panel;
}
