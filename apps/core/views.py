from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def app_shell(request):
    """Página única que carga el frontend; todos los datos llegan por la API."""
    return render(request, "app.html")
