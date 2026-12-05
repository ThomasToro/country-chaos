
from app.comun import conexiones

from contextlib import asynccontextmanager

from fastapi import FastAPI



@asynccontextmanager
async def lifespan(app: FastAPI):

    conexiones.abrir_conexiones()

    yield

    conexiones.cerrar_conexiones()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    resultados = {}

    try:
        conexiones.driver_neo4j.verify_connectivity()
        resultados["neo4j"]="ok"

    except Exception as e:
        resultados["neo4j"]=str(e)


    try:
        with conexiones.conexion_pg.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
            resultados["postgres"]="ok"
            

    except Exception as e:
        resultados["postgres"]=str(e)

    try:
        conexiones.cliente_redis.ping()
        resultados["redis"]="ok"
            

    except Exception as e:
        resultados["redis"]=str(e)


    return resultados