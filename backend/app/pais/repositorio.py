# Consultas a Neo4j (:RUTA), PostgreSQL (decisiones_pais, historial_pais_dia)
# e invalidación de caché en Redis para el módulo país.
# Las tablas y claves siguen las secciones 5.9 y 9 de CONTRATO.md.

from app.comun import conexiones

BD = "neo4j"
CLAVES_CACHE_MAPA = ("mapa:rutas:activas", "mapa:completo")
_conexion_pg_inicializada: int | None = None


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


# ---------------------------------------------------------------------------
# PostgreSQL — decisiones_pais e historial_pais_dia (sección 5.9 CONTRATO.md)
# Nota: cuando Rol 4 cree la tabla `partidas(id)`, se añade la FK con
# ALTER TABLE ... ADD CONSTRAINT ... FOREIGN KEY (partida_id) REFERENCES partidas(id).
# ---------------------------------------------------------------------------


def asegurar_tablas_postgres() -> None:
    """Crea de forma idempotente las tablas del módulo país si aún no existen."""
    global _conexion_pg_inicializada

    conn = conexiones.conexion_pg
    if conn is None:
        raise RuntimeError("Conexión a PostgreSQL no inicializada")

    if _conexion_pg_inicializada == id(conn):
        return

    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS decisiones_pais (
                id SERIAL PRIMARY KEY,
                partida_id INT NOT NULL,
                dia INT NOT NULL,
                tipo_medida VARCHAR(40) NOT NULL,
                objetivo VARCHAR(120) NOT NULL,
                motivo TEXT NOT NULL,
                noticia TEXT NOT NULL,
                creado_en TIMESTAMP NOT NULL DEFAULT NOW()
            )
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_decisiones_pais_partida_dia
            ON decisiones_pais (partida_id, dia DESC, id DESC)
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS historial_pais_dia (
                partida_id INT NOT NULL,
                dia INT NOT NULL,
                detectada BOOLEAN NOT NULL,
                nivel_alerta VARCHAR(30) NOT NULL,
                cura_pct NUMERIC(5,2) NOT NULL,
                presion_social NUMERIC(5,2) NOT NULL,
                PRIMARY KEY (partida_id, dia)
            )
            """
        )

    _conexion_pg_inicializada = id(conn)


def guardar_decisiones(partida_id: int, decisiones: list[dict]) -> int:
    """Inserta en decisiones_pais todas las decisiones generadas en el día."""
    if not decisiones:
        return 0

    asegurar_tablas_postgres()
    filas = [
        (
            partida_id,
            d["dia"],
            d["tipo_medida"],
            str(d["objetivo"])[:120],
            d["motivo"],
            d["noticia"],
        )
        for d in decisiones
    ]
    with conexiones.conexion_pg.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO decisiones_pais (
                partida_id, dia, tipo_medida, objetivo, motivo, noticia
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            filas,
        )
    return len(filas)


def guardar_historial_dia(
    partida_id: int,
    dia: int,
    detectada: bool,
    nivel_alerta: str,
    cura_pct: float,
    presion_social: float,
) -> None:
    """Guarda o actualiza (ON CONFLICT) el resumen diario del país en historial_pais_dia."""
    asegurar_tablas_postgres()
    with conexiones.conexion_pg.cursor() as cur:
        cur.execute(
            """
            INSERT INTO historial_pais_dia (
                partida_id, dia, detectada, nivel_alerta, cura_pct, presion_social
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (partida_id, dia) DO UPDATE SET
                detectada = EXCLUDED.detectada,
                nivel_alerta = EXCLUDED.nivel_alerta,
                cura_pct = EXCLUDED.cura_pct,
                presion_social = EXCLUDED.presion_social
            """,
            (partida_id, dia, detectada, nivel_alerta, cura_pct, presion_social),
        )


def obtener_decisiones(partida_id: int, limit: int = 50) -> list[dict]:
    """Devuelve las decisiones de una partida ordenadas de más reciente a más antigua."""
    asegurar_tablas_postgres()
    with conexiones.conexion_pg.cursor() as cur:
        cur.execute(
            """
            SELECT tipo_medida, objetivo, dia, motivo, noticia
            FROM decisiones_pais
            WHERE partida_id = %s
            ORDER BY dia DESC, id DESC
            LIMIT %s
            """,
            (partida_id, limit),
        )
        filas = cur.fetchall()

    return [
        {
            "tipo_medida": fila[0],
            "objetivo": fila[1],
            "dia": int(fila[2]),
            "motivo": fila[3],
            "noticia": fila[4],
        }
        for fila in filas
    ]


def obtener_historial_cura(partida_id: int) -> list[dict]:
    """Devuelve la serie temporal por día (ordenada ASC) de cura, alerta y presión social."""
    asegurar_tablas_postgres()
    with conexiones.conexion_pg.cursor() as cur:
        cur.execute(
            """
            SELECT dia, cura_pct, nivel_alerta, presion_social
            FROM historial_pais_dia
            WHERE partida_id = %s
            ORDER BY dia ASC
            """,
            (partida_id,),
        )
        filas = cur.fetchall()

    return [
        {
            "dia": int(fila[0]),
            "cura_pct": float(fila[1]),
            "nivel_alerta": fila[2],
            "presion_social": float(fila[3]),
        }
        for fila in filas
    ]
