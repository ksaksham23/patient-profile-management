import { session } from "./api.js";
import { h } from "./dom.js";
import { loginView } from "./views/login.js";
import { patientFormView } from "./views/patient-form.js";
import { patientListView } from "./views/patient-list.js";
import { patientView } from "./views/patient.js";
import { staffView } from "./views/staff.js";

const view = document.getElementById("view");
const topbar = document.getElementById("topbar");
let notice = null; // one message carried to the next screen
let visit = 0;

export function go(hash, text = null) {
  notice = text;
  if (location.hash === hash) render();
  else location.hash = hash;
}

const routes = [
  [/^#\/patients$/, patientListView],
  [/^#\/patients\/new$/, patientFormView],
  [/^#\/patients\/(\d+)$/, patientView],
  [/^#\/patients\/(\d+)\/edit$/, patientFormView],
  [/^#\/staff$/, staffView, "admin"],
];

function drawTopbar(user) {
  topbar.hidden = !user;
  if (!user) return topbar.replaceChildren();
  const link = (href, text) =>
    h("a", { href, "aria-current": location.hash.startsWith(href) && "page" }, text);
  topbar.replaceChildren(
    h("div", { class: "topbar-inner" },
      h("a", { href: "#/patients", class: "brand" }, "Patient Profiles"),
      h("nav", { "aria-label": "Main" },
        link("#/patients", "Patients"),
        user.role === "admin" && link("#/staff", "Add staff")),
      h("div", { class: "account" },
        h("span", {}, user.name, h("small", {}, user.role === "admin" ? "Administrator" : "Clinician")),
        h("button", { type: "button", onclick: () => { session.clear(); go("#/login", "You have signed out."); } },
          "Sign out"))));
}

function render() {
  const user = session.get();
  const message = notice;
  notice = null;
  // Each visit gets its own container, so a slow reply cannot draw over a newer screen.
  const container = h("div", { class: "screen" });
  const thisVisit = ++visit;
  view.replaceChildren(container);
  view.focus({ preventScroll: true }); // keyboard and screen-reader users start at the new screen
  drawTopbar(user);
  scrollTo(0, 0);

  if (!user) return loginView(container, { notice: message, go });
  const match = routes
    .map(([pattern, draw, role]) => ({ found: location.hash.match(pattern), draw, role }))
    .find(({ found, role }) => found && (!role || role === user.role));
  if (!match) return go("#/patients", message);
  match.draw(container, {
    id: match.found[1], user, notice: message, go, isCurrent: () => visit === thisVisit,
  });
}

window.addEventListener("hashchange", render);
window.addEventListener("session-expired", () =>
  go("#/login", "Your session has ended. Sign in again to continue."));
render();
