import { api } from "../api.js";
import { attempt, button, emptyState, h, habitBadge, habitColor, icon, openDialog } from "../ui.js";
import { amount, capitalize, dayInitial, longDate, parse, periods, plural, summaryTitle } from "../format.js";
import { tile } from "./habit-detail.js";
import { noteList } from "./notes.js";

const ROUTE = { week: "semana", month: "mes" };
const PREVIOUS = { week: "la semana anterior", month: "el mes anterior" };

function headline({ rate, is_current }) {
  if (rate === null) return "Aún no hay nada que medir";
  if (rate === 100) return "Cumpliste todo. ¡Enorme!";
  if (rate >= 80) return is_current ? "Vas muy bien" : "Gran constancia";
  if (rate >= 50) return is_current ? "Buen ritmo, sigue sumando" : "Buen avance";
  if (rate > 0) return "Cada registro cuenta";
  return is_current ? "Todavía estás a tiempo" : "Lo que viene es otra oportunidad";
}

function deltaText({ delta, type }) {
  if (delta === null) return null;
  if (delta === 0) return `Igual que ${PREVIOUS[type]}`;
  return `${plural(Math.abs(delta), "punto", "puntos")} ${delta > 0 ? "más" : "menos"} que ${PREVIOUS[type]}`;
}

const scoreBlock = (s) =>
  h(
    "div",
    { class: "score" },
    h("strong", { class: "score-number" }, s.rate === null ? "–" : `${s.rate} %`),
    h("div", {}, h("p", { class: "score-title" }, headline(s)), h("p", {}, deltaText(s) ?? (s.is_current ? "Avance hasta hoy" : ""))),
  );

const tiles = (s) =>
  h(
    "div",
    { class: "tiles" },
    tile("Hábitos cumplidos", `${s.habits_done} de ${s.habits_total}`),
    tile("Días perfectos", String(s.perfect_days), "todos los hábitos del día"),
    tile("Días con actividad", `${s.active_days} de ${s.elapsed_days}`),
  );

function insights(s) {
  const item = (label, habit) =>
    habit && h("a", { class: "insight", href: `#/habitos/${habit.id}` }, habitBadge(habit), h("span", {}, h("span", { class: "tile-label" }, label), h("strong", {}, habit.name)));
  const items = [item("Tu punto fuerte", s.best_habit), item("Para ponerle foco", s.focus_habit)].filter(Boolean);
  return items.length ? h("div", { class: "insights" }, items) : null;
}

export async function summaryView(ctx, kind, date) {
  const type = kind === "mes" ? "month" : "week";
  const s = await api.summary(type, date);
  const link = (day, name, label) =>
    day
      ? h("a", { class: "icon-btn", href: `#/resumen/${kind}/${day}`, "aria-label": label, title: label }, icon(name))
      : h("span", { class: "icon-btn", "aria-hidden": "true" });

  return h(
    "div",
    { class: "page" },
    h(
      "header",
      { class: "page-head" },
      h("h1", {}, "Resumen"),
      h(
        "div",
        { class: "segmented" },
        Object.entries(ROUTE).map(([key, route]) =>
          h("a", { href: `#/resumen/${route}`, "aria-current": key === type && "page" }, capitalize(route))),
      ),
    ),
    h("div", { class: "period-nav" }, link(s.previous_date, "ui-prev", "Periodo anterior"), h("h2", {}, summaryTitle(s)), link(s.next_date, "ui-next", "Periodo siguiente")),
    s.habits.length
      ? [
          h("section", { class: "hero" }, scoreBlock(s)),
          tiles(s),
          insights(s),
          dayChart(s),
          habitTable(s),
          s.notes.length > 0 && h("section", { class: "panel stack" }, h("h2", {}, "Tus notas"), noteList(s.notes, { showHabit: true, showDate: true })),
        ]
      : emptyState("Sin hábitos en este periodo", "Cuando registres tus hábitos verás aquí tus métricas."),
  );
}

function dayChart(s) {
  const hasRates = s.days.some((d) => d.rate !== null);
  const max = hasRates ? 100 : Math.max(1, ...s.days.map((d) => d.count));
  const text = (d) =>
    hasRates ? (d.rate === null ? "sin datos" : `${d.rate} %`) : plural(d.count, "registro", "registros");
  return h(
    "section",
    { class: "panel stack" },
    h("div", {}, h("h2", {}, "Día a día"), h("p", { class: "muted" }, hasRates ? "Porcentaje cumplido de tus hábitos diarios" : "Registros por día")),
    h(
      "div",
      { class: `chart chart-${s.type}` },
      h("div", { class: "chart-axis", "aria-hidden": "true" }, h("span", {}, hasRates ? "100 %" : String(max)), h("span", {}, "0")),
      h(
        "ol",
        { class: "chart-bars" },
        s.days.map((d, i) => {
          const value = (hasRates ? d.rate : d.count) ?? 0;
          const label = `${longDate(d.date)}: ${text(d)}`;
          const number = parse(d.date).getDate();
          return h(
            "li",
            { "data-tip": label, "aria-label": label },
            h("span", { class: "chart-track" }, h("span", { class: "chart-bar", vars: { height: `${(value / max) * 100}%` } })),
            h("span", { class: "chart-label", "aria-hidden": "true" }, s.type === "week" ? `${dayInitial(d.date)} ${number}` : i % 5 === 0 ? String(number) : ""),
          );
        }),
      ),
    ),
  );
}

const habitTable = (s) =>
  h(
    "section",
    { class: "panel stack" },
    h("h2", {}, "Hábito por hábito"),
    h(
      "ul",
      { class: "results" },
      s.habits.map((r) =>
        h(
          "li",
          { vars: habitColor(r.habit.color) },
          habitBadge(r.habit),
          h(
            "div",
            { class: "result-body" },
            h("div", { class: "result-head" }, h("a", { href: `#/habitos/${r.habit.id}` }, r.habit.name), h("strong", {}, r.rate === null ? "En curso" : `${r.rate} %`)),
            h("div", { class: "meter", "aria-hidden": "true" }, h("span", { vars: { width: `${r.rate ?? 0}%` } })),
            h(
              "p",
              { class: "card-meta" },
              [
                r.periods_total > 0 && `${r.periods_met} de ${periods(r.periods_total, r.habit.period)}`,
                `${amount(r.count, r.habit.unit)} en total`,
                r.current_streak > 1 && `racha de ${periods(r.current_streak, r.habit.period)}`,
              ].filter(Boolean).join(" · "),
            ),
          ),
        ),
      ),
    ),
  );

// Al empezar una semana o un mes, muestra una sola vez el resumen del que terminó.
export async function announceSummaries(ctx) {
  const pending = await api.pendingSummaries().catch(() => []);
  for (const { type, start } of pending) {
    const s = await attempt(() => api.summary(type, start));
    if (!s || !ctx.user) return;
    const here = location.hash;
    const openFull = await new Promise((resolve) => {
      let full = false;
      const close = openDialog(
        type === "week" ? "Tu semana en resumen" : `Tu ${summaryTitle(s).toLowerCase()} en resumen`,
        h(
          "div",
          { class: "stack" },
          h("p", { class: "muted" }, summaryTitle(s)),
          h("section", { class: "hero" }, scoreBlock(s)),
          tiles(s),
          insights(s),
          h("div", { class: "row end" }, button("Ver resumen completo", () => { full = true; close(); }, "btn-primary")),
        ),
        { onclose: () => resolve(full) },
      );
      addEventListener("hashchange", () => close(), { once: true });
    });
    await attempt(() => api.markSummarySeen(type));
    if (openFull) return ctx.go(`/resumen/${ROUTE[type]}/${start}`);
    if (location.hash !== here) return; // siguió un enlace: el próximo resumen puede esperar
  }
}
