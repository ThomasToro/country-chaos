# las reglas: si se puede comprar algo, como cambian los atributos , como se propaga el contagio y demas

from app.contagio import repositorio
from app.contagio.esquemas import TotalCiudades, Mapa, IniciarPartida, EstadoPartida
from app.contagio import motor

def obtener_total_ciudades():
    total=repositorio.contar_ciudades()
    return TotalCiudades(total=total)


def obtener_mapa():

    ciudades=repositorio.obtener_ciudades()
    rutas=repositorio.obtener_rutas()

    return Mapa(rutas=rutas,ciudades=ciudades)


def iniciar_partida(partida_id,agente,ciudad_inicial):
    estado=motor.iniciar_partida(partida_id, agente,ciudad_inicial)

    return EstadoPartida(dia=estado["dia"],agente=estado["agente"],atributos=estado["atributos"],ciudades=list(estado["ciudades"].values()),resultado=estado["resultado"], eventos_dia=estado["eventos_dia"])


    
def avanzar_dia():
    estado= motor.avanzar_dia()
    return EstadoPartida(dia=estado["dia"],agente=estado["agente"],atributos=estado["atributos"],ciudades=list(estado["ciudades"].values()), resultado=estado["resultado"], eventos_dia=estado["eventos_dia"])


    
