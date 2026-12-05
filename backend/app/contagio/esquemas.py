# clases de pydantic que describer los json, por eje,poo que tra una mutacion

#le dice a fastapi que forma tiene la respuesta del endpoint get /contagio/ciudades/total
#fastapi verifica que lo que regrese etnga el campo total y que sea un entero, si regreso otra cosa, lanza un error en vez de mandar cosas que no son

#aca se convierte a json auntomaticamente 
#aparece documentado en docs

# Respuesta de GET /contagio/ciudades/total: cuántas ciudades hay cargadas en Neo4jli

#valida lo que el server responde 

from pydantic import BaseModel

class TotalCiudades(BaseModel):
    total:int

