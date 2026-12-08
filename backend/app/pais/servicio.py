# Estado en memoria y lógica base del módulo de respuesta del país (Rol 3).
# Regla de arquitectura: este módulo nunca ejecuta Cypher ni Redis directo;
# delega toda persistencia en app.pais.repositorio.

from dataclasses import dataclass, field

from app.pais import repositorio
from app.pais.esquemas import (
    EstadoPais,
    EstadoRuta,
    MedidaActiva,
    NivelAlerta,
    ResultadoReinicio,
    ResumenRutas,
    RutaEstado,
    TipoRuta,
)

PORCENTAJE_FLUJO: dict[str, float] = {
    "abierta": 1.0,
    "restringida": 0.40,
    "casi_cerrada": 0.10,
}


@dataclass
class EstadoInternoPais:
    """Estado de la partida activa (una sola partida a la vez según CONTRATO.md)."""

    detectada: bool = False
    nivel_alerta: NivelAlerta = "desapercibido"
    cura_pct: float = 0.0
    tasa_cura_diaria: float = 0.0
    presion_social: float = 0.0
    medidas_activas: list[MedidaActiva] = field(default_factory=list)
    dias_bajo_umbral: int = 0
    dias_repunte: int = 0
    descendio_desde: NivelAlerta | None = None
    dias_alivio_por_ciudad: dict[str, int] = field(default_factory=dict)
    acciones_pendientes: list[dict] = field(default_factory=list)
    muertes_totales_previas: int = 0
    muertes_diarias_previas: int = 0
    resistencia_cura_previa: float | None = None
    ultimo_dia_protesta: int | None = None


_estado = EstadoInternoPais()


def calcular_flujo_actual(flujo_base: int, estado: EstadoRuta) -> int:
    """Calcula flujo_actual según el estado de la ruta (sección 5.3 de CONTRATO.md)."""
    if estado == "abierta":
        return flujo_base
    if estado == "restringida":
        return round(flujo_base * PORCENTAJE_FLUJO["restringida"])
    if estado == "casi_cerrada":
        return max(1, round(flujo_base * PORCENTAJE_FLUJO["casi_cerrada"]))
    raise ValueError(f"Estado de ruta no válido: {estado}")


def obtener_estado_interno() -> EstadoInternoPais:
    """Devuelve la instancia activa del estado en memoria (uso interno del módulo)."""
    return _estado


def reiniciar_estado_memoria() -> None:
    """Reinicia el estado en memoria del país a sus valores iniciales."""
    global _estado
    _estado = EstadoInternoPais()


def obtener_estado() -> EstadoPais:
    """Devuelve el estado público actual del país para GET /pais/estado."""
    return EstadoPais(
        detectada=_estado.detectada,
        nivel_alerta=_estado.nivel_alerta,
        cura_pct=round(_estado.cura_pct, 2),
        tasa_cura_diaria=round(_estado.tasa_cura_diaria, 2),
        presion_social=round(_estado.presion_social, 2),
        medidas_activas=list(_estado.medidas_activas),
    )


def reiniciar_pais() -> ResultadoReinicio:
    """Restaura las 138 rutas en Neo4j, limpia Redis y reinicia el estado en memoria."""
    rutas_restauradas = repositorio.restaurar_todas_las_rutas()
    reiniciar_estado_memoria()
    return ResultadoReinicio(ok=True, rutas_restauradas=rutas_restauradas)


def obtener_resumen_rutas() -> ResumenRutas:
    """Consulta en Neo4j cuántas rutas están abiertas, restringidas y casi cerradas."""
    conteo = repositorio.contar_rutas_por_estado()
    return ResumenRutas(**conteo)


def listar_rutas(
    origen: str | None = None,
    tipo: TipoRuta | None = None,
) -> list[RutaEstado]:
    """Lista las rutas dirigidas desde Neo4j con su estado y flujo actual."""
    filas = repositorio.obtener_rutas(origen=origen, tipo=tipo)
    return [RutaEstado(**fila) for fila in filas]


def cambiar_estado_ruta(
    origen: str,
    destino: str,
    tipo: TipoRuta,
    nuevo_estado: EstadoRuta,
) -> RutaEstado | None:
    """Cambia el estado de una ruta en Neo4j recalculando flujo_actual e invalidando Redis."""
    rutas_origen = repositorio.obtener_rutas(origen=origen, tipo=tipo)
    objetivo = next((r for r in rutas_origen if r["destino"] == destino), None)
    if objetivo is None:
        return None

    nuevo_flujo = calcular_flujo_actual(objetivo["flujo_base"], nuevo_estado)
    actualizada = repositorio.actualizar_ruta(
        origen=origen,
        destino=destino,
        tipo=tipo,
        estado=nuevo_estado,
        flujo_actual=nuevo_flujo,
    )
    if actualizada is None:
        return None
    return RutaEstado(**actualizada)
