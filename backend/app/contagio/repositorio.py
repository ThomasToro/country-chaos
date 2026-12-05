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


