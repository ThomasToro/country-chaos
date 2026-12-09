#es llo que recibe la peticion http , llama al servicioo y regresa la respuesta 


from fastapi import APIRouter, HTTPException
from app.contagio import servicio
from app.contagio.esquemas import TotalCiudades, Mapa, EstadoPartida, IniciarPartida
from app.contagio import motor


router= APIRouter()

@router.get("/ciudades/total", response_model=TotalCiudades)
def total_ciudades():
    numero=servicio.obtener_total_ciudades()
    return numero

@router.get("/mapa", response_model=Mapa)
def obtener_mapa():
    mapa=servicio.obtener_mapa()
    return mapa

@router.post("/iniciar",response_model=EstadoPartida)
def iniciar_partida(datos: IniciarPartida):
    # Endpoint de prueba: usa partida_id = 1. En el juego real, la partida la crea POST /partidas (rol 4).
    return servicio.iniciar_partida(1, datos.agente, datos.ciudad_inicial)


@router.post("/avanzar-dia",response_model=EstadoPartida)
def avanzar_dia():
    if motor.estado is None:
        raise HTTPException(status_code=409,detail="No hay una partida activa. Inicia una primero.")

    if motor.estado["resultado"] is not None:
        raise HTTPException(status_code=409,detail="La partida ya terminó")


    return servicio.avanzar_dia()
