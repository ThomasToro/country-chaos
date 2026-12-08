# Endpoints HTTP del módulo de respuesta del país (/pais).
# Todos los endpoints son síncronos (`def`) porque los drivers de Neo4j,
# PostgreSQL y Redis usados en app.comun.conexiones son síncronos.

from fastapi import APIRouter, Query

from app.pais import servicio
from app.pais.esquemas import (
    DecisionPais,
    EstadoPais,
    HistorialPaisDia,
    PaisInput,
    PaisOutput,
    ResultadoReinicio,
)

router = APIRouter()


@router.get("/estado", response_model=EstadoPais)
def obtener_estado_pais():
    return servicio.obtener_estado()


@router.get("/decisiones/{partida_id}", response_model=list[DecisionPais])
def obtener_decisiones_pais(
    partida_id: int,
    limit: int = Query(default=50, ge=1, le=500),
):
    return servicio.obtener_decisiones(partida_id=partida_id, limit=limit)


@router.get("/cura/{partida_id}", response_model=list[HistorialPaisDia])
def obtener_historial_cura(partida_id: int):
    return servicio.obtener_historial_cura(partida_id=partida_id)


@router.post("/reiniciar", response_model=ResultadoReinicio)
def reiniciar_pais():
    return servicio.reiniciar_pais()


@router.post("/evaluar", response_model=PaisOutput)
def evaluar_dia_pais(entrada: PaisInput):
    """Endpoint de soporte para probar el motor del país desde Swagger (/docs).
    En partida real, el motor de contagio llama directo a pais.servicio.evaluar_dia().
    """
    return servicio.evaluar_dia(entrada)
