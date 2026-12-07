# las reglas: si se puede comprar algo, como cambian los atributos , como se propaga el contagio y demas

from app.contagio import repositorio
from app.contagio.esquemas import TotalCiudades, Mapa

def obtener_total_ciudades():
    total=repositorio.contar_ciudades()
    return TotalCiudades(total=total)


def obtener_mapa():

    ciudades=repositorio.obtener_ciudades()
    rutas=repositorio.obtener_rutas()

    return Mapa(rutas=rutas,ciudades=ciudades)





