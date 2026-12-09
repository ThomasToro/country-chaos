from fastapi import APIRouter, HTTPException
from app.mutaciones import servicio
from typing import Literal
from app.mutaciones.esquemas import ResumenCarga, Arbol, CompraIn, CompraOut, EstadoEnfermedad, MutacionDisponible, NuevaEnfermedad

router = APIRouter()

@router.post("/arbol/cargar", response_model=ResumenCarga)
def cargar_arbol():
    return servicio.cargar_arbol_desde_csv()

@router.get("/arbol", response_model=Arbol)
def obtener_arbol(agente: Literal["virus", "bacteria", "hongo", "parasito"] | None = None):
    return servicio.obtener_arbol(agente)

@router.get("/enfermedades/{enfermedad_id}", response_model=EstadoEnfermedad)
def obtener_estado(enfermedad_id: str):
    try:
        return servicio.obtener_estado(enfermedad_id)
    except servicio.EnfermedadNoEncontrada as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/enfermedades/{enfermedad_id}/disponibles", response_model=list[MutacionDisponible])
def obtener_disponibles(enfermedad_id: str):
    try:
        return servicio.obtener_disponibles(enfermedad_id)
    except servicio.EnfermedadNoEncontrada as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/enfermedades/{enfermedad_id}/comprar", response_model=CompraOut)
def comprar(enfermedad_id: str, compra: CompraIn):
    try:
        return servicio.comprar(enfermedad_id, compra.codigo, compra.dia)
    except servicio.EnfermedadNoEncontrada as e:
        raise HTTPException(status_code=404, detail=str(e))
    except servicio.CompraInvalida as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/enfermedades", response_model=EstadoEnfermedad, status_code=201)
def crear_enfermedad(datos: NuevaEnfermedad):
    try:
        return servicio.crear_enfermedad(datos)
    except servicio.AgenteNoCargado as e:
        raise HTTPException(status_code=409, detail=str(e))