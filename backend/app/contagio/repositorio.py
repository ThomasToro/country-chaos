#las consusltas en cypher, sql, redis incluido el patron del cache
#buscar primero en redis y si no está miramos en la base

from app.comun import conexiones

def contar_ciudades():
    
    #este metodo regresa los registros, un resumen y las claves

    records,summary,keys= conexiones.driver_neo4j.execute_query(
        "MATCH (c:Ciudad) RETURN count(c) AS total",
    database_="neo4j",
    ) 

    return records[0]["total"]


def obtener_ciudades():

    records,_,_= conexiones.driver_neo4j.execute_query(
        "MATCH (c:Ciudad) RETURN c {.*} AS ciudad",
        database_="neo4j"
    )

    resultado=[]

    for record in records:
        resultado.append(record["ciudad"])

    return resultado

def obtener_rutas():

    records,_,_ = conexiones.driver_neo4j.execute_query(
        "MATCH (a:Ciudad)-[r:RUTA]->(b:Ciudad) RETURN r {.*, origen:a.nombre, destino:b.nombre} AS ruta",
        database_="neo4j"
    )

    resultado=[]

    for record in records:
        resultado.append(record["ruta"])

    return resultado


if __name__ == "__main__":
    conexiones.abrir_conexiones()
    ciudades = obtener_ciudades()
    rutas = obtener_rutas()
    print(len(ciudades), len(rutas))
    print(ciudades[0])
    print(rutas[0])
    conexiones.cerrar_conexiones()

