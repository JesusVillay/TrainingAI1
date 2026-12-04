
import csv
import secrets
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from services.mongodb.database import obtener_base_datos
from usuarios.models import PerfilEmpleado


class Command(BaseCommand):
    help = (
        "Crea cuentas Django para empleados de MongoDB por bloques "
        "y exporta sus contraseñas temporales a un CSV privado."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--limite",
            type=int,
            default=250,
            help="Cantidad máxima de empleados que se procesarán. "
                 "Por defecto: 250.",
        )

        parser.add_argument(
            "--saltar",
            type=int,
            default=0,
            help="Cantidad de registros que se omitirán al inicio "
                 "de la consulta de MongoDB.",
        )

        parser.add_argument(
            "--confirmar",
            action="store_true",
            help="Confirma la creación de las cuentas.",
        )

    def handle(self, *args, **options):
        limite = options["limite"]
        saltar = options["saltar"]
        confirmar = options["confirmar"]

        if limite < 1:
            raise CommandError("--limite debe ser mayor que cero.")

        if saltar < 0:
            raise CommandError("--saltar no puede ser negativo.")

        if not confirmar:
            raise CommandError(
                "No se creó ninguna cuenta. "
                "Agrega --confirmar cuando estés listo."
            )

        # Consultar empleados de MongoDB.
        try:
            coleccion = obtener_base_datos().empleados

            cursor = (
                coleccion.find(
                    {},
                    {"_id": 0, "numero_empleado": 1}
                )
                .sort("numero_empleado", 1)
                .skip(saltar)
                .limit(limite)
            )

            numeros = []
            numeros_vistos = set()
            invalidos = 0
            duplicados_origen = 0

            for documento in cursor:
                numero = documento.get("numero_empleado")

                if numero is None:
                    invalidos += 1
                    continue

                numero = str(numero).strip()

                if not numero or len(numero) > 150:
                    invalidos += 1
                    continue

                if numero in numeros_vistos:
                    duplicados_origen += 1
                    continue

                try:
                    User._meta.get_field(
                        "username"
                    ).run_validators(numero)
                except ValidationError:
                    invalidos += 1
                    continue

                numeros_vistos.add(numero)
                numeros.append(numero)

        except Exception as exc:
            raise CommandError(
                "No fue posible consultar MongoDB. "
                f"Detalle: {exc}"
            ) from exc

        if not numeros:
            self.stdout.write(
                self.style.WARNING(
                    "No se encontraron empleados válidos en este bloque."
                )
            )
            return

        # Consultar cuentas existentes para evitar duplicados.
        perfiles_existentes = set(
            PerfilEmpleado.objects.filter(
                numero_empleado__in=numeros
            ).values_list("numero_empleado", flat=True)
        )

        usuarios_existentes = set(
            User.objects.filter(
                username__in=numeros
            ).values_list("username", flat=True)
        )

        creadas = []
        ya_tenian_perfil = 0
        conflictos_usuario = 0

        carpeta_privada = (
            Path(settings.BASE_DIR)
            / "privado"
            / "credenciales_temporales"
        )

        archivo_csv = None

        try:
            with transaction.atomic():

                for numero in numeros:

                    # No modificar empleados que ya tienen perfil.
                    if numero in perfiles_existentes:
                        ya_tenian_perfil += 1
                        continue

                    # No modificar usuarios existentes sin perfil.
                    if numero in usuarios_existentes:
                        conflictos_usuario += 1
                        continue

                    # Generar una contraseña diferente para cada empleado.
                    contrasena = secrets.token_urlsafe(18)

                    usuario = User(
                        username=numero,
                        is_active=True
                    )

                    usuario.set_password(contrasena)
                    usuario.save()

                    PerfilEmpleado.objects.create(
                        usuario=usuario,
                        numero_empleado=numero,
                        debe_cambiar_password=True,
                    )

                    creadas.append({
                        "numero_empleado": numero,
                        "usuario": numero,
                        "contrasena_temporal": contrasena,
                        "requiere_cambio_password": "SI",
                    })

                    perfiles_existentes.add(numero)
                    usuarios_existentes.add(numero)

                # Crear el archivo de credenciales del bloque.
                if creadas:
                    carpeta_privada.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    marca_tiempo = datetime.now().strftime(
                        "%Y%m%d_%H%M%S_%f"
                    )

                    archivo_csv = (
                        carpeta_privada
                        / f"credenciales_empleados_{marca_tiempo}.csv"
                    )

                    with archivo_csv.open(
                        "x",
                        newline="",
                        encoding="utf-8-sig"
                    ) as archivo:

                        campos = [
                            "numero_empleado",
                            "usuario",
                            "contrasena_temporal",
                            "requiere_cambio_password",
                        ]

                        escritor = csv.DictWriter(
                            archivo,
                            fieldnames=campos
                        )

                        escritor.writeheader()
                        escritor.writerows(creadas)

        except BaseException as exc:
            # Si ocurre una interrupción o error, intentar retirar
            # el CSV de este bloque y permitir el rollback de Django.
            if archivo_csv and archivo_csv.exists():
                try:
                    archivo_csv.unlink()
                except OSError:
                    pass

            if isinstance(exc, KeyboardInterrupt):
                raise

            raise CommandError(
                "Ocurrió un error durante la creación del bloque. "
                "La transacción de base de datos se revertirá. "
                f"Detalle: {exc}"
            ) from exc

        # Mostrar resultados del bloque.
        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS("BLOQUE FINALIZADO")
        )

        self.stdout.write(
            f"Registros válidos consultados: {len(numeros)}"
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Cuentas nuevas creadas: {len(creadas)}"
            )
        )

        self.stdout.write(
            f"Empleados que ya tenían perfil: {ya_tenian_perfil}"
        )

        self.stdout.write(
            f"Usuarios existentes sin perfil: {conflictos_usuario}"
        )

        self.stdout.write(
            f"Registros inválidos: {invalidos}"
        )

        self.stdout.write(
            f"Duplicados en MongoDB: {duplicados_origen}"
        )

        self.stdout.write(
            f"Registros omitidos al inicio: {saltar}"
        )

        if archivo_csv:
            self.stdout.write("")
            self.stdout.write(
                self.style.WARNING(
                    f"Archivo de credenciales: {archivo_csv}"
                )
            )

            self.stdout.write(
                self.style.WARNING(
                    "El CSV contiene contraseñas en texto legible. "
                    "Guárdalo de forma confidencial y elimínalo "
                    "de forma segura después de entregar las credenciales."
                )
            )
        else:
            self.stdout.write(
                "No se creó un CSV porque no hubo cuentas nuevas."
            )
