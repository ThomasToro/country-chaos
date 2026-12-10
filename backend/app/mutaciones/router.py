from fastapi import APIRouter, HTTPException
from app.mutaciones import servicio
from typing import Literal
from app.mutaciones.esquemas import ResumenCarga, Arbol, CompraIn, CompraOut, EstadoEnfermedad, MutacionDisponible, NuevaEnfermedad, PuntosDiaIn, PuntosDiaOut, Evolucion, PuntosDia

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
        return servicio.comprar(enfermedad_id, compra.codigo)
    except (servicio.EnfermedadNoEncontrada, servicio.MutacionNoEncontrada) as e:
        raise HTTPException(status_code=404, detail=str(e))
    except servicio.CompraInvalida as e:
        raise HTTPException(status_code=409, detail=str(e))

#Endpoints de prueba 

@router.post("/enfermedades", response_model=EstadoEnfermedad, status_code=201)
def crear_enfermedad(datos: NuevaEnfermedad):
    try:
        servicio.crear_enfermedad(datos.id, datos.nombre, datos.agente)
    except servicio.AgenteNoCargado as e:
        raise HTTPException(status_code=409, detail=str(e))
    return servicio.obtener_estado(datos.id)


@router.post("/enfermedades/{enfermedad_id}/puntos/dia", response_model=PuntosDiaOut)
def sumar_puntos_dia(enfermedad_id: str, datos: PuntosDiaIn):
    try:
        eventos = servicio.EventosDia(**datos.eventos.model_dump())
        ganados, disponibles = servicio.sumar_puntos_dia(enfermedad_id, datos.muertes_totales, eventos)
    except servicio.EnfermedadNoEncontrada as e:
        raise HTTPException(status_code=404, detail=str(e))
    return PuntosDiaOut(puntos_ganados=ganados, puntos_disponibles=disponibles)

@router.get("/enfermedades/{enfermedad_id}/evolucion", response_model=Evolucion)
def obtener_evolucion(enfermedad_id: str):
    try:
        return servicio.obtener_evolucion(enfermedad_id)
    except servicio.EnfermedadNoEncontrada as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/enfermedades/{enfermedad_id}/puntos/historial", response_model=list[PuntosDia])
def obtener_historial_puntos(enfermedad_id: str):
    try:
        return servicio.obtener_historial_puntos(enfermedad_id)
    except servicio.EnfermedadNoEncontrada as e:
        raise HTTPException(status_code=404, detail=str(e))
