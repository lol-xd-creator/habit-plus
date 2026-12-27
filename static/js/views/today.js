import { api } from "../api.js";
import { attempt, emptyState, h, habitBadge, habitColor, icon, iconButton, openDialog } from "../ui.js";
import { addDays, amount, capitalize, dayInitial, longDate, parse, periods } from "../format.js";
import { notesPanel } from "./notes.js";

const isDue = (e) => e.habit.period === "day" && e.scheduled;

export async function todayView(ctx, date) {
  let day = await api.day(date);
  const selected = day.date;
  const cards = new Map();
  const hero = h("section", { class: "hero" });

  async function refresh() {
    const before = day.rate;
    day = await api.day(selected);
    day.entries.forEach((e) => cards.get(e.habit.id)?.update(e));
    drawHero(hero, day);
    if (before !== null && before < 100 && day.rate === 100) celebrate(hero);
  }

  drawHero(hero, day);
  const groups = [
    ["Para este día", (e) => isDue(e)],
    ["Esta semana", (e) => e.habit.period === "week"],
    ["Este mes", (e) => e.habit.period === "month"],
    ["Hoy no tocan", (e) => e.habit.period === "day" && !e.scheduled],
  ];
  if (selected === day.today) groups[0][0] = "Para hoy";
  else groups[3][0] = "Ese día no tocaban";

  const sections = groups.map(([title, filter]) => {
    const entries = day.entries.filter(filter);
    if (!entries.length) return null;
    return h(
      "section",
      { class: "group" },
      h("h2", {}, title),
      h(
        "ul",
        { class: "cards" },
        entries.map((entry) => {
          const card = habitCard(entry, selected, refresh);
          cards.set(entry.habit.id, card);
          return card.node;
        }),
      ),
    );
  });

  const add = h("a", { class: "btn btn-primary", href: "#/habitos/nuevo" }, icon("ui-plus"), "Nuevo hábito");
  return h(
    "div",
    { class: "page" },
    hero,
    day.entries.length
      ? [sections, h("p", {}, add)]
      : emptyState(
          selected === day.today ? "Elige tu primer hábito" : "Sin hábitos en esta fecha",
          selected === day.today
            ? "Empieza por uno fácil. Podrás sumar más cuando te salga solo."
            : "Ese día todavía no seguías ningún hábito.",
          add,
        ),
  );
}

function heroMessage(day) {
  const due = day.entries.filter(isDue);
  const left = due.filter((e) => !e.completed).length;
  const isToday = day.date === day.today;
  if (!day.entries.length) return "Hoy es buen día para empezar";
  if (!due.length) return isToday ? "Hoy no tienes hábitos diarios" : "Sin hábitos diarios ese día";
  if (!left) return isToday ? "¡Día completo! Bien hecho" : "Completaste todo ese día";
  if (!isToday) return `Completaste ${due.length - left} de ${due.length}`;
  if (left === due.length) return due.length === 1 ? "Hoy tienes 1 hábito" : `Hoy tienes ${due.length} hábitos`;
  return left === 1 ? "Solo te falta 1 para completar el día" : `Te faltan ${left} para completar el día`;
}

function drawHero(node, day) {
  const nextWeek = addDays(day.week[6].date, 1);
  node.replaceChildren(
    h("p", { class: "hero-date" }, capitalize(longDate(day.date)), day.date !== day.today && h("a", { href: "#/hoy" }, "Volver a hoy")),
    h("h1", {}, heroMessage(day)),
    h(
      "div",
      { class: "week" },
      h("a", { class: "icon-btn", href: `#/hoy/${addDays(day.week[0].date, -1)}`, "aria-label": "Semana anterior" }, icon("ui-prev")),
      h(
        "ol",
        {},
        day.week.map(({ date, rate }) => {
          const label = `${longDate(date)}: ${rate === null ? "sin hábitos diarios" : `${rate} % cumplido`}`;
          const content = [
            h("span", { class: "week-initial" }, dayInitial(date)),
            h("span", { class: "week-fill", vars: { "--fill": `${rate ?? 0}%` } }),
            h("span", { class: "week-num" }, String(parse(date).getDate())),
          ];
          return h(
            "li",
            {},
            date > day.today
              ? h("span", { class: "week-day" }, content)
              : h("a", { class: "week-day", href: `#/hoy/${date}`, "aria-label": label, "data-tip": label, "aria-current": date === day.date && "date" }, content),
          );
        }),
      ),
      nextWeek <= day.today
        ? h("a", { class: "icon-btn", href: `#/hoy/${nextWeek}`, "aria-label": "Semana siguiente" }, icon("ui-next"))
        : h("span", { class: "icon-btn", "aria-hidden": "true" }),
    ),
  );
}

// La propia tarjeta es la barra de progreso: se llena con el color del hábito.
function habitCard(entry, date, refresh) {
  const { habit } = entry;
  const single = habit.target === 1;
  let queue = Promise.resolve();
  let noteCount = entry.notes;

  const status = h("span", { class: "card-status" });
  const streak = h("span", { class: "card-streak" });
  const send = (data) => {
    queue = queue.then(() =>
      attempt(async () => {
        update(await api.log(habit.id, { date, ...data }));
        await refresh();
      }),
    );
  };

  const count = h("input", {
    type: "number", min: 0, max: 1000, inputmode: "numeric", "aria-label": `${habit.name}: cantidad de este día`,
    onchange: () => (count.value === "" ? (count.value = entry.count) : send({ count: Number(count.value) })),
    onfocus: () => count.select(),
  });
  const minus = iconButton("ui-minus", `Restar uno a ${habit.name}`, () => send({ delta: -1 }));
  const check = iconButton("ui-check", `Marcar ${habit.name}`, () => send({ count: entry.count ? 0 : 1 }), { class: "check" });
  const note = iconButton("ui-note", `Notas de ${habit.name}`, async () => {
    const panel = await attempt(() => notesPanel({ habit, date, onchange: (n) => { noteCount += n; drawNote(); } }));
    if (panel) openDialog(`Notas de ${habit.name}`, panel);
  });
  const drawNote = () => note.classList.toggle("has-notes", noteCount > 0);

  const node = h(
    "li",
    { class: "card", vars: habitColor(habit.color) },
    h("span", { class: "card-fill", "aria-hidden": "true" }),
    h(
      "a",
      { class: "card-main", href: `#/habitos/${habit.id}` },
      habitBadge(habit),
      h("span", { class: "card-text" }, h("strong", {}, habit.name), h("span", { class: "card-meta" }, status, streak)),
    ),
    note,
    single
      ? check
      : h("div", { class: "stepper" }, minus, count, iconButton("ui-plus", `Sumar uno a ${habit.name}`, () => send({ delta: 1 }), { class: "icon-btn plus" })),
  );

  function update(next) {
    entry = next;
    node.style.setProperty("--fill", `${Math.min(next.period_done / next.target, 1) * 100}%`);
    node.classList.toggle("done", next.completed);
    check.setAttribute("aria-pressed", String(next.count > 0));
    if (document.activeElement !== count) count.value = next.count;
    minus.disabled = next.count === 0;
    status.textContent = single
      ? next.completed ? "Hecho" : "Pendiente"
      : `${next.period_done} de ${amount(next.target, habit.unit)}`;
    streak.replaceChildren(...(next.current_streak > 1 ? [icon("ui-flame"), h("span", { class: "visually-hidden" }, "Racha de "), periods(next.current_streak, habit.period)] : []));
  }
  update(entry);
  drawNote();
  return { node, update };
}

function celebrate(hero) {
  const colors = ["coral", "amber", "leaf", "sky", "plum", "rose"];
  const burst = h(
    "div",
    { class: "burst", "aria-hidden": "true" },
    Array.from({ length: 26 }, (_, i) =>
      h("i", {
        vars: {
          "--c": `var(--habit-${colors[i % colors.length]})`,
          "--x": `${(Math.random() - 0.5) * 520}px`,
          "--y": `${-60 - Math.random() * 160}px`,
          "--r": `${Math.random() * 720}deg`,
        },
      }),
    ),
  );
  hero.append(burst);
  setTimeout(() => burst.remove(), 1600);
}
