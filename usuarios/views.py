
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.utils.translation import gettext as _

from services.mongodb.database import obtener_base_datos
from .models import PerfilEmpleado


# =====================================================
# INICIO DE SESIÓN
# =====================================================

def iniciar_sesion(request):

    if request.user.is_authenticated:

        if request.user.is_superuser or request.user.is_staff:
            return redirect("inicio")

        return redirect("panel_usuario")

    if request.method == "POST":

        identificador = request.POST.get(
            "numero_empleado", ""
        ).strip()

        password = request.POST.get("password", "")

        usuario = authenticate(
            request,
            username=identificador,
            password=password
        )

        if usuario is not None:

            if not usuario.is_active:
                messages.error(
                    request,
                    "Esta cuenta se encuentra desactivada."
                )
                return redirect("iniciar_sesion")

            login(request, usuario)

            if usuario.is_superuser or usuario.is_staff:
                return redirect("inicio")

            try:
                perfil = usuario.perfil_empleado

                if perfil.debe_cambiar_password:
                    return redirect("cambiar_password")

            except PerfilEmpleado.DoesNotExist:
                logout(request)
                messages.error(
                    request,
                    "Tu cuenta no tiene un perfil de empleado asociado. "
                    "Contacta al administrador."
                )
                return redirect("iniciar_sesion")

            return redirect("panel_usuario")

        messages.error(
            request,
            "El número de empleado o la contraseña son incorrectos."
        )

    return render(
        request,
        "registration/login.html"
    )


# =====================================================
# PANEL DEL EMPLEADO
# =====================================================

@login_required
def panel_usuario(request):

    if request.user.is_superuser or request.user.is_staff:
        return redirect("inicio")

    try:
        perfil = request.user.perfil_empleado

        if perfil.debe_cambiar_password:
            return redirect("cambiar_password")

    except PerfilEmpleado.DoesNotExist:
        logout(request)
        messages.error(
            request,
            "No se encontró el perfil de tu cuenta."
        )
        return redirect("iniciar_sesion")

    numero_empleado = request.user.username
    db = obtener_base_datos()

    empleado = db.empleados.find_one(
        {"numero_empleado": numero_empleado},
        {"_id": 0}
    )

    if not empleado:
        logout(request)
        messages.error(
            request,
            "No se encontró un empleado asociado a esta cuenta."
        )
        return redirect("iniciar_sesion")

    capacitaciones = list(
        db.capacitaciones.find(
            {"empleado_id": numero_empleado},
            {"_id": 0}
        ).sort("fecha_asignacion", -1)
    )

    cursos_ids = list({
        c.get("curso_id")
        for c in capacitaciones
        if c.get("curso_id")
    })

    cursos = db.cursos.find(
        {"curso_id": {"$in": cursos_ids}},
        {"_id": 0}
    )

    cursos_diccionario = {
        curso["curso_id"]: curso
        for curso in cursos
    }

    for capacitacion in capacitaciones:

        curso = cursos_diccionario.get(
            capacitacion.get("curso_id"),
            {}
        )

        capacitacion["nombre_curso"] = curso.get(
            "nombre",
            "Curso no encontrado"
        )

        capacitacion["categoria"] = curso.get(
            "categoria",
            "Sin categoría"
        )

        capacitacion["duracion_horas"] = curso.get(
            "duracion_horas",
            0
        )

        try:
            avance = float(
                capacitacion.get("porcentaje_avance") or 0
            )
        except (TypeError, ValueError):
            avance = 0

        capacitacion["porcentaje_avance"] = max(
            0,
            min(100, avance)
        )

    total_capacitaciones = len(capacitaciones)

    completadas = sum(
        1 for c in capacitaciones
        if c.get("estado") == "completada"
    )

    pendientes = sum(
        1 for c in capacitaciones
        if c.get("estado") == "pendiente"
    )

    en_progreso = sum(
        1 for c in capacitaciones
        if c.get("estado") == "en_progreso"
    )

    vencidas = sum(
        1 for c in capacitaciones
        if c.get("estado") == "vencida"
    )

    contexto = {
        "empleado": empleado,
        "capacitaciones": capacitaciones,
        "total_capacitaciones": total_capacitaciones,
        "completadas": completadas,
        "pendientes": pendientes,
        "en_progreso": en_progreso,
        "vencidas": vencidas,
    }

    return render(
        request,
        "usuarios/panel_empleado.html",
        contexto
    )


# =====================================================
# CAMBIAR CONTRASEÑA
# =====================================================

@login_required
def cambiar_password(request):

    if request.user.is_superuser or request.user.is_staff:
        return redirect("inicio")

    try:
        perfil = request.user.perfil_empleado

    except PerfilEmpleado.DoesNotExist:
        logout(request)
        messages.error(
            request,
            "No se encontró el perfil de tu cuenta."
        )
        return redirect("iniciar_sesion")

    if request.method == "POST":

        formulario = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if formulario.is_valid():

            usuario = formulario.save()

            update_session_auth_hash(
                request,
                usuario
            )

            perfil.debe_cambiar_password = False

            perfil.save(
                update_fields=["debe_cambiar_password"]
            )

            messages.success(
                request,
                "Tu contraseña se actualizó correctamente."
            )

            return redirect("panel_usuario")

    else:

        formulario = PasswordChangeForm(
            user=request.user
        )

    # Personalizar etiquetas en español
    formulario.fields["old_password"].label = (
        "Contraseña actual"
    )

    formulario.fields["new_password1"].label = (
        "Nueva contraseña"
    )

    formulario.fields["new_password1"].help_text = (
        "La contraseña debe ser segura y difícil de adivinar. "
        "Evita utilizar contraseñas fáciles de identificar."
    )

    formulario.fields["new_password2"].label = (
        "Confirmar nueva contraseña"
    )

    formulario.fields["new_password2"].help_text = (
        "Escribe nuevamente tu nueva contraseña para confirmar que "
        "coincide con la anterior."
    )

    # Traducir errores de validación
    formulario.error_messages["password_incorrect"] = (
        "La contraseña actual es incorrecta. Inténtalo nuevamente."
    )

    return render(
        request,
        "usuarios/cambiar_password.html",
        {"formulario": formulario}
    )


# =====================================================
# CERRAR SESIÓN
# =====================================================

def cerrar_sesion(request):

    logout(request)

    return redirect("iniciar_sesion")
