# clases de pydantic que describer los json, por eje,poo que tra una mutacion

#le dice a fastapi que forma tiene la respuesta del endpoint get /contagio/ciudades/total
#fastapi verifica que lo que regrese etnga el campo total y que sea un entero, si regreso otra cosa, lanza un error en vez de mandar cosas que no son

#aca se convierte a json auntomaticamente 
#aparece documentado en docs

# Respuesta de GET /contagio/ciudades/total: cuántas ciudades hay cargadas en Neo4j

#valida lo que el server responde 

from pydantic import BaseModel

class TotalCiudades(BaseModel):
    total:int


class Ciudad(BaseModel):
    nombre:str
    altitud_m:int
    departamento:str
    es_capital:bool
    agua_potable_pct:float
    latitud:float
    longitud:float
    poblacion:int
    temperatura_c:float
    urbano_pct:float


class Ruta(BaseModel):
    origen:str
    destino:str
    tipo:str
    distancia_km:float
    flujo_base:int
    flujo_actual:int
    estado:str

class Mapa(BaseModel):
    ciudades: list[Ciudad]
    rutas: list[Ruta]


class EstadoCiudad(BaseModel):
    nombre:str
    poblacion:int
    sanos:int
    infectados:int
    muertos:int
    aniquilada:bool = False  # sanos <= UMBRAL_VICTORIA * poblacion (lo decide el motor)

class EstadoPartida(BaseModel):
    dia:int 
    agente:str
    atributos:dict[str,int]
    ciudades:list[EstadoCiudad]
    resultado: str | None 
    eventos_dia: dict
    pais: dict | None




