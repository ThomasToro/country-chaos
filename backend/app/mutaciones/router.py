from fastapi import APIRouter
from app.mutaciones import servicio
from typing import Literal
from app.mutaciones.esquemas import ResumenCarga, Arbol

router = APIRouter()

@router.post("/arbol/cargar", response_model=ResumenCarga)
def cargar_arbol():
    return servicio.cargar_arbol_desde_csv()

@router.get("/arbol", response_model=Arbol)
def obtener_arbol(agente: Literal["virus", "bacteria", "hongo", "parasito"] | None = None):
    return servicio.obtener_arbol(agente)