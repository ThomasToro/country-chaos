# las reglas: si se puede comprar algo, como cambian los atributos , como se propaga el contagio y demas

from app.contagio import repositorio

def obtener_total_ciudades():
    total=repositorio.contar_ciudades()
    return total

