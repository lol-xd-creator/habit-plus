import { api } from "../api.js";
import { attempt, button, emptyState, h, habitBadge, icon, toast } from "../ui.js";
import { goalText } from "../format.js";

export async function habitsView(ctx) {
  const [habits, archived] = await Promise.all([api.habits(), api.habits(true)]);
  const row = (habit, action) =>
    h(
      "li",
      { class: "list-row" },
      h(
        "a",
        { class: "card-main", href: `#/habitos/${habit.id}` },
        habitBadge(habit),
        h("span", { class: "card-text" }, h("strong", {}, habit.name), h("span", { class: "card-meta" }, goalText(habit))),
      ),
      action,
    );
  const add = h("a", { class: "btn btn-primary", href: "#/habitos/nuevo" }, icon("ui-plus"), "Nuevo hábito");
  const restore = (habit) =>
    attempt(async () => {
      await api.unarchiveHabit(habit.id);
      toast(`${habit.name} vuelve a tu lista.`);
      ctx.refresh();
    });

  return h(
    "div",
    { class: "page" },
    h("header", { class: "page-head" }, h("h1", {}, "Tus hábitos"), habits.length > 0 && add),
    habits.length
      ? h("ul", { class: "list" }, habits.map((x) => row(x)))
      : emptyState("Aún no tienes hábitos activos", "Elige uno del catálogo o crea el tuyo.", add),
    archived.length > 0 &&
      h(
        "details",
        { class: "archived" },
        h("summary", {}, `Archivados (${archived.length})`),
        h("ul", { class: "list" }, archived.map((x) => row(x, button("Reactivar", () => restore(x), "btn-quiet")))),
      ),
  );
}
