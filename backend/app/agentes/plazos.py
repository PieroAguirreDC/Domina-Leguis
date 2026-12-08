"""Calculador de plazos: días, días hábiles (feriados nacionales de Perú), meses y años."""
import calendar
from datetime import date, timedelta
from functools import lru_cache
from typing import Literal

from langchain_core.tools import tool

# Feriados nacionales de fecha fija (Ley 31549 y normas posteriores)
FERIADOS_FIJOS = [
    (1, 1),    # Año Nuevo
    (5, 1),    # Día del Trabajo
    (6, 7),    # Batalla de Arica y Día de la Bandera
    (6, 29),   # San Pedro y San Pablo
    (7, 23),   # Día de la Fuerza Aérea
    (7, 28),   # Fiestas Patrias
    (7, 29),   # Fiestas Patrias
    (8, 6),    # Batalla de Junín
    (8, 30),   # Santa Rosa de Lima
    (10, 8),   # Combate de Angamos
    (11, 1),   # Todos los Santos
    (12, 8),   # Inmaculada Concepción
    (12, 9),   # Batalla de Ayacucho
    (12, 25),  # Navidad
]


def domingo_de_pascua(anio: int) -> date:
    """Algoritmo de Meeus/Jones/Butcher (calendario gregoriano)."""
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(anio, mes, dia)


@lru_cache
def feriados(anio: int) -> frozenset[date]:
    pascua = domingo_de_pascua(anio)
    moviles = {pascua - timedelta(days=3), pascua - timedelta(days=2)}  # Jueves y Viernes Santo
    return frozenset({date(anio, m, d) for m, d in FERIADOS_FIJOS} | moviles)


def es_habil(dia: date) -> bool:
    return dia.weekday() < 5 and dia not in feriados(dia.year)


def siguiente_habil(dia: date) -> date:
    while not es_habil(dia):
        dia += timedelta(days=1)
    return dia


def sumar_meses(dia: date, meses: int) -> date:
    total = dia.month - 1 + meses
    anio, mes = dia.year + total // 12, total % 12 + 1
    return date(anio, mes, min(dia.day, calendar.monthrange(anio, mes)[1]))


Unidad = Literal["dias", "dias_habiles", "meses", "anios"]


def vencimiento(inicio: date, cantidad: int, unidad: Unidad) -> date:
    """Se cuenta desde el día siguiente al inicio. Si vence en día inhábil, pasa al siguiente hábil."""
    if unidad == "dias_habiles":
        dia, contados = inicio, 0
        while contados < cantidad:
            dia += timedelta(days=1)
            if es_habil(dia):
                contados += 1
        return dia
    if unidad == "dias":
        fin = inicio + timedelta(days=cantidad)
    elif unidad == "meses":
        fin = sumar_meses(inicio, cantidad)
    else:
        fin = sumar_meses(inicio, 12 * cantidad)
    return siguiente_habil(fin)


DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
NOMBRE_UNIDAD = {"dias": "días calendario", "dias_habiles": "días hábiles", "meses": "meses", "anios": "años"}


@tool
def calcular_plazo(fecha_inicio: str, cantidad: int, unidad: Unidad) -> str:
    """Calcula cuándo vence un plazo legal en Perú.
    fecha_inicio: AAAA-MM-DD (por ejemplo, la fecha de notificación o del despido).
    cantidad: número de días, meses o años. unidad: dias, dias_habiles, meses o anios."""
    try:
        inicio = date.fromisoformat(fecha_inicio)
    except ValueError:
        return "La fecha debe tener el formato AAAA-MM-DD."
    if not 0 < cantidad <= 3650:
        return "La cantidad debe estar entre 1 y 3650."
    fin = vencimiento(inicio, cantidad, unidad)
    return (
        f"Plazo de {cantidad} {NOMBRE_UNIDAD[unidad]} desde el {inicio.isoformat()}: "
        f"vence el {fin.isoformat()} ({DIAS[fin.weekday()]}). "
        "Se cuenta desde el día siguiente y, si vence en día inhábil, pasa al siguiente día hábil."
    )


CALCULADOR = {
    "name": "calculador_plazos",
    "description": "Calcula fechas de vencimiento de plazos legales en Perú (días, días hábiles con feriados, meses o años).",
    "system_prompt": (
        "Eres el calculador de plazos de Domina Leguis. Para cada plazo que te pidan, identifica la fecha de inicio "
        "y la unidad, usa calcular_plazo y devuelve una lista: plazo, norma que lo fija (si te la dieron), fecha de "
        "inicio y fecha de vencimiento. Si falta la fecha de inicio, dilo en vez de suponerla."
    ),
    "tools": [calcular_plazo],
}
