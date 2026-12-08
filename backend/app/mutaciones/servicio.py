import csv
from pathlib import Path
from dataclasses import dataclass

from app.mutaciones import repositorio 
from app.mutaciones.esquemas import ResumenCarga, Arbol

RUTA_CSV = Path(__file__).resolve().parents[2] / "scripts" / "datos" / "mutaciones.csv"

ATRIBUTOS = ["infectividad", "transmision_aire", "transmision_agua", "transmision_vector",
    "transmision_contacto", "resistencia_ambiental", "resistencia_cura","letalidad", 
    "rapidez_sintomas", "visibilidad", "velocidad_mutacion"]

AGENTES = ["virus", "bacteria", "hongo", "parasito"]

TIPOS = {"INF": "infeccion", "RES": "resistencia", "LET": "letalidad"}

ATRIBUTO_MIN = 0
ATRIBUTO_MAX = 100

BONO_PRIMERA_MUERTE = 2
BONO_CIUDAD_INFECTADA = 1 
BONO_RUTA_NUEVA = 2
BONO_CIUDAD_ANIQUILADA = 2
BONO_CAPITAL_ANIQUILADA = 2

class CompraInvalida(ValueError):
    """La compra no se puede hacer; el mensaje explica por qué"""


@dataclass(frozen=True)
class Bono:
    motivo: str
    puntos: int


@dataclass(frozen=True)
class EventosDia:
    """Eventos nuevos del día que entrega el motor de contagio (rol 1)"""
    primera_muerte: bool = False
    ciudades_infectadas_nuevas: int = 0
    tipos_ruta_nuevos: int = 0
    ciudades_aniquiladas: int = 0
    capital_aniquilada: bool = False

def leer_csv() -> dict:
    mutaciones, requiere, aplica_a, modifica = [], [], [], []
    incompatibles = set()

    with open (RUTA_CSV, newline = "", encoding = "utf-8") as f:
        for fila in csv.DictReader(f):
            codigo = fila ["id"].strip()
            mutaciones.append({
                "codigo": codigo,
                "nombre": fila["nombre"].strip(),
                "tipo": TIPOS[fila["tipo"].strip()],
                "costo_base": int(fila ["costo_base"])
            })
            if fila["requiere"].strip():
                requiere.append({"codigo": codigo, "requiere": fila["requiere"].strip()})
            for agente in fila["agentes"].split("|"):
                aplica_a.append({"codigo": codigo, "agente": agente.strip()})
            for efecto in fila["efectos"].split("|"):
                atributo, delta = efecto.split(":")
                modifica.append({"codigo": codigo, "atributo": atributo.strip(), "delta": int(delta)})
            if fila["incompatible_con"].strip():
                incompatibles.add(tuple(sorted((codigo, fila["incompatible_con"].strip()))))
    
    return{
        "atributos": ATRIBUTOS,
        "agentes": AGENTES,
        "mutaciones": mutaciones,
        "requiere": requiere,
        "aplica_a": aplica_a,
        "modifica": modifica,
        "incompatibles": [{"a": a, "b": b} for a, b in sorted(incompatibles)]
    }

def cargar_arbol_desde_csv() -> ResumenCarga:
    datos = leer_csv()

    repositorio.crear_restricciones()
    repositorio.cargar_arbol(datos)

    esperado = {
        "Mutacion": len(datos["mutaciones"]),
        "REQUIERE": len(datos["requiere"]),
        "APLICA_A": len(datos["aplica_a"]),
        "MODIFICA": len(datos["modifica"]),
        "INCOMPATIBLE_CON": len(datos["incompatibles"]),
    }
    real = repositorio.contar_arbol()

    por_agente: dict[str, dict[str, int]] = {}
    for fila in repositorio.contar_por_agente():
        por_agente.setdefault(fila["agente"], {})[fila["tipo"]] = fila["n"]

    # mínimos: 15 mutaciones por agente y 4 de cada tipo
    cumple_minimos = all(
        sum(por_agente.get(a, {}).values()) >= 15
        and all(por_agente.get(a, {}).get(t, 0) >= 4 for t in TIPOS.values())
        for a in AGENTES
    )

    return ResumenCarga(
        cumple_criterios=(real == esperado and cumple_minimos),
        conteo_esperado=esperado,
        conteo_reportado=real,
        por_agente=por_agente,
    )

def obtener_arbol(agente: str | None = None) -> Arbol:
    mutaciones = repositorio.obtener_arbol(agente)
    return Arbol(mutaciones=mutaciones)

def limitar(valor: int) -> int:
    return max(ATRIBUTO_MIN, min(ATRIBUTO_MAX, valor))


def costo_final(costo_base: int, velocidad_mutacion: int) -> int:
    """max(1, round(costo_base * (150 - velocidad_mutacion) / 100)), redondeo 0,5 hacia arriba."""
    return max(1, (costo_base * (150 - velocidad_mutacion) + 50) // 100)


def atributos_actuales(base: dict[str, int], efectos: list[tuple[str, int]]) -> dict[str, int]:
    """clamp(base + suma de efectos, 0, 100). Se suma primero y se limita al final."""
    sumas = dict.fromkeys(base, 0)
    for atributo, delta in efectos:
        sumas[atributo] = sumas.get(atributo, 0) + delta
    return {a: limitar(base.get(a, 0) + sumas.get(a, 0)) for a in set(base) | set(sumas)}


def puntos_por_muertes(muertes_acumuladas: int, muertes_por_punto: int, puntos_ya_otorgados: int) -> int:
    if muertes_por_punto <= 0:
        raise ValueError("muertes_por_punto debe ser mayor que 0")
    return max(0, muertes_acumuladas // muertes_por_punto - puntos_ya_otorgados)


def bonos_del_dia(eventos: EventosDia) -> list[Bono]:
    bonos: list[Bono] = []
    if eventos.primera_muerte:
        bonos.append(Bono("Primera muerte", BONO_PRIMERA_MUERTE))
    if eventos.ciudades_infectadas_nuevas > 0:
        n = eventos.ciudades_infectadas_nuevas
        bonos.append(Bono(f"Ciudades nuevas infectadas ({n})", n * BONO_CIUDAD_INFECTADA))
    if eventos.tipos_ruta_nuevos > 0:
        n = eventos.tipos_ruta_nuevos
        bonos.append(Bono(f"Tipos de ruta nuevos ({n})", n * BONO_RUTA_NUEVA))
    if eventos.ciudades_aniquiladas > 0:
        n = eventos.ciudades_aniquiladas
        bonos.append(Bono(f"Ciudades aniquiladas ({n})", n * BONO_CIUDAD_ANIQUILADA))
    if eventos.capital_aniquilada:
        bonos.append(Bono("Capital aniquilada", BONO_CAPITAL_ANIQUILADA))
    return bonos


def validar_compra(codigo: str, disponibles: set[str], puntos_disponibles: int, costo: int) -> None:
    if codigo not in disponibles:
        raise CompraInvalida(
            f"{codigo} no está disponible (ya adquirida, faltan requisitos o es incompatible con otra adquirida)"
        )
    if puntos_disponibles < costo:
        raise CompraInvalida(f"Puntos insuficientes para {codigo}: cuesta {costo} y tienes {puntos_disponibles}")