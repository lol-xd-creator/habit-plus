import { api } from "../api.js";
import { button, field, h, habitBadge, habitColor, icon, radioGroup, toast } from "../ui.js";
import { WEEKDAYS, capitalize, goalText } from "../format.js";

const COLORS = { coral: "Coral", amber: "Ámbar", leaf: "Hoja", teal: "Turquesa", sky: "Cielo", indigo: "Índigo", plum: "Ciruela", rose: "Rosa" };
const EXTRA_ICONS = ["star", "heart", "sun", "plant", "target", "brush", "code", "pet"];
const CATEGORIES = { movement: "Movimiento", nutrition: "Alimentación", rest: "Descanso", mind: "Mente", growth: "Crecimiento", home: "Hogar y vida", other: "Otros" };
const MAX_IMAGE = 3 * 1024 * 1024;

export async function habitFormView(ctx, id) {
  const [templates, habit] = await Promise.all([api.templates(), id ? api.habit(id) : null]);
  const icons = [...templates.map((t) => t.icon), ...EXTRA_ICONS];
  if (habit) return form(ctx, icons, habit);
  const page = h("div", { class: "page" });
  const showForm = (values) => {
    page.replaceChildren(form(ctx, icons, values, showCatalog));
    scrollTo(0, 0);
  };
  const showCatalog = () => page.replaceChildren(catalog(templates, showForm));
  showCatalog();
  return page;
}

function catalog(templates, choose) {
  const groups = Object.entries(CATEGORIES)
    .map(([key, label]) => [label, templates.filter((t) => t.category === key)])
    .filter(([, items]) => items.length);
  const start = (template) =>
    choose(template
      ? { ...template, template: template.slug }
      : { name: "", description: "", icon: "star", color: "teal", category: "other", period: "day", target: 1, unit: "" });
  return h(
    "div",
    { class: "stack-l" },
    h(
      "header",
      { class: "page-head" },
      h("div", {}, h("h1", {}, "¿Qué hábito quieres sumar?"), h("p", { class: "muted" }, "Elige uno y ajústalo a tu ritmo.")),
      button([icon("ui-plus"), "Crear uno propio"], () => start(null), "btn-primary"),
    ),
    groups.map(([label, items]) =>
      h(
        "section",
        { class: "group" },
        h("h2", {}, label),
        h(
          "div",
          { class: "catalog" },
          items.map((t) =>
            h(
              "button",
              { type: "button", class: "catalog-item", onclick: () => start(t) },
              habitBadge(t),
              h("span", { class: "card-text" }, h("strong", {}, t.name), h("span", { class: "card-meta" }, goalText(t))),
            ),
          ),
        ),
      ),
    ),
  );
}

function form(ctx, icons, initial, back) {
  const isNew = !initial.id;
  const state = { weekdays: [0, 1, 2, 3, 4, 5, 6], start_date: ctx.user.today, image: null, ...initial };
  let file = null;
  let preview = state.image;
  const errors = h("p", { class: "form-error", role: "alert" });

  const input = (key, props = {}) =>
    h("input", { value: state[key], oninput: (e) => { state[key] = e.target.value; draw(); }, ...props });

  // Encabezado con vista previa en vivo.
  const head = h("div", { class: "form-preview" });
  const imageBox = h("div", { class: "row" });
  const iconPicker = radioGroup(
    "Icono",
    icons.map((name) => ({ value: name, label: icon(name), title: name.replaceAll("-", " ") })),
    state.icon,
    (value) => { state.icon = value; draw(); },
    "picker",
  );
  const weekdays = h(
    "div",
    { class: "chips", role: "group", "aria-label": "Días de la semana" },
    WEEKDAYS.map((name, i) =>
      h(
        "label",
        { title: capitalize(name) },
        h("input", {
          type: "checkbox", checked: state.weekdays.includes(i), "aria-label": capitalize(name),
          onchange: (e) => {
            state.weekdays = e.target.checked ? [...state.weekdays, i].sort() : state.weekdays.filter((d) => d !== i);
            draw();
          },
        }),
        h("span", {}, "LMXJVSD"[i]),
      ),
    ),
  );
  const weekdaysField = h("div", { class: "field" }, h("span", { class: "field-label" }, "¿Qué días?"), weekdays);

  const fileInput = h("input", {
    type: "file", accept: "image/png,image/jpeg,image/webp,image/gif", class: "visually-hidden",
    onchange: () => {
      const chosen = fileInput.files[0];
      fileInput.value = "";
      if (!chosen) return;
      if (chosen.size > MAX_IMAGE) return toast("La imagen no puede superar 3 MB.", true);
      if (file) URL.revokeObjectURL(preview);
      file = chosen;
      preview = URL.createObjectURL(file);
      draw();
    },
  });

  function draw() {
    head.replaceChildren(
      habitBadge({ ...state, image: preview }),
      h("div", {}, h("h1", {}, state.name || "Nuevo hábito"), h("p", { class: "muted" }, goalText({ ...state, target: Number(state.target) || 1 }))),
    );
    weekdaysField.hidden = state.period !== "day";
    iconPicker.parentElement?.toggleAttribute("hidden", Boolean(preview));
    imageBox.replaceChildren(
      h("label", { class: "btn btn-quiet" }, fileInput, preview ? "Cambiar imagen" : "Subir una imagen"),
      ...(preview ? [button("Quitar imagen", () => { file = null; preview = null; draw(); }, "btn-quiet")] : []),
    );
  }

  async function submit(event) {
    event.preventDefault();
    errors.textContent = "";
    if (state.period === "day" && !state.weekdays.length) {
      errors.textContent = "Elige al menos un día de la semana.";
      return;
    }
    const data = {
      name: state.name.trim(), description: state.description.trim(), icon: state.icon, color: state.color,
      category: state.category, period: state.period, target: Number(state.target), unit: state.unit.trim(),
      weekdays: state.period === "day" ? state.weekdays : [0, 1, 2, 3, 4, 5, 6], start_date: state.start_date,
    };
    if (isNew && state.template) data.template = state.template;
    let body = data;
    if (file) {
      body = new FormData();
      for (const [key, value] of Object.entries(data)) [value].flat().forEach((v) => body.append(key, v));
      body.append("image", file);
    } else if (!preview && !isNew) data.image = null;
    save.disabled = true;
    try {
      const saved = await api.saveHabit(initial.id, body);
      toast(isNew ? `${saved.name} ya está en tu lista.` : "Cambios guardados.");
      ctx.go(isNew ? "/hoy" : `/habitos/${saved.id}`);
    } catch (error) {
      errors.textContent = error.message;
      save.disabled = false;
    }
  }

  const save = h("button", { class: "btn btn-primary" }, isNew ? "Crear hábito" : "Guardar cambios");
  const view = h(
    "form",
    { class: "page habit-form", onsubmit: submit },
    head,
    h(
      "section",
      { class: "panel stack" },
      field("Nombre", input("name", { required: true, maxlength: 80 })),
      field("Descripción (opcional)", input("description", { maxlength: 240 })),
      field(
        "Categoría",
        h("select", { onchange: (e) => (state.category = e.target.value) },
          Object.entries(CATEGORIES).map(([value, label]) => h("option", { value, selected: value === state.category }, label))),
      ),
    ),
    h(
      "section",
      { class: "panel stack" },
      h("h2", {}, "¿Con qué frecuencia?"),
      radioGroup("Frecuencia", [
        { value: "day", label: "Diario" }, { value: "week", label: "Semanal" }, { value: "month", label: "Mensual" },
      ], state.period, (value) => { state.period = value; draw(); }),
      h(
        "div",
        { class: "grid-2" },
        field("Cantidad", input("target", { type: "number", min: 1, max: 1000, required: true, inputmode: "numeric" })),
        field("Unidad (opcional)", input("unit", { maxlength: 20, placeholder: "vasos, páginas, minutos" })),
      ),
      weekdaysField,
      field("Contar desde", input("start_date", { type: "date", max: ctx.user.today, required: true }), {
        hint: "Elige una fecha anterior si quieres registrar días pasados.",
      }),
    ),
    h(
      "section",
      { class: "panel stack" },
      h("h2", {}, "Apariencia"),
      radioGroup("Color", Object.entries(COLORS).map(([value, title]) => ({ value, title, label: "", vars: habitColor(value) })),
        state.color, (value) => { state.color = value; draw(); }, "swatches"),
      h("div", {}, iconPicker),
      imageBox,
    ),
    errors,
    h(
      "div",
      { class: "row end" },
      button(isNew ? "Volver al catálogo" : "Cancelar", () => (isNew ? back() : ctx.go(`/habitos/${initial.id}`)), "btn-quiet"),
      save,
    ),
  );
  draw();
  return view;
}
