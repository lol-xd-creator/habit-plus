// Fechas (siempre "AAAA-MM-DD") y textos.
export const parse = (iso) => new Date(`${iso}T12:00:00`);
const toIso = (d) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

export function addDays(iso, days) {
  const date = parse(iso);
  date.setDate(date.getDate() + days);
  return toIso(date);
}

const format = (options) => {
  const formatter = new Intl.DateTimeFormat("es", options);
  return (iso) => formatter.format(parse(iso));
};
export const longDate = format({ weekday: "long", day: "numeric", month: "long" });
export const shortDate = format({ day: "numeric", month: "short" });
export const monthName = format({ month: "long", year: "numeric" });
export const shortMonth = format({ month: "short" });

export const WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"];
export const weekdayIndex = (iso) => (parse(iso).getDay() + 6) % 7;
export const dayInitial = (iso) => "LMXJVSD"[weekdayIndex(iso)];

export const capitalize = (text) => text.charAt(0).toUpperCase() + text.slice(1);
export const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

export const PERIOD_UNITS = { day: ["día", "días"], week: ["semana", "semanas"], month: ["mes", "meses"] };
export const periods = (n, period) => plural(n, ...PERIOD_UNITS[period]);
// La unidad la escribe la persona en plural ("vasos"); con 1 se pasa a singular.
const singular = (unit) => unit.replace(/veces$/, "vez").replace(/iones$/, "ión").replace(/([aeo])s$/, "$1");
export const amount = (n, unit) => (unit ? `${n} ${n === 1 ? singular(unit) : unit}` : plural(n, "vez", "veces"));

export function goalText({ period, target, unit, weekdays }) {
  const base = `${amount(target, unit)} por ${PERIOD_UNITS[period][0]}`;
  if (period !== "day" || !weekdays || weekdays.length === 7) return base;
  const days = weekdays.join("") === "01234" ? "lunes a viernes" : weekdays.map((d) => WEEKDAYS[d].slice(0, 3)).join(", ");
  return `${base}, ${days}`;
}

export const summaryTitle = ({ type, start, end }) =>
  type === "month" ? capitalize(monthName(start)) : `${shortDate(start)} al ${shortDate(end)}`;
