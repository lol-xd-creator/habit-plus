import { api } from "../api.js";
import { attempt, button, confirmDialog, h, habitBadge, habitColor, toast } from "../ui.js";
import { amount, goalText, longDate, periods, plural, shortMonth } from "../format.js";
import { notesPanel } from "./notes.js";

export const tile = (label, value, detail) =>
  h("div", { class: "tile" }, h("span", { class: "tile-label" }, label), h("strong", {}, value), detail && h("span", { class: "tile-detail" }, detail));

export async function habitDetailView(ctx, id) {
  const habit = await api.habit(id);
  const [stats, notes] = await Promise.all([api.stats(id), notesPanel({ habit, today: ctx.user.today })]);

  const toggleArchive = () =>
    attempt(async () => {
      await (habit.archived_on ? api.unarchiveHabit(id) : api.archiveHabit(id));
      toast(habit.archived_on ? `${habit.name} vuelve a tu lista.` : `${habit.name} quedó archivado.`);
      ctx.refresh();
    });
  const remove = async () => {
    const ok = await confirmDialog(
      `Eliminar ${habit.name}`,
      "Se borrarán también sus registros y notas, y no se puede deshacer. Si solo quieres dejar de verlo, archívalo.",
      "Eliminar hábito",
    );
    if (ok) await attempt(async () => { await api.deleteHabit(id); toast("Hábito eliminado."); ctx.go("/habitos"); });
  };

  return h(
    "div",
    { class: "page", vars: habitColor(habit.color) },
    h(
      "header",
      { class: "form-preview" },
      habitBadge(habit),
      h("div", {}, h("h1", {}, habit.name), h("p", { class: "muted" }, goalText(habit)), habit.description && h("p", {}, habit.description)),
    ),
    h(
      "div",
      { class: "row" },
      h("a", { class: "btn btn-quiet", href: `#/habitos/${id}/editar` }, "Editar"),
      button(habit.archived_on ? "Reactivar" : "Archivar", toggleArchive, "btn-quiet"),
      button("Eliminar", remove, "btn-quiet"),
    ),
    h(
      "section",
      { class: "tiles" },
      tile("Racha actual", periods(stats.current_streak, habit.period)),
      tile("Mejor racha", periods(stats.best_streak, habit.period)),
      tile("Cumplimiento", stats.rate === null ? "–" : `${stats.rate} %`, `${stats.periods_met} de ${periods(stats.periods_total, habit.period)}`),
      tile("Total", amount(stats.total_count, habit.unit), `en ${plural(stats.days_logged, "día", "días")}`),
    ),
    h("section", { class: "panel stack" }, h("h2", {}, "Últimos 6 meses"), heatmap(habit, stats.calendar)),
    h("section", { class: "panel stack" }, h("h2", {}, "Notas"), notes),
  );
}

function heatmap(habit, calendar) {
  // En metas semanales o mensuales no hay meta por día: cualquier registro cuenta.
  const dayTarget = habit.period === "day" ? habit.target : 1;
  const level = (count) => (count ? Math.max(1, Math.floor(Math.min(count / dayTarget, 1) * 4)) : 0);
  const months = [];
  for (let i = 0; i < calendar.length; i += 7) {
    const label = shortMonth(calendar[i].date);
    if (label !== months.at(-1)?.label) months.push({ label, column: i / 7 + 1 });
  }
  if (months[1]?.column - months[0].column < 3) months.shift(); // evita etiquetas encimadas
  const scroller = h(
    "div",
    { class: "heatmap" },
    h("div", { class: "heatmap-months" }, months.map((m) => h("span", { vars: { "grid-column": m.column } }, m.label))),
    h(
      "div",
      { class: "heatmap-grid", role: "group", "aria-label": `Registros de ${habit.name} por día` },
      calendar.map(({ date, count }) => {
        const label = `${longDate(date)}: ${count ? amount(count, habit.unit) : "sin registro"}`;
        return h("a", { href: `#/hoy/${date}`, tabindex: "-1", "data-level": level(count), "data-tip": label, "aria-label": label });
      }),
    ),
  );
  requestAnimationFrame(() => (scroller.scrollLeft = scroller.scrollWidth));
  return scroller;
}
