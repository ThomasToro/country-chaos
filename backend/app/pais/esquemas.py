# Esquemas Pydantic del módulo de respuesta del país (Rol 3).
# Siguen la sección 5 de CONTRATO.md: claves en snake_case sin tildes y
# nombres de ciudad exactamente como están en Neo4j (con tildes).

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

TipoAgente = Literal["virus", "bacteria", "hongo", "parasito"]
NivelAlerta = Literal[
    "desapercibido",
    "bajo_riesgo",
    "potencialmente_peligroso",
    "crisis_total",
]
EstadoRuta = Literal["abierta", "restringida", "casi_cerrada"]
TipoRuta = Literal["vuelo", "carretera", "fluvial_maritimo"]
TipoMedida = Literal[
    "deteccion_brote",
    "cambio_alerta",
    "cierre_ruta",
    "reapertura_ruta",
    "medida_sanitaria",
    "rebeldia_social",
    "retroceso_cura",
    "cura_completada",
]


class AtributosEnfermedad(BaseModel):
    model_config = ConfigDict(extra="ignore")

    infectividad: float
    transmision_aire: float
    transmision_agua: float
    transmision_vector: float
    transmision_contacto: float
    resistencia_ambiental: float
    resistencia_cura: float
    letalidad: float
    rapidez_sintomas: float
    visibilidad: float
    velocidad_mutacion: float


class CiudadDia(BaseModel):
    model_config = ConfigDict(extra="ignore")

    nombre: str
    poblacion: int
    sanos: int
    infectados: int
    muertos: int
    es_capital: bool
    altitud_m: int
    temperatura_c: float
    urbano_pct: float
    agua_potable_pct: float


class PaisInput(BaseModel):
    partida_id: int
    dia: int
    tipo_agente: TipoAgente
    atributos_enfermedad: AtributosEnfermedad
    ciudades: list[CiudadDia]


class MedidaActiva(BaseModel):
    codigo: str
    alcance: list[str]
    dias_restantes: int | None = None


class MultiplicadoresContagio(BaseModel):
    infectividad_mult: float = 1.0
    transmision_aire_mult: float = 1.0
    transmision_agua_mult: float = 1.0
    transmision_vector_mult: float = 1.0
    transmision_contacto_mult: float = 1.0
    resistencia_ambiental_mult: float = 1.0
    letalidad_mult: float = 1.0


class ModificadoresContagio(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    global_: MultiplicadoresContagio = Field(
        default_factory=MultiplicadoresContagio,
        alias="global",
        serialization_alias="global",
    )
    por_ciudad: dict[str, MultiplicadoresContagio] = Field(default_factory=dict)


class DecisionPais(BaseModel):
    tipo_medida: TipoMedida
    objetivo: str
    dia: int
    motivo: str
    noticia: str


class PaisOutput(BaseModel):
    detectada: bool
    nivel_alerta: NivelAlerta
    cura_pct: float
    tasa_cura_diaria: float
    presion_social: float
    medidas_activas: list[MedidaActiva]
    modificadores_contagio: ModificadoresContagio
    rutas_actualizadas: int
    decisiones_dia: list[DecisionPais]


class EstadoPais(BaseModel):
    detectada: bool
    nivel_alerta: NivelAlerta
    cura_pct: float
    tasa_cura_diaria: float
    presion_social: float
    medidas_activas: list[MedidaActiva]


class ResultadoReinicio(BaseModel):
    ok: bool
    rutas_restauradas: int


class RutaEstado(BaseModel):
    origen: str
    destino: str
    tipo: TipoRuta
    flujo_base: int
    flujo_actual: int
    estado: EstadoRuta


class ResumenRutas(BaseModel):
    total: int
    abierta: int
    restringida: int
    casi_cerrada: int


class HistorialPaisDia(BaseModel):
    dia: int
    cura_pct: float
    nivel_alerta: NivelAlerta
    presion_social: float
