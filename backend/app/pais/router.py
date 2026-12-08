# Endpoints HTTP del módulo de respuesta del país (/pais).
# Todos los endpoints son síncronos (`def`) porque los drivers de Neo4j,
# PostgreSQL y Redis usados en app.comun.conexiones son síncronos.

from fastapi import APIRouter

from app.pais import servicio
from app.pais.esquemas import EstadoPais, ResultadoReinicio

router = APIRouter()


@router.get("/estado", response_model=EstadoPais)
def obtener_estado_pais():
    return servicio.obtener_estado()


@router.post("/reiniciar", response_model=ResultadoReinicio)
def reiniciar_pais():
    return servicio.reiniciar_pais()
