import { api } from "../api.js";
import { attempt, button, field, h, toast } from "../ui.js";

export async function profileView(ctx) {
  const { user } = ctx;
  const zones = [...new Set([user.timezone, "UTC", ...Intl.supportedValuesOf("timeZone")])].sort();
  const form = h(
    "form",
    {
      class: "panel stack",
      onsubmit: (event) => {
        event.preventDefault();
        attempt(async () => {
          ctx.setUser(await api.updateMe(Object.fromEntries(new FormData(form))));
          toast("Cambios guardados.");
        });
      },
    },
    field("Nombre", h("input", { name: "first_name", value: user.first_name, maxlength: 150, autocomplete: "given-name" })),
    field(
      "Zona horaria",
      h("select", { name: "timezone" }, zones.map((z) => h("option", { value: z, selected: z === user.timezone }, z.replaceAll("_", " ")))),
      { hint: "Define a qué hora empieza tu día." },
    ),
    h("div", { class: "row end" }, h("button", { class: "btn btn-primary" }, "Guardar cambios")),
  );
  const logout = () => attempt(async () => { await api.logout(); ctx.setUser(null); });
  return h(
    "div",
    { class: "page" },
    h("header", { class: "page-head" }, h("div", {}, h("h1", {}, "Perfil"), h("p", { class: "muted" }, user.email)), button("Cerrar sesión", logout, "btn-quiet")),
    form,
  );
}
