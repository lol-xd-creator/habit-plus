import { api } from "../api.js";
import { brand, field, h, logo } from "../ui.js";

export function authView(ctx, mode = "login") {
  const isLogin = mode === "login";
  const errors = h("p", { class: "form-error", role: "alert" });
  const submit = h("button", { class: "btn btn-primary btn-block" }, isLogin ? "Entrar" : "Crear cuenta");

  const form = h(
    "form",
    {
      class: "stack",
      onsubmit: async (event) => {
        event.preventDefault();
        submit.disabled = true;
        errors.textContent = "";
        const data = Object.fromEntries(new FormData(form));
        if (!isLogin) data.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
        try {
          ctx.setUser(await (isLogin ? api.login(data) : api.register(data)));
        } catch (error) {
          errors.textContent = error.message;
          submit.disabled = false;
        }
      },
    },
    !isLogin && field("Nombre", h("input", { name: "first_name", autocomplete: "given-name", maxlength: 150 })),
    field("Correo", h("input", { name: "email", type: "email", autocomplete: "email", required: true })),
    field(
      "Contraseña",
      h("input", {
        name: "password", type: "password", required: true,
        autocomplete: isLogin ? "current-password" : "new-password",
      }),
      { hint: !isLogin && "Al menos 8 caracteres, no solo números." },
    ),
    errors,
    submit,
  );

  const view = h(
    "div",
    { class: "auth" },
    h("section", { class: "auth-brand" }, logo(), h("p", {}, brand.tagline)),
    h(
      "section",
      { class: "auth-form" },
      h("h1", {}, isLogin ? "Hola de nuevo" : "Crea tu cuenta"),
      form,
      h(
        "p",
        { class: "muted" },
        isLogin ? "¿Aún no tienes cuenta? " : "¿Ya tienes cuenta? ",
        h(
          "button",
          { type: "button", class: "link", onclick: () => view.replaceWith(authView(ctx, isLogin ? "register" : "login")) },
          isLogin ? "Crear cuenta" : "Entrar",
        ),
      ),
    ),
  );
  return view;
}
