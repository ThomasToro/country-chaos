#es llo que recibe la peticion http , llama al servicioo y regresa la respuesta 


from fastapi import APIRouter
from app.contagio import servicio
from app.contagio.esquemas import TotalCiudades

router= APIRouter()

@router.get("/ciudades/total", response_model=TotalCiudades)
def total_ciudades():
    numero=servicio.obtener_total_ciudades()
    return TotalCiudades(total=numero)