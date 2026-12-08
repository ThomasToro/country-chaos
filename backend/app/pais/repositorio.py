# Consultas a Neo4j (:RUTA) e invalidación de caché en Redis para el módulo país.
# Las claves de Redis se mantienen sincronizadas con la sección 9 de CONTRATO.md.

from app.comun import conexiones

BD = "neo4j"
CLAVES_CACHE_MAPA = ("mapa:rutas:activas", "mapa:completo")


def _correr(consulta: str, **parametros):
    records, _, _ = conexiones.driver_neo4j.execute_query(
        consulta,
        database_=BD,
        **parametros,
    )
    return records


def invalidar_cache_rutas() -> int:
    """Elimina de Redis las claves del mapa/rutas tras cualquier cambio en Neo4j."""
    if conexiones.cliente_redis is None:
        return 0
    return int(conexiones.cliente_redis.delete(*CLAVES_CACHE_MAPA))


def obtener_rutas(origen: str | None = None, tipo: str | None = None) -> list[dict]:
    """Lista las rutas dirigidas en Neo4j, con filtro opcional por ciudad origen y tipo."""
    records = _correr(
        """
        MATCH (a:Ciudad)-[r:RUTA]->(b:Ciudad)
        WHERE ($origen IS NULL OR a.nombre = $origen)
          AND ($tipo IS NULL OR r.tipo = $tipo)
        RETURN a.nombre AS origen,
               b.nombre AS destino,
               r.tipo AS tipo,
               r.flujo_base AS flujo_base,
               r.flujo_actual AS flujo_actual,
               r.estado AS estado
        ORDER BY origen, destino, tipo
        """,
        origen=origen,
        tipo=tipo,
    )
    return [r.data() for r in records]


def contar_rutas_por_estado() -> dict[str, int]:
    """Devuelve el conteo total de rutas y cuántas hay en cada estado."""
    records = _correr(
        """
        MATCH ()-[r:RUTA]->()
        RETURN r.estado AS estado, count(r) AS n
        """
    )
    conteo = {"abierta": 0, "restringida": 0, "casi_cerrada": 0}
    total = 0
    for r in records:
        estado = r["estado"]
        cantidad = int(r["n"])
        total += cantidad
        if estado in conteo:
            conteo[estado] = cantidad
    conteo["total"] = total
    return conteo


def actualizar_ruta(
    origen: str,
    destino: str,
    tipo: str,
    estado: str,
    flujo_actual: int,
) -> dict | None:
    """Actualiza estado y flujo_actual de una ruta dirigida e invalida Redis."""
    records = _correr(
        """
        MATCH (a:Ciudad {nombre: $origen})-[r:RUTA {tipo: $tipo}]->(b:Ciudad {nombre: $destino})
        SET r.estado = $estado,
            r.flujo_actual = $flujo_actual
        RETURN a.nombre AS origen,
               b.nombre AS destino,
               r.tipo AS tipo,
               r.flujo_base AS flujo_base,
               r.flujo_actual AS flujo_actual,
               r.estado AS estado
        """,
        origen=origen,
        destino=destino,
        tipo=tipo,
        estado=estado,
        flujo_actual=flujo_actual,
    )
    if not records:
        return None
    invalidar_cache_rutas()
    return records[0].data()


def actualizar_rutas_lote(cambios: list[dict]) -> int:
    """Actualiza múltiples rutas en una sola consulta Cypher e invalida Redis.

    Cada elemento de `cambios` debe tener: origen, destino, tipo, estado, flujo_actual.
    """
    if not cambios:
        return 0

    records = _correr(
        """
        UNWIND $cambios AS c
        MATCH (a:Ciudad {nombre: c.origen})-[r:RUTA {tipo: c.tipo}]->(b:Ciudad {nombre: c.destino})
        SET r.estado = c.estado,
            r.flujo_actual = c.flujo_actual
        RETURN count(r) AS actualizadas
        """,
        cambios=cambios,
    )
    actualizadas = int(records[0]["actualizadas"]) if records else 0
    if actualizadas > 0:
        invalidar_cache_rutas()
    return actualizadas


def restaurar_todas_las_rutas() -> int:
    """Restaura todas las rutas de Neo4j a abierta con flujo_actual = flujo_base e invalida Redis."""
    records = _correr(
        """
        MATCH ()-[r:RUTA]->()
        SET r.estado = "abierta",
            r.flujo_actual = r.flujo_base
        RETURN count(r) AS total
        """
    )
    restauradas = int(records[0]["total"]) if records else 0
    invalidar_cache_rutas()
    return restauradas
