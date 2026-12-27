// Builds elements without innerHTML: strings always become text nodes, so patient
// data can never run as markup.
export function h(tag, props = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (name.startsWith("on")) element.addEventListener(name.slice(2), value);
    else element.setAttribute(name, value === true ? "" : value);
  }
  element.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return element;
}

export function message(kind, text, ...actions) {
  return h("div", { class: `message ${kind}`, role: kind === "error" ? "alert" : "status" },
    h("p", {}, text), ...actions);
}

let nextId = 0;

// A labelled control with space for its own error.
export function field(label, name, { type = "text", options, value, hint, ...attributes } = {}) {
  const id = `field-${++nextId}`;
  const describedBy = `${id}-error${hint ? ` ${id}-hint` : ""}`;
  const shared = { id, name, "aria-describedby": describedBy, ...attributes };
  let control;
  if (options) {
    control = h("select", shared, options.map(([v, text]) => h("option", { value: v }, text)));
  } else if (type === "textarea") {
    control = h("textarea", shared);
  } else {
    control = h("input", { type, ...shared });
  }
  control.value = value ?? (options ? options[0][0] : "");
  return h("div", { class: `field field-${name}` },
    h("label", { for: id }, label, attributes.required ? null : h("span", { class: "optional" }, " (optional)")),
    hint && h("p", { class: "hint", id: `${id}-hint` }, hint),
    control,
    h("p", { class: "field-error", id: `${id}-error` }));
}

export function showErrors(form, fields) {
  let first;
  for (const control of form.elements) {
    if (!control.name) continue;
    const text = fields[control.name] ?? "";
    control.toggleAttribute("aria-invalid", false);
    if (text) {
      control.setAttribute("aria-invalid", "true");
      first ??= control;
    }
    document.getElementById(`${control.id}-error`).textContent = text;
  }
  first?.focus();
}

// Runs a submit handler once at a time and keeps typed values if it fails.
export function form({ submit, busy, onsubmit, cancel }, ...children) {
  const button = h("button", { type: "submit", class: "primary" }, submit);
  const status = h("div", { "aria-live": "polite" });
  const element = h("form", { novalidate: true }, ...children, status,
    h("div", { class: "actions" }, button, cancel));
  element.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    const values = Object.fromEntries(new FormData(element));
    const missing = {};
    for (const control of element.elements) {
      if (control.required && !control.value.trim()) missing[control.name] = "This is required.";
    }
    showErrors(element, missing);
    status.replaceChildren();
    if (Object.keys(missing).length) return;

    button.disabled = true;
    button.textContent = busy;
    try {
      await onsubmit(values, element);
    } catch (error) {
      if (error.status === undefined) console.error(error);
      const fields = error.fields ?? {};
      showErrors(element, fields);
      status.replaceChildren(message("error", error.message));
    } finally {
      button.disabled = false;
      button.textContent = submit;
    }
  });
  return element;
}

export const formatDate = (iso) => {
  const [year, month, day] = iso.split("-").map(Number); // avoids a timezone shift
  return new Date(year, month - 1, day).toLocaleDateString("en-GB", { dateStyle: "medium" });
};

export const formatTime = (iso) =>
  new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
