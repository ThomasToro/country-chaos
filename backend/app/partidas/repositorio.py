# Consultas de partidas: SQL plano en PostgreSQL y caché en Redis (CONTRATO.md, secciones 6 y 9).
# Aquí no hay reglas del juego: solo leer y escribir en las bases.

import json

import psycopg
from psycopg.rows import dict_row

from app.comun import conexiones


# Claves de Redis (sección 9 del CONTRATO.md)
CLAVE_RANKING = "ranking:top10"
CLAVE_PARTIDA_ACTIVA = "partida:activa"
SEGUNDOS_RANKING = 60

# Columnas que devuelve una partida completa (partidas + jugadores + enfermedades)
SELECT_PARTIDA = """
    SELECT p.id, j.nombre AS jugador, e.nombre AS nombre_enfermedad, e.agente,
           p.ciudad_inicial, p.estado, p.dia_actual, p.creado_en, p.terminada_en
    FROM partidas p
    JOIN jugadores j ON j.id = p.jugador_id
    JOIN enfermedades e ON e.partida_id = p.id
"""


# ---------------------------------------------------------------------------
# PostgreSQL
# ---------------------------------------------------------------------------

# Busca el jugador por nombre y, si no existe, lo crea. Devuelve su id.
def obtener_o_crear_jugador(nombre):
    with conexiones.conexion_pg.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id FROM jugadores WHERE nombre = %s", (nombre,))
        fila = cur.fetchone()
        if fila is not None:
            return fila["id"]

        cur.execute("INSERT INTO jugadores (nombre) VALUES (%s) RETURNING id", (nombre,))
        return cur.fetchone()["id"]


# Crea la partida y su enfermedad juntas. Devuelve el id de la partida.
def crear_partida_y_enfermedad(jugador_id, ciudad_inicial, nombre_enfermedad, agente):
    # Atomicidad (la "A" de ACID): los dos INSERT se guardan juntos o ninguno.
    # Si el segundo falla, PostgreSQL deshace el primero y no queda una partida sin enfermedad.
    with conexiones.conexion_pg.transaction():
        with conexiones.conexion_pg.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "INSERT INTO partidas (jugador_id, estado, ciudad_inicial) "
                "VALUES (%s, 'activa', %s) RETURNING id",
                (jugador_id, ciudad_inicial),
            )
            partida_id = cur.fetchone()["id"]

            cur.execute(
                "INSERT INTO enfermedades (partida_id, nombre, agente) VALUES (%s, %s, %s)",
                (partida_id, nombre_enfermedad, agente),
            )
    return partida_id


# Devuelve la partida con su jugador y su enfermedad, o None si no existe.
def obtener_partida(partida_id):
    with conexiones.conexion_pg.cursor(row_factory=dict_row) as cur:
        cur.execute(SELECT_PARTIDA + " WHERE p.id = %s", (partida_id,))
        return cur.fetchone()


# Devuelve la partida que está 'activa' o 'pausada', o None si no hay ninguna.
def obtener_partida_en_curso():
    with conexiones.conexion_pg.cursor(row_factory=dict_row) as cur:
        cur.execute(SELECT_PARTIDA + " WHERE p.estado IN ('activa', 'pausada')")
        return cur.fetchone()


# Cambia el estado; si la partida termina ('ganada' o 'perdida') guarda también la fecha de fin.
def cambiar_estado(partida_id, estado):
    with conexiones.conexion_pg.cursor() as cur:
        if estado in ("ganada", "perdida"):
            cur.execute(
                "UPDATE partidas SET estado = %s, terminada_en = now() WHERE id = %s",
                (estado, partida_id),
            )
        else:
            cur.execute("UPDATE partidas SET estado = %s WHERE id = %s", (estado, partida_id))


# Al arrancar el servidor: las partidas sin terminar pasan a 'perdida' (su estado en memoria se perdió).
# Devuelve None si la tabla partidas todavía no existe (base recién creada, sin scripts.crear_tablas).
def marcar_en_curso_como_perdidas():
    try:
        with conexiones.conexion_pg.cursor() as cur:
            cur.execute(
                "UPDATE partidas SET estado = 'perdida', terminada_en = now() "
                "WHERE estado IN ('activa', 'pausada')"
            )
            return cur.rowcount
    except psycopg.errors.UndefinedTable:
        return None


# Deshace una partida que no pudo arrancar: borra sus filas y el jugador si no tiene otras partidas.
# Todo en una transacción: se borra completo o no se borra nada.
def borrar_partida_fallida(partida_id, jugador_id):
    with conexiones.conexion_pg.transaction():
        with conexiones.conexion_pg.cursor() as cur:
            for tabla in ("historial_ciudad_dia", "historial_partida_dia", "decisiones_pais",
                          "historial_pais_dia", "enfermedades"):
                cur.execute(f"DELETE FROM {tabla} WHERE partida_id = %s", (partida_id,))
            cur.execute("DELETE FROM partidas WHERE id = %s", (partida_id,))
            cur.execute(
                "DELETE FROM jugadores WHERE id = %s "
                "AND NOT EXISTS (SELECT 1 FROM partidas WHERE jugador_id = %s)",
                (jugador_id, jugador_id),
            )


# Guarda sanos, infectados y muertos de cada ciudad en un día (si el día ya existe, lo reemplaza).
# ciudades es la lista que manda el motor: [{nombre, sanos, infectados, muertos}]; nombre va a la columna ciudad.
def guardar_historial_ciudades(partida_id, dia, ciudades):
    filas = [
        (partida_id, dia, c["nombre"], c["sanos"], c["infectados"], c["muertos"])
        for c in ciudades
    ]
    with conexiones.conexion_pg.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO historial_ciudad_dia (partida_id, dia, ciudad, sanos, infectados, muertos)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (partida_id, dia, ciudad) DO UPDATE
            SET sanos = EXCLUDED.sanos, infectados = EXCLUDED.infectados, muertos = EXCLUDED.muertos
            """,
            filas,
        )


# Guarda puntos y cura del día y actualiza partidas.dia_actual, las dos cosas juntas.
def guardar_historial_partida(partida_id, dia, puntos_ganados, puntos_disponibles, cura_pct):
    with conexiones.conexion_pg.transaction():
        with conexiones.conexion_pg.cursor() as cur:
            cur.execute(
                """
                INSERT INTO historial_partida_dia (partida_id, dia, puntos_ganados, puntos_disponibles, cura_pct)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (partida_id, dia) DO UPDATE
                SET puntos_ganados = EXCLUDED.puntos_ganados,
                    puntos_disponibles = EXCLUDED.puntos_disponibles,
                    cura_pct = EXCLUDED.cura_pct
                """,
                (partida_id, dia, puntos_ganados, puntos_disponibles, cura_pct),
            )
            cur.execute("UPDATE partidas SET dia_actual = %s WHERE id = %s", (dia, partida_id))


# Top 10: solo partidas 'ganada', menos días primero; si empatan, la que terminó antes.
def leer_ranking_bd():
    with conexiones.conexion_pg.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT j.nombre AS jugador, e.nombre AS nombre_enfermedad, e.agente,
                   p.dia_actual AS dias, p.terminada_en AS fecha
            FROM partidas p
            JOIN jugadores j ON j.id = p.jugador_id
            JOIN enfermedades e ON e.partida_id = p.id
            WHERE p.estado = 'ganada'
            ORDER BY p.dia_actual ASC, p.terminada_en ASC
            LIMIT 10
            """
        )
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Redis
# ---------------------------------------------------------------------------

# Devuelve el ranking guardado en Redis, o None si no está (o ya expiró).
def leer_ranking_cache():
    texto = conexiones.cliente_redis.get(CLAVE_RANKING)
    if texto is None:
        return None
    return json.loads(texto)


# Guarda el ranking en Redis por 60 segundos (ex=60 equivale a SET + EXPIRE).
def guardar_ranking_cache(filas):
    # default=str convierte las fechas a texto, porque JSON no tiene tipo fecha
    conexiones.cliente_redis.set(CLAVE_RANKING, json.dumps(filas, default=str), ex=SEGUNDOS_RANKING)


# Borra el ranking de Redis (cuando termina una partida).
def borrar_ranking_cache():
    conexiones.cliente_redis.delete(CLAVE_RANKING)


# Guarda el id de la partida en curso, sin expiración.
def guardar_partida_activa(partida_id):
    conexiones.cliente_redis.set(CLAVE_PARTIDA_ACTIVA, partida_id)


# Devuelve el id de la partida en curso, o None si no hay.
def leer_partida_activa():
    texto = conexiones.cliente_redis.get(CLAVE_PARTIDA_ACTIVA)
    if texto is None:
        return None
    return int(texto)


# Borra el id de la partida en curso (cuando termina o al arrancar el servidor).
def borrar_partida_activa():
    conexiones.cliente_redis.delete(CLAVE_PARTIDA_ACTIVA)
