// Piezas de interfaz compartidas. h() crea nodos con texto plano, nunca HTML:
// lo que escribe la persona no puede inyectar código.
export const brand = JSON.parse(document.getElementById("brand").textContent);

const SVG = "http://www.w3.org/2000/svg";

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props ?? {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "vars") for (const [k, v] of Object.entries(value)) node.style.setProperty(k, v);
    else if (key === "value" || key === "checked") node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

export function icon(name) {
  const svg = document.createElementNS(SVG, "svg");
  const use = document.createElementNS(SVG, "use");
  use.setAttribute("href", `${brand.icons}#${name}`);
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}

export const habitColor = (color) => ({ "--habit": `var(--habit-${color})` });

export function habitBadge(habit) {
  return h(
    "span",
    { class: `badge${habit.image ? " badge-image" : ""}`, vars: habitColor(habit.color) },
    habit.image ? h("img", { src: habit.image, alt: "" }) : icon(habit.icon),
  );
}

export function logo() {
  return h(
    "span",
    { class: "logo" },
    h("img", { src: brand.logo, alt: brand.show_name === false ? brand.name : "" }),
    brand.show_name !== false && h("span", {}, brand.name),
  );
}

export const button = (label, onclick, kind = "") =>
  h("button", { type: "button", class: `btn ${kind}`, onclick }, label);

export const iconButton = (name, label, onclick, extra = {}) =>
  h("button", { type: "button", class: "icon-btn", "aria-label": label, title: label, onclick, ...extra }, icon(name));

export function toast(message, isError = false) {
  const node = h("div", { class: `toast${isError ? " toast-error" : ""}` }, message);
  document.getElementById("toasts").append(node);
  setTimeout(() => node.remove(), 4500);
}

// Ejecuta una acción mostrando el error, si lo hay. Devuelve undefined si falló.
export async function attempt(action) {
  try {
    return await action();
  } catch (error) {
    toast(error.message, true);
    if (error.status === undefined) console.error(error);
  }
}

export function openDialog(title, content, { onclose } = {}) {
  const dialog = h("dialog", { "aria-label": title });
  const close = () => dialog.close();
  dialog.append(
    h("header", { class: "dialog-head" }, h("h2", {}, title), iconButton("ui-close", "Cerrar", close)),
    content,
  );
  dialog.addEventListener("click", (e) => e.target === dialog && close());
  dialog.addEventListener("close", () => {
    dialog.remove();
    onclose?.();
  });
  document.body.append(dialog);
  dialog.showModal();
  return close;
}

export function confirmDialog(title, text, actionLabel) {
  return new Promise((resolve) => {
    let answer = false;
    const close = openDialog(
      title,
      h(
        "div",
        { class: "stack" },
        h("p", {}, text),
        h(
          "div",
          { class: "row end" },
          button("Cancelar", () => close(), "btn-quiet"),
          button(actionLabel, () => { answer = true; close(); }, "btn-danger"),
        ),
      ),
      { onclose: () => resolve(answer) },
    );
  });
}

export function field(label, control, { hint, error } = {}) {
  return h(
    "label",
    { class: "field" },
    h("span", { class: "field-label" }, label),
    control,
    hint && h("span", { class: "field-hint" }, hint),
    error && h("span", { class: "field-error" }, error),
  );
}

export function radioGroup(name, options, value, onchange, className = "segmented") {
  return h(
    "div",
    { class: className, role: "radiogroup", "aria-label": name },
    options.map((option) =>
      h(
        "label",
        { title: option.title, vars: option.vars },
        h("input", {
          type: "radio", name, value: option.value, checked: option.value === value,
          "aria-label": option.title, onchange: () => onchange(option.value),
        }),
        h("span", {}, option.label),
      ),
    ),
  );
}

export const emptyState = (title, text, action) =>
  h("div", { class: "empty" }, h("h2", {}, title), h("p", {}, text), action);

// Globo de ayuda para gráficos: cualquier elemento con data-tip.
const tip = h("div", { class: "tip", role: "tooltip", hidden: true });
document.body.append(tip);
function showTip(event) {
  const target = event.target.closest?.("[data-tip]");
  tip.hidden = !target;
  if (!target) return;
  tip.textContent = target.dataset.tip;
  const box = target.getBoundingClientRect();
  const half = tip.offsetWidth / 2;
  const x = Math.min(Math.max(box.left + box.width / 2, half + 8), innerWidth - half - 8);
  tip.style.left = `${x}px`;
  tip.style.top = `${Math.max(box.top - 8, tip.offsetHeight + 4)}px`;
}
document.addEventListener("pointerover", showTip);
document.addEventListener("focusin", showTip);
document.addEventListener("scroll", () => (tip.hidden = true), true);
addEventListener("hashchange", () => (tip.hidden = true));
