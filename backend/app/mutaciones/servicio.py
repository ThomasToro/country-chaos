import csv
from pathlib import Path

from app.mutaciones import repositorio 
from app.mutaciones.esquemas import ResumenCarga, Arbol

RUTA_CSV = Path(__file__).resolve().parents[2] / "scripts" / "datos" / "mutaciones.csv"

ATRIBUTOS = ["infectividad", "transmision_aire", "transmision_agua", "transmision_vector",
    "transmision_contacto", "resistencia_ambiental", "resistencia_cura","letalidad", 
    "rapidez_sintomas", "visibilidad", "velocidad_mutacion"]

AGENTES = ["virus", "bacteria", "hongo", "parasito"]

TIPOS = {"INF": "infeccion", "RES": "resistencia", "LET": "letalidad"}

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