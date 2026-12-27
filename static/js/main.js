import { api } from "./api.js";
import { emptyState, button, h, icon, logo } from "./ui.js";
import { authView } from "./views/auth.js";
import { habitDetailView } from "./views/habit-detail.js";
import { habitFormView } from "./views/habit-form.js";
import { habitsView } from "./views/habits.js";
import { profileView } from "./views/profile.js";
import { announceSummaries, summaryView } from "./views/summary.js";
import { todayView } from "./views/today.js";

// Para añadir una pantalla: crea su módulo en views/ y regístrala aquí.
// Cada vista es async (ctx, ...parámetros de la ruta) => nodo.
const ROUTES = [
  [/^\/hoy(?:\/([\d-]+))?$/, todayView, "hoy"],
  [/^\/habitos$/, habitsView, "habitos"],
  [/^\/habitos\/nuevo$/, habitFormView, "habitos"],
  [/^\/habitos\/(\d+)$/, habitDetailView, "habitos"],
  [/^\/habitos\/(\d+)\/editar$/, habitFormView, "habitos"],
  [/^\/resumen\/(semana|mes)(?:\/([\d-]+))?$/, summaryView, "resumen"],
  [/^\/perfil$/, profileView, "perfil"],
];
const NAV = [
  ["hoy", "#/hoy", "Hoy", "ui-today"],
  ["habitos", "#/habitos", "Hábitos", "ui-habits"],
  ["resumen", "#/resumen/semana", "Resumen", "ui-summary"],
  ["perfil", "#/perfil", "Perfil", "ui-profile"],
];

const app = document.getElementById("app");
const ctx = { user: null, setUser, go: (path) => (location.hash = `#${path}`), refresh: () => render() };
let main;
let renderId = 0;

function setUser(user) {
  const entering = user && !ctx.user;
  ctx.user = user;
  if (!user) {
    main = null;
    app.replaceChildren(authView(ctx));
    return;
  }
  if (!entering) return;
  main = h("main", { id: "main", tabindex: "-1" });
  app.replaceChildren(
    h(
      "div",
      { class: "shell" },
      h(
        "nav",
        { class: "nav", "aria-label": "Principal" },
        h("a", { class: "nav-logo", href: "#/hoy" }, logo()),
        NAV.map(([id, href, label, name]) => h("a", { href, "data-nav": id }, icon(name), h("span", {}, label))),
      ),
      main,
    ),
  );
  render();
  announceSummaries(ctx);
}

async function render() {
  if (!main) return;
  const id = ++renderId;
  const path = location.hash.slice(1);
  const match = ROUTES.map(([re, view, nav]) => ({ params: path.match(re), view, nav })).find((r) => r.params);
  if (!match) return location.replace("#/hoy");
  for (const link of app.querySelectorAll("[data-nav]")) {
    if (link.dataset.nav === match.nav) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  let node;
  try {
    node = await match.view(ctx, ...match.params.slice(1));
  } catch (error) {
    if (error.status === 401 || error.status === 403) return setUser(null);
    if (error.status === undefined) console.error(error);
    node = emptyState(
      error.status === 404 ? "No encontramos esta página" : "No pudimos cargar esta página",
      error.status === 404 ? "Puede que el hábito se haya eliminado." : error.message,
      button("Volver a intentar", render, "btn-primary"),
    );
  }
  if (id !== renderId || !main) return; // ya se navegó a otra pantalla
  main.replaceChildren(node);
}

addEventListener("hashchange", () => {
  scrollTo(0, 0);
  render();
});

try {
  setUser(await api.me());
} catch {
  setUser(null);
}
