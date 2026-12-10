# Clases de Pydantic que describen los JSON de entrada y salida de /partidas.
# FastAPI las usa para validar lo que llega y lo que se responde, y las muestra en /docs.

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

# Texto obligatorio: se le quitan los espacios de los extremos y no puede quedar vacío (si no, 422)
TextoNoVacio = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


# Lo que recibe POST /partidas
class PartidaIn(BaseModel):
    jugador: TextoNoVacio
    nombre_enfermedad: TextoNoVacio
    agente: Literal["virus", "bacteria", "hongo", "parasito"]
    ciudad_inicial: str


# Lo que recibe POST /partidas/{id}/terminar
class TerminarIn(BaseModel):
    resultado: Literal["ganada", "perdida"]


# Lo que devuelven POST /partidas, /pausar, /reanudar y /terminar
class Partida(BaseModel):
    id: int
    jugador: str
    nombre_enfermedad: str
    agente: str
    ciudad_inicial: str
    estado: str
    dia_actual: int
    creado_en: datetime
    terminada_en: datetime | None


# Cada fila de GET /partidas/ranking
class FilaRanking(BaseModel):
    posicion: int
    jugador: str
    nombre_enfermedad: str
    agente: str
    dias: int
    fecha: datetime
