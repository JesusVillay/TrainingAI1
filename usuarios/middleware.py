
from django.shortcuts import redirect
from django.urls import reverse


class ControlAccesoMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        ruta = request.path

        rutas_publicas = [
            reverse("iniciar_sesion"),
            "/admin/login/",
        ]

        if ruta.startswith("/static/") or ruta.startswith("/media/"):
            return self.get_response(request)

        if ruta in rutas_publicas:
            return self.get_response(request)

        if not request.user.is_authenticated:

            if ruta.startswith("/admin/"):
                return self.get_response(request)

            return redirect("iniciar_sesion")

        if request.user.is_superuser or request.user.is_staff:
            return self.get_response(request)

        rutas_empleado = [
            reverse("panel_usuario"),
            reverse("cambiar_password"),
            reverse("cerrar_sesion"),
        ]

        if ruta not in rutas_empleado:
            return redirect("panel_usuario")

        return self.get_response(request)
