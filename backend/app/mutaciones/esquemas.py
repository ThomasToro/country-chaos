from pydantic import BaseModel

class ResumenCarga(BaseModel):
    cumple_criterios: bool
    conteo_esperado: dict[str, int]
    conteo_reportado: dict[str, int]
    por_agente: dict[str, dict[str, int]]

class Efecto(BaseModel):
    atributo: str
    variacion: int

class MutacionArbol(BaseModel):
    codigo: str
    nombre: str
    tipo: str
    costo_base: int
    requiere: list[str]
    agentes: list[str]
    efectos: list[Efecto]
    incompatible_con: list[str]

class Arbol(BaseModel):
    mutaciones: list[MutacionArbol]
