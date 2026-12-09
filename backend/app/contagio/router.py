#es llo que recibe la peticion http , llama al servicioo y regresa la respuesta 


from fastapi import APIRouter, HTTPException
from app.contagio import servicio
from app.contagio.esquemas import TotalCiudades, Mapa, EstadoPartida
from app.contagio import motor
from app.partidas import servicio as partidas_servicio


router= APIRouter()

@router.get("/ciudades/total", response_model=TotalCiudades)
def total_ciudades():
    numero=servicio.obtener_total_ciudades()
    return numero

@router.get("/mapa", response_model=Mapa)
def obtener_mapa():
    mapa=servicio.obtener_mapa()
    return mapa


@router.post("/avanzar-dia",response_model=EstadoPartida)
def avanzar_dia():
    if motor.estado is None:
        raise HTTPException(status_code=409,detail="No hay una partida activa. Inicia una primero.")

    if motor.estado["resultado"] is not None:
        raise HTTPException(status_code=409,detail="La partida ya terminó")

    if not partidas_servicio.esta_activa(motor.estado["partida_id"]):
        raise HTTPException(status_code=409,detail="La partida no esta activa.")

    return servicio.avanzar_dia()

@router.get("/estado",response_model=EstadoPartida)
def obtener_estado():

    if motor.estado is None:
        raise HTTPException(status_code=409,detail="No hay partida activa aun") 

    return servicio.obtener_estado()