from pydantic import BaseModel, Field
from typing import Literal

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

class MutacionDisponible(BaseModel):
    codigo: str
    nombre: str
    tipo: str
    costo_base: int
    costo_final: int
    efectos: list[Efecto]


class MutacionAdquirida(BaseModel):
    codigo: str
    nombre: str
    dia: int
    costo_pagado: int
    efectos: list[Efecto]


class EstadoEnfermedad(BaseModel):
    id: str
    nombre: str
    agente: str
    puntos: int
    atributos: dict[str, int]
    mutaciones_adquiridas: list[MutacionAdquirida]


class CompraIn(BaseModel):
    codigo: str
    dia: int | None = None  # se ignora: el día lo pone el motor (se deja para no romper el front)


class CompraOut(BaseModel):
    codigo: str
    dia: int
    costo_pagado: int
    puntos_restantes: int

class NuevaEnfermedad(BaseModel):
    id: str = Field(min_length=1)
    nombre: str = Field(min_length=1, max_length=60)
    agente: Literal["virus", "bacteria", "hongo", "parasito"]


class EventosDiaIn(BaseModel):
    primera_muerte: bool = False
    ciudades_infectadas_nuevas: int = Field(default=0, ge=0)
    tipos_ruta_nuevos: int = Field(default=0, ge=0)
    ciudades_aniquiladas: int = Field(default=0, ge=0)
    capital_aniquilada: bool = False


class PuntosDiaIn(BaseModel):
    muertes_totales: int = Field(ge=0)
    eventos: EventosDiaIn = Field(default_factory=EventosDiaIn)


class PuntosDiaOut(BaseModel):
    puntos_ganados: int
    puntos_disponibles: int


class PasoEvolucion(BaseModel):
    codigo: str
    nombre: str
    tipo: str
    dia: int
    costo_pagado: int
    requiere: list[str]


class Evolucion(BaseModel):
    enfermedad_id: str
    agente: str
    pasos: list[PasoEvolucion]


class PuntosDia(BaseModel):
    dia: int
    puntos_ganados: int
    puntos_gastados: int
    puntos_disponibles: int