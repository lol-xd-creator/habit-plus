import { api } from "../api.js";
import { attempt, button, confirmDialog, h } from "../ui.js";
import { capitalize, longDate } from "../format.js";

function noteItem(note, { showHabit, showDate, onchange }) {
  const body = h("p", { class: "note-text" }, note.text);
  const item = h(
    "li",
    { class: "note" },
    (showHabit || showDate) &&
      h("p", { class: "note-meta" }, [showHabit && note.habit_name, showDate && capitalize(longDate(note.date))].filter(Boolean).join(" · ")),
    body,
    onchange &&
      h(
        "div",
        { class: "note-actions" },
        h("button", { type: "button", class: "link", onclick: edit }, "Editar"),
        h("button", { type: "button", class: "link", onclick: remove }, "Eliminar"),
      ),
  );
  function edit() {
    item.replaceChildren(
      noteForm({
        text: note.text,
        label: "Guardar cambios",
        oncancel: () => item.replaceWith(noteItem(note, { showHabit, showDate, onchange })),
        onsave: async (text) => {
          const saved = await api.saveNote(note.id, { text });
          item.replaceWith(noteItem(saved, { showHabit, showDate, onchange }));
        },
      }),
    );
  }
  async function remove() {
    if (!(await confirmDialog("Eliminar nota", "Esta nota se borrará para siempre.", "Eliminar nota"))) return;
    await attempt(async () => {
      await api.deleteNote(note.id);
      item.remove();
      onchange(-1);
    });
  }
  return item;
}

function noteForm({ text = "", label, onsave, oncancel }) {
  const area = h("textarea", {
    rows: 3, maxlength: 2000, required: true, value: text, "aria-label": "Nota",
    placeholder: "¿Cómo te fue? ¿Qué te ayudó?",
  });
  return h(
    "form",
    {
      class: "stack-s",
      onsubmit: (event) => {
        event.preventDefault();
        const value = area.value.trim();
        if (value) attempt(async () => { await onsave(value); area.value = ""; });
      },
    },
    area,
    h("div", { class: "row end" }, oncancel && button("Cancelar", oncancel, "btn-quiet"), h("button", { class: "btn btn-primary" }, label)),
  );
}

export const noteList = (notes, options = {}) => h("ul", { class: "notes" }, notes.map((n) => noteItem(n, options)));

// Lista + formulario de notas de un hábito. Con `date`, solo las de ese día.
export async function notesPanel({ habit, date, today, onchange = () => {} }) {
  const options = { showDate: !date, onchange };
  const list = h("ul", { class: "notes" });
  const more = button("Ver más notas", () => attempt(load), "btn-quiet");
  let page = 1;
  async function load() {
    const data = await api.notes({ habit: habit.id, date, page });
    page += 1;
    list.append(...data.results.map((n) => noteItem(n, options)));
    more.hidden = !data.next;
  }
  await load();
  return h(
    "div",
    { class: "stack" },
    noteForm({
      label: "Añadir nota",
      onsave: async (text) => {
        const note = await api.saveNote(null, { habit: habit.id, date: date ?? today, text });
        list.prepend(noteItem(note, options));
        onchange(1);
      },
    }),
    list,
    more,
  );
}
