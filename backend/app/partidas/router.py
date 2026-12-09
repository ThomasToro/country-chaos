#recibe la peticion http, llama al servicio y regresa la respuesta
#ValueError (se rompe una regla) -> 409, LookupError (no existe la partida) -> 404

from fastapi import APIRouter, HTTPException
from app.partidas import servicio
from app.partidas.esquemas import PartidaIn, TerminarIn, Partida, FilaRanking


router= APIRouter()

@router.post("", response_model=Partida, status_code=201)
def crear_partida(datos: PartidaIn):
    try:
        return servicio.crear_partida(datos)
    except ValueError as e:
        raise HTTPException(409, detail=str(e))

@router.post("/{partida_id}/pausar", response_model=Partida)
def pausar(partida_id: int):
    try:
        return servicio.pausar(partida_id)
    except ValueError as e:
        raise HTTPException(409, detail=str(e))
    except LookupError as e:
        raise HTTPException(404, detail=str(e))

@router.post("/{partida_id}/reanudar", response_model=Partida)
def reanudar(partida_id: int):
    try:
        return servicio.reanudar(partida_id)
    except ValueError as e:
        raise HTTPException(409, detail=str(e))
    except LookupError as e:
        raise HTTPException(404, detail=str(e))

@router.post("/{partida_id}/terminar", response_model=Partida)
def terminar(partida_id: int, datos: TerminarIn):
    try:
        return servicio.terminar(partida_id, datos.resultado)
    except ValueError as e:
        raise HTTPException(409, detail=str(e))
    except LookupError as e:
        raise HTTPException(404, detail=str(e))

#OJO: /ranking y /en-curso van antes de /{partida_id}; si no, FastAPI intenta convertir "en-curso" a int y responde 422
@router.get("/ranking", response_model=list[FilaRanking])
def ranking():
    return servicio.obtener_ranking()

@router.get("/en-curso", response_model=Partida)
def en_curso():
    try:
        return servicio.obtener_en_curso()
    except LookupError as e:
        raise HTTPException(404, detail=str(e))

@router.get("/{partida_id}", response_model=Partida)
def obtener(partida_id: int):
    try:
        return servicio.obtener(partida_id)
    except LookupError as e:
        raise HTTPException(404, detail=str(e))
