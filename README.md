# habit+

App de seguimiento de hábitos: eliges hábitos del catálogo (o creas los tuyos), registras cada día cuántas veces los hiciste, añades notas y recibes un resumen semanal y mensual.

Django 6.1 · Django REST Framework · SQLite por defecto · frontend en JavaScript sin compilación.

## Usar la versión portable (Windows)

`habit-plus.exe` funciona sin instalar nada, ni siquiera Python.

1. Pon `habit-plus.exe` en una carpeta propia, por ejemplo `Documentos\habit+`.
2. Ábrelo con doble clic. Tarda unos segundos y abre la app en el navegador.
3. Pulsa **Crear cuenta** y empieza. Deja abierta la ventana negra mientras la uses; al cerrarla, la app se detiene.

- **Tus datos** quedan en la carpeta `datos`, junto al `.exe`. Para respaldarlos o pasarlos a otro equipo, cierra la app y copia la carpeta completa.
- **Para actualizar**, cierra la app y reemplaza solo el `.exe`. Si la base de datos cambia, antes se guarda una copia en `datos`.
- **Aviso de Windows:** el `.exe` no está firmado, así que puede aparecer "Windows protegió su PC". Si lo descargaste de una fuente en la que confías, pulsa **Más información → Ejecutar de todas formas**.
- **Contraseña olvidada:** en una terminal, `.\habit-plus.exe changepassword tu@correo.com`.

La app solo es accesible desde el mismo equipo.

### Generar el `.exe`

`portable\construir.bat` crea `dist\habit-plus.exe` (requiere Python 3.12 o superior). El archivo no se guarda en Git; publícalo en la sección *Releases* de GitHub.

## Arrancar en modo desarrollo

En Windows, haz doble clic en `iniciar.bat`. O a mano (Python 3.12 o superior):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py runserver
```

| Dirección | Qué es |
|---|---|
| http://localhost:8000 | La app |
| http://localhost:8000/api/docs/ | Documentación interactiva de la API |
| http://localhost:8000/admin/ | Administración (crea antes un usuario con `manage.py createsuperuser`) |

Otros comandos: `manage.py demo_data` crea o reinicia una cuenta de demostración con historial y muestra sus datos de acceso; `manage.py test` ejecuta las pruebas.

## Estructura

```
lanzador.py        programa de la versión portable
portable/          receta e icono del .exe
config/            configuración y rutas
apps/accounts/     usuarios (correo + zona horaria) y autenticación
apps/core/         marca activa y página que carga el frontend
apps/habits/
  catalog.py       hábitos precargados
  models.py        HabitTemplate, Habit, HabitLog, HabitNote
  services/        reglas: metrics (cálculo puro), tracking (registro), summaries
  api/             serializers, vistas y rutas REST
brands/<marca>/    identidad visual
static/js/         frontend: api.js (único que llama a la API) y una vista por pantalla
```

La lógica vive en `services/`, así que una tarea programada, un correo o una app móvil pueden reutilizarla sin pasar por las vistas.

## Cambiar la marca

1. Copia `brands/ejemplo` como `brands/mi-marca`.
2. Edita `brand.json` (nombre, eslogan) y `theme.css` (colores, letra, radios, sombras).
3. Añade `logo.svg` si tienes uno y, si quieres iconos propios, `icons.svg` con los mismos `id`.
4. Arranca con esa marca:

```powershell
$env:HABIT_BRAND = "mi-marca"; .venv\Scripts\python.exe manage.py runserver
```

Lo que no definas se toma de `brands/default`. Si el logo ya incluye el nombre, pon `"show_name": false` en `brand.json`. Los hábitos guardan el nombre del color ("coral"), no su valor, por lo que también cambian con la marca.

Para reemplazar el frontend entero (React, app móvil…), usa la misma API: con sesión en el navegador o con token desde `/api/v1/auth/token/`.

## API (`/api/v1/`)

| Ruta | Uso |
|---|---|
| `auth/register/` `login/` `logout/` `me/` `token/` | Cuenta |
| `templates/` | Catálogo |
| `habits/` | Crear, ver, editar y borrar. `{"template": "water"}` basta para crear desde el catálogo |
| `habits/{id}/log/` | Registrar: `{"delta": 1}` suma, `{"count": 5}` fija el total; `date` opcional |
| `habits/{id}/stats/` `archive/` `unarchive/` | Estadísticas y archivado |
| `notes/?habit=&date=` | Notas |
| `day/?date=` | Vista de un día |
| `summaries/weekly/` `monthly/` | Resúmenes, `?date=` para otros periodos |
| `summaries/pending/` `seen/` | Resúmenes recién cerrados que toca mostrar |

## Cómo se calculan las métricas

- Cada hábito se mide por su periodo (día, semana o mes). El avance parcial cuenta: 4 de 8 vasos es 50 %. Pasarse un día no compensa otro.
- El resultado general es el promedio de los hábitos; todos pesan igual.
- El periodo en curso cuenta para el porcentaje, pero no rompe la racha hasta que termina.
- Una semana pertenece al mes que contiene su jueves. Las metas mensuales solo se evalúan en el resumen mensual.
- Si cambias la meta o los días de un hábito, su historial se recalcula con los valores nuevos.

## Añadir hábitos al catálogo

Agrega una fila en `apps/habits/catalog.py`, su icono en `brands/default/icons.svg` y ejecuta `manage.py migrate`.

## Producción

Variables de entorno: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, y para otra base de datos `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (instala también su driver). Ejecuta `manage.py collectstatic`, sirve `config.wsgi` por HTTPS y configura el servidor web para entregar `/media/`, donde quedan las imágenes subidas. Si usas varios procesos, define una caché compartida en `CACHES` para que el límite de intentos de acceso sea común.
