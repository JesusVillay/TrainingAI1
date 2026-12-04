
from datetime import date, datetime


# =====================================================
# CONFIGURACIÓN
# =====================================================

DIAS_LIMITE = 30


# =====================================================
# FUNCIONES AUXILIARES
# =====================================================

def obtener_dias_restantes(capacitacion):
    """
    Obtiene los días restantes para la fecha límite.

    Primero utiliza el valor calculado por la vista.
    Si no existe, intenta calcularlo a partir de fecha_limite.
    """

    dias = capacitacion.get("dias_restantes")

    if dias is not None:
        try:
            return int(dias)
        except (ValueError, TypeError):
            pass

    fecha_limite = capacitacion.get("fecha_limite")

    if isinstance(fecha_limite, datetime):
        return (fecha_limite.date() - date.today()).days

    if isinstance(fecha_limite, date):
        return (fecha_limite - date.today()).days

    return None


def es_riesgo_alto(valor):
    """
    Interpreta los valores que representan riesgo alto.
    """

    if valor is True:
        return True

    if valor is False or valor is None:
        return False

    if isinstance(valor, (int, float)):
        return valor == 1

    valor = str(valor).strip().lower()

    return valor in [
        "1",
        "true",
        "alto",
        "riesgo alto",
        "high",
    ]


def normalizar_estado(valor):
    """
    Normaliza el estado de una capacitación.
    """

    return str(valor or "").strip().lower()


# =====================================================
# EVALUACIÓN DE LÓGICA PROPOSICIONAL
# =====================================================

def evaluar_logica_proposicional(capacitaciones):
    """
    Evalúa las condiciones de las capacitaciones de un empleado.

    Proposiciones:

    P: Existe al menos una capacitación vencida.

    Q: Existe al menos una capacitación pendiente
       o en progreso cuya fecha límite está dentro
       de los próximos 30 días.

    R: Existe al menos una capacitación marcada
       con riesgo alto.

    Expresión lógica:

    P OR Q OR R

    Si alguna proposición es verdadera, se recomienda
    dar seguimiento a las capacitaciones del empleado.
    """

    if not isinstance(capacitaciones, (list, tuple)):
        raise TypeError(
            "Las capacitaciones deben recibirse como una lista."
        )

    total = len(capacitaciones)

    # -------------------------------------------------
    # Inicialización de proposiciones
    # -------------------------------------------------

    P = False
    Q = False
    R = False

    # Contadores para explicar el resultado
    total_vencidas = 0
    total_proximas_vencer = 0
    total_riesgo_alto = 0

    # -------------------------------------------------
    # Evaluación de cada capacitación
    # -------------------------------------------------

    for capacitacion in capacitaciones:

        if not isinstance(capacitacion, dict):
            continue

        estado = normalizar_estado(
            capacitacion.get("estado")
        )

        dias_restantes = obtener_dias_restantes(
            capacitacion
        )

        riesgo_alto = es_riesgo_alto(
            capacitacion.get("riesgo_incumplimiento")
        )

        # =============================================
        # PROPOSICIÓN P:
        # Existe una capacitación vencida.
        # =============================================

        esta_vencida = (
            estado == "vencida"
            or (
                dias_restantes is not None
                and dias_restantes < 0
                and estado != "completada"
            )
        )

        if esta_vencida:
            P = True
            total_vencidas += 1

        # =============================================
        # PROPOSICIÓN Q:
        # Existe una capacitación pendiente o en
        # progreso que vence dentro de 30 días.
        # =============================================

        estados_pendientes = [
            "pendiente",
            "en_progreso",
            "en progreso",
        ]

        esta_proxima_a_vencer = (
            estado in estados_pendientes
            and dias_restantes is not None
            and 0 <= dias_restantes <= DIAS_LIMITE
        )

        if esta_proxima_a_vencer:
            Q = True
            total_proximas_vencer += 1

        # =============================================
        # PROPOSICIÓN R:
        # Existe una capacitación con riesgo alto.
        # =============================================

        if riesgo_alto:
            R = True
            total_riesgo_alto += 1

    # =================================================
    # EVALUACIÓN DE LA EXPRESIÓN LÓGICA
    # =================================================

    resultado = P or Q or R

    # =================================================
    # DETERMINACIÓN DEL NIVEL DE ATENCIÓN
    # =================================================

    if total == 0:

        nivel = "Sin información"
        resultado_texto = "No hay capacitaciones registradas."

        recomendacion = (
            "No se dispone de capacitaciones para evaluar. "
            "Es necesario registrar asignaciones para realizar "
            "el análisis."
        )

    elif resultado:

        nivel = "Requiere seguimiento"
        resultado_texto = "Se identificaron condiciones que requieren atención."

        recomendaciones = []

        if P:
            recomendaciones.append(
                "regularizar las capacitaciones vencidas"
            )

        if Q:
            recomendaciones.append(
                "priorizar las capacitaciones próximas a vencer"
            )

        if R:
            recomendaciones.append(
                "revisar las asignaciones identificadas con riesgo alto"
            )

        recomendacion = (
            "Se recomienda "
            + ", ".join(recomendaciones)
            + "."
        )

    else:

        nivel = "Sin alertas prioritarias"
        resultado_texto = (
            "No se identificaron condiciones prioritarias "
            "de seguimiento."
        )

        recomendacion = (
            "Mantener el seguimiento periódico de las "
            "capacitaciones y revisar sus fechas de cumplimiento."
        )

    # =================================================
    # EXPRESIÓN LÓGICA EN TEXTO
    # =================================================

    expresion = (
        f"P ∨ Q ∨ R = "
        f"{'VERDADERO' if resultado else 'FALSO'}"
    )

    # =================================================
    # RESULTADO PARA LA VISTA DE DJANGO
    # =================================================

    return {
        # Valores de las proposiciones
        "proposiciones_logicas": {
            "p": P,
            "q": Q,
            "r": R,
        },

        # Resultado de la evaluación
        "resultado_logico": resultado_texto,
        "nivel_logico": nivel,
        "expresion_logica": expresion,
        "recomendacion_logica": recomendacion,

        # Datos complementarios
        "total_capacitaciones_logica": total,
        "dias_limite_logica": DIAS_LIMITE,

        "total_vencidas_logica": total_vencidas,
        "total_proximas_vencer_logica": total_proximas_vencer,
        "total_riesgo_alto_logica": total_riesgo_alto,
    }
