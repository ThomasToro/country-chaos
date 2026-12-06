import csv
from pathlib import Path
from app.comun import conexiones


RUTA_CIUDADES = Path(__file__).parent / "datos" / "ciudades.csv"
RUTA_RUTAS = Path(__file__).parent / "datos" / "rutas.csv"

rutas=[]
ciudades= []
with open(RUTA_CIUDADES,mode="r", newline="", encoding="utf-8") as f:

    reader=csv.DictReader(f)

    for fila in reader:

        if fila["En el juego"] != "TRUE":
            continue

        ciudad={
            "nombre":fila["Ciudad"],
            "departamento":fila["Departamento"],
            "poblacion":int(fila["Población 2025 (DANE)"]),
            "altitud_m":int(fila["Altitud (m)"]),
            "temperatura_c":float(fila["Temp. media (°C)"]),
            "latitud":float(fila["Latitud"]),
            "longitud":float(fila["Longitud"]),
            "agua_potable_pct":float(fila["Agua potable % (CNPV 2018)"]),
            "urbano_pct":float(fila["% población urbana (DANE, proy. 2023)"]),
            "es_capital":fila["Ciudad"]=="Bogotá"
        } 

        ciudades.append(ciudad)

with open(RUTA_RUTAS,mode="r", newline="", encoding="utf-8") as f:

    reader=csv.DictReader(f)

    for fila in reader:


        ruta= {
            "origen":fila["Origen"],
            "destino":fila["Destino"],
            "tipo":fila["Tipo"],
            "distancia_km": float(fila["Distancia vial (km)"] if fila["Distancia vial (km)"] else fila["Distancia línea recta (km)"]),
            "flujo_base":int(fila["Flujo base (personas/día)"])
        }

        rutas.append(ruta)


print(len(rutas))
print(rutas[0])
print(sum(1 for r in rutas if r["tipo"] == "carretera"))
#print(len(ciudades))
#print(ciudades[0])


conexiones.abrir_conexiones()

try:

    conexiones.driver_neo4j.execute_query(
        "CREATE CONSTRAINT ciudad_nombre_unico IF NOT EXISTS " \
        "FOR (c:Ciudad) REQUIRE c.nombre IS UNIQUE",database_="neo4j"
    )

    for ciudad in ciudades:
        conexiones.driver_neo4j.execute_query(
            "MERGE (c:Ciudad {nombre: $nombre}) SET c += $propiedades",
            nombre=ciudad["nombre"],
            propiedades=ciudad,
            database_="neo4j",
        )

    
   

    #crear las conexiones 

    for ruta in rutas:
        conexiones.driver_neo4j.execute_query(
            """
            MATCH (c1:Ciudad {nombre: $origen}), (c2:Ciudad {nombre:$destino})
            MERGE (c1)-[r:RUTA {tipo: $tipo}]->(c2) 
            MERGE (c2)-[r2:RUTA {tipo: $tipo}]->(c1)
            SET r += $propiedades, r2+=$propiedades

            """, 
            origen=ruta["origen"], destino=ruta["destino"], tipo=ruta["tipo"],
            propiedades={"distancia_km":ruta["distancia_km"],"flujo_base":ruta["flujo_base"],"flujo_actual":ruta["flujo_base"],"estado":"abierta" }, database_="neo4j"
        )

    records,_,_= conexiones.driver_neo4j.execute_query(
            "MATCH (c:Ciudad) RETURN count(c) AS total",
            database_="neo4j",
        )
    print(records[0]["total"])

    records,_,_= conexiones.driver_neo4j.execute_query(
        "MATCH ()-[r:RUTA]->() RETURN count(r) AS total",
        database_="neo4j",
    )

    print(records[0]["total"])




    




finally:
    conexiones.cerrar_conexiones()

    

        