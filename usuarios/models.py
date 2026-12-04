
from django.db import models
from django.contrib.auth.models import User


class PerfilEmpleado(models.Model):
    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="perfil_empleado"
    )

    numero_empleado = models.CharField(
        max_length=50,
        unique=True
    )

    debe_cambiar_password = models.BooleanField(
        default=True
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Perfil de empleado"
        verbose_name_plural = "Perfiles de empleados"
        ordering = ["numero_empleado"]

    def __str__(self):
        return f"{self.numero_empleado} - {self.usuario.username}"

