from pydantic import BaseModel

class ResumenCarga(BaseModel):
    cumple_criterios: bool
    conteo_esperado: dict[str, int]
    conteo_reportado: dict[str, int]
    por_agente: dict[str, dict[str, int]]