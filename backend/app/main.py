
from app.comun import conexiones

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.contagio.router import router as contagio_router
from app.mutaciones.router import router as mutaciones_router
from app.mutaciones import repositorio as repositorio_mutaciones
from app.pais.router import router as pais_router
from app.partidas.router import router as partidas_router
from app.partidas import servicio as partidas_servicio


from fastapi.middleware.cors import CORSMiddleware




@asynccontextmanager
async def lifespan(app: FastAPI):

    conexiones.abrir_conexiones()
    partidas_servicio.al_arrancar_servidor()

    yield

    conexiones.cerrar_conexiones()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

#incluimos el router de contagio
app.include_router(contagio_router, prefix="/contagio", tags=["contagio"])
app.include_router(mutaciones_router, prefix="/mutaciones", tags=["mutaciones"])
app.include_router(pais_router, prefix="/pais", tags=["pais"])
app.include_router(partidas_router, prefix="/partidas", tags=["partidas"])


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