import csv
import uuid
from pathlib import Path
from dataclasses import dataclass

from app.mutaciones import repositorio 
from app.mutaciones.esquemas import ResumenCarga, Arbol, CompraOut, EstadoEnfermedad, MutacionDisponible, NuevaEnfermedad, Evolucion, PuntosDia

RUTA_CSV = Path(__file__).resolve().parents[2] / "scripts" / "datos" / "mutaciones.csv"

ATRIBUTOS = ["infectividad", "transmision_aire", "transmision_agua", "transmision_vector",
    "transmision_contacto", "resistencia_ambiental", "resistencia_cura","letalidad", 
    "rapidez_sintomas", "visibilidad", "velocidad_mutacion"]

AGENTES = ["virus", "bacteria", "hongo", "parasito"]

TIPOS = {"INF": "infeccion", "RES": "resistencia", "LET": "letalidad"}

# Valores iniciales de cada agente (mismo orden que ATRIBUTOS)
_BASE = {
    "virus":    [60, 70, 10, 20, 50, 20, 10, 20, 80, 40, 90],
    "bacteria": [50, 25, 65, 10, 55, 40, 30, 35, 50, 50, 50],
    "hongo":    [35, 55, 15, 5, 40, 75, 60, 25, 20, 20, 20],
    "parasito": [30, 5, 35, 80, 25, 30, 45, 15, 10, 10, 25],
}
ATRIBUTOS_BASE = {agente: dict(zip(ATRIBUTOS, valores)) for agente, valores in _BASE.items()}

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
        "agentes_base": [{"nombre": a, "atributos": ATRIBUTOS_BASE[a]} for a in AGENTES],     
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
    repositorio.invalidar_todos_los_disponibles()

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

class EnfermedadNoEncontrada(LookupError):
    pass


class MutacionNoEncontrada(LookupError):
    pass


def _leer_enfermedad(enfermedad_id: str):
    enf = repositorio.obtener_enfermedad(enfermedad_id)
    if enf is None:
        raise EnfermedadNoEncontrada(f"No existe la enfermedad {enfermedad_id}")

    faltan = [a for a in ATRIBUTOS if a not in enf["base"]]
    if faltan:
        raise RuntimeError(
            f"El agente {enf['agente']} no tiene atributos base ({', '.join(faltan)}). "
            "Ejecuta de nuevo POST /mutaciones/arbol/cargar"
        )

    adquiridas = repositorio.obtener_adquiridas(enfermedad_id)
    efectos = [(e["atributo"], e["variacion"]) for m in adquiridas for e in m["efectos"]]
    base = {a: enf["base"][a] for a in ATRIBUTOS}
    return enf, adquiridas, atributos_actuales(base, efectos)


def obtener_estado(enfermedad_id: str) -> EstadoEnfermedad:
    enf, adquiridas, atributos = _leer_enfermedad(enfermedad_id)
    return EstadoEnfermedad(
        id=enf["id"], nombre=enf["nombre"], agente=enf["agente"], puntos=enf["puntos"],
        atributos=atributos, mutaciones_adquiridas=adquiridas,
    )


def obtener_disponibles(enfermedad_id: str) -> list[MutacionDisponible]:
    _, _, atributos = _leer_enfermedad(enfermedad_id)
    velocidad = atributos["velocidad_mutacion"]
    return [
        MutacionDisponible(**m, costo_final=costo_final(m["costo_base"], velocidad))
        for m in repositorio.obtener_disponibles(enfermedad_id)
    ]


def comprar(enfermedad_id: str, codigo: str, dia: int | None = None) -> CompraOut:
    """El dia que manda el cliente se ignora: la compra queda con el día actual del motor"""
    # Import dentro de la función: partidas y contagio ya importan este módulo (evita un ciclo)
    from app.partidas import servicio as partidas_servicio
    from app.contagio import servicio as contagio_servicio

    enf, _, atributos = _leer_enfermedad(enfermedad_id)
    # el id de la enfermedad es str(partida_id); uno no numérico no es de ninguna partida
    if not (enfermedad_id.isdigit() and partidas_servicio.esta_activa(int(enfermedad_id))):
        raise CompraInvalida("La partida no está activa: solo se puede comprar mientras se juega")
    if codigo not in {m.codigo for m in obtener_arbol().mutaciones}:
        raise MutacionNoEncontrada(f"No existe la mutación {codigo}")
    dia = contagio_servicio.obtener_estado().dia

    disponibles = {m["codigo"]: m for m in repositorio.obtener_disponibles(enfermedad_id)}

    m = disponibles.get(codigo)
    costo = costo_final(m["costo_base"], atributos["velocidad_mutacion"]) if m else 0

    validar_compra(codigo, set(disponibles), enf["puntos"], costo)
    puntos = repositorio.registrar_compra(enfermedad_id, codigo, dia, costo)
    return CompraOut(codigo=codigo, dia=dia, costo_pagado=costo, puntos_restantes=puntos)

class AgenteNoCargado(RuntimeError):
    pass


def crear_enfermedad(enfermedad_id: str, nombre: str, agente: str) -> None:
    """Contrato con partidas: el id llega de afuera (str(partida_id)) y el nodo nace con 0 puntos"""
    if not repositorio.existe_agente(agente):
        raise AgenteNoCargado(
            f"El agente {agente} no existe en Neo4j. Carga el árbol con POST /mutaciones/arbol/cargar"
        )
    repositorio.crear_enfermedad(enfermedad_id, nombre, agente)
    repositorio.invalidar_disponibles(enfermedad_id)


# 1 punto por cada 270.000 muertes acumuladas
MUERTES_POR_PUNTO = 270_000


def sumar_puntos_dia(enfermedad_id: str, muertes_totales: int, eventos: EventosDia) -> tuple[int, int]:
    """Contrato con el motor: se llama al cerrar cada día. Devuelve (puntos_ganados, puntos_disponibles)"""
    contadores = repositorio.obtener_contadores_puntos(enfermedad_id)
    if contadores is None:
        raise EnfermedadNoEncontrada(f"No existe la enfermedad {enfermedad_id}")

    por_muertes = puntos_por_muertes(muertes_totales, MUERTES_POR_PUNTO, contadores["puntos_por_muertes"])
    por_bonos = sum(b.puntos for b in bonos_del_dia(eventos))
    ganados = por_muertes + por_bonos

    disponibles = repositorio.sumar_puntos(enfermedad_id, ganados, por_muertes)
    return ganados, disponibles


def obtener_atributos(enfermedad_id: str) -> dict[str, int]:
    """Contrato con el motor y con el país: los 11 atributos actuales (base + mutaciones, entre 0 y 100)"""
    _, _, atributos = _leer_enfermedad(enfermedad_id)
    return atributos

def obtener_evolucion(enfermedad_id: str) -> Evolucion:
    """Camino evolutivo: qué mutaciones adquirió, en qué día y de cuál dependen."""
    enf = repositorio.obtener_enfermedad(enfermedad_id)
    if enf is None:
        raise EnfermedadNoEncontrada(f"No existe la enfermedad {enfermedad_id}")
    return Evolucion(
        enfermedad_id=enfermedad_id,
        agente=enf["agente"],
        pasos=repositorio.obtener_evolucion(enfermedad_id),
    )


def obtener_historial_puntos(enfermedad_id: str) -> list[PuntosDia]:
    """Puntos ganados y gastados por día. Lo gastado sale de: anterior + ganados - disponibles."""
    if repositorio.obtener_enfermedad(enfermedad_id) is None:
        raise EnfermedadNoEncontrada(f"No existe la enfermedad {enfermedad_id}")
    historial = []
    anterior = 0
    for fila in repositorio.obtener_historial_puntos(enfermedad_id):
        gastados = anterior + fila["puntos_ganados"] - fila["puntos_disponibles"]
        historial.append(PuntosDia(dia=fila["dia"], puntos_ganados=fila["puntos_ganados"],
                                   puntos_gastados=gastados, puntos_disponibles=fila["puntos_disponibles"]))
        anterior = fila["puntos_disponibles"]
    return historial