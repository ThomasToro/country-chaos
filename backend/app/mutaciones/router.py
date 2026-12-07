from fastapi import APIRouter
from app.mutaciones import servicio
from app.mutaciones.esquemas import ResumenCarga

router = APIRouter()

@router.post("/arbol/cargar", response_model=ResumenCarga)
def cargar_arbol():
    return servicio.cargar_arbol_desde_csv()