import csv
from pathlib import Path
from app.comun import conexiones


RUTA = Path(__file__).parent / "datos" / "ciudades.csv"

ciudades= []
with open(RUTA,mode="r", newline="", encoding="utf-8") as f:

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

print(len(ciudades))
print(ciudades[0])


conexiones.abrir_conexiones()

try:
    conexiones.driver_neo4j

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

    records,_,_= conexiones.driver_neo4j.execute_query(
        "MATCH (c:Ciudad) RETURN count(c) AS total",
        database_="neo4j",
    )

    print(records[0]["total"])

finally:
    conexiones.cerrar_conexiones()

    

        