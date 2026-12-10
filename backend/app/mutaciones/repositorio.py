# Consultas Cypher del árbol de mutaciones: nodos Mutacion, Atributo y TipoAgente y sus relaciones
# Todo va con MERGE para poder cargar el árbol varias veces sin duplicar nada

import json
import redis
from app.comun import conexiones

BD = "neo4j"


def _correr(consulta, **parametros):
    records, _, _ = conexiones.driver_neo4j.execute_query(
        consulta, database_=BD, **parametros
    )
    return records


def crear_restricciones():
    consultas = [
        "CREATE CONSTRAINT mutacion_codigo IF NOT EXISTS FOR (m:Mutacion) REQUIRE m.codigo IS UNIQUE",
        "CREATE CONSTRAINT atributo_nombre IF NOT EXISTS FOR (a:Atributo) REQUIRE a.nombre IS UNIQUE",
        "CREATE CONSTRAINT tipoagente_nombre IF NOT EXISTS FOR (t:TipoAgente) REQUIRE t.nombre IS UNIQUE",
        "CREATE CONSTRAINT enfermedad_id IF NOT EXISTS FOR (e:Enfermedad) REQUIRE e.id IS UNIQUE",
    ]
    for consulta in consultas:
        _correr(consulta)


def cargar_arbol(datos):
    _correr(
        "UNWIND $nombres AS n MERGE (:Atributo {nombre: n})",
        nombres=datos["atributos"],
    )

    _correr(
        "UNWIND $nombres AS n MERGE (:TipoAgente {nombre: n})",
        nombres=datos["agentes"],
    )

    _correr(
        """
        UNWIND $filas AS r
        MERGE (m:Mutacion {codigo: r.codigo})
        SET m.nombre = r.nombre, m.tipo = r.tipo, m.costo_base = r.costo_base
        """,
        filas=datos["mutaciones"],
    )

    _correr(
        """
        UNWIND $filas AS r
        MATCH (m:Mutacion {codigo: r.codigo}), (q:Mutacion {codigo: r.requiere})
        MERGE (m)-[:REQUIERE]->(q)
        """,
        filas=datos["requiere"],
    )

    _correr(
        """
        UNWIND $filas AS r
        MATCH (m:Mutacion {codigo: r.codigo}), (t:TipoAgente {nombre: r.agente})
        MERGE (m)-[:APLICA_A]->(t)
        """,
        filas=datos["aplica_a"],
    )

    _correr(
        """
        UNWIND $filas AS f
        MATCH (t:TipoAgente {nombre: f.nombre})
        SET t += f.atributos
        """,
        filas=datos["agentes_base"],
    )

    _correr(
        """
        UNWIND $filas AS r
        MATCH (m:Mutacion {codigo: r.codigo}), (a:Atributo {nombre: r.atributo})
        MERGE (m)-[x:MODIFICA]->(a)
        SET x.delta = r.delta
        """,
        filas=datos["modifica"],
    )

    # una sola vez por pareja, sin dirección
    _correr(
        """
        UNWIND $filas AS r
        MATCH (a:Mutacion {codigo: r.a}), (b:Mutacion {codigo: r.b})
        MERGE (a)-[:INCOMPATIBLE_CON]-(b)
        """,
        filas=datos["incompatibles"],
    )


def contar_arbol():
    consultas = {
        "Mutacion": "MATCH (m:Mutacion) RETURN count(m) AS n",
        "REQUIERE": "MATCH (:Mutacion)-[r:REQUIERE]->(:Mutacion) RETURN count(r) AS n",
        "APLICA_A": "MATCH (:Mutacion)-[r:APLICA_A]->(:TipoAgente) RETURN count(r) AS n",
        "MODIFICA": "MATCH (:Mutacion)-[r:MODIFICA]->(:Atributo) RETURN count(r) AS n",
        "INCOMPATIBLE_CON": "MATCH (:Mutacion)-[r:INCOMPATIBLE_CON]->(:Mutacion) RETURN count(r) AS n",
    }
    return {nombre: _correr(c)[0]["n"] for nombre, c in consultas.items()}


def contar_por_agente():
    records = _correr(
        """
        MATCH (m:Mutacion)-[:APLICA_A]->(t:TipoAgente)
        RETURN t.nombre AS agente, m.tipo AS tipo, count(*) AS n
        """
    )
    return [{"agente": r["agente"], "tipo": r["tipo"], "n": r["n"]} for r in records]


def obtener_arbol(agente=None):
    records = _correr(
        """
        MATCH (m:Mutacion)
        WHERE $agente IS NULL OR (m)-[:APLICA_A]->(:TipoAgente {nombre: $agente})
        RETURN m.codigo AS codigo,
               m.nombre AS nombre,
               m.tipo AS tipo,
               m.costo_base AS costo_base,
               [(m)-[:REQUIERE]->(q:Mutacion) | q.codigo] AS requiere,
               [(m)-[:APLICA_A]->(t:TipoAgente) | t.nombre] AS agentes,
               [(m)-[x:MODIFICA]->(a:Atributo) | {atributo: a.nombre, variacion: x.delta}] AS efectos,
               [(m)-[:INCOMPATIBLE_CON]-(i:Mutacion) | i.codigo] AS incompatible_con
        ORDER BY m.codigo
        """,
        agente=agente,
    )
    return [r.data() for r in records]

def obtener_enfermedad(enfermedad_id):
    records = _correr(
        """
        MATCH (e:Enfermedad {id: $enfermedad_id})-[:ES_DE_TIPO]->(t:TipoAgente)
        RETURN e.id AS id, e.nombre AS nombre, coalesce(e.puntos, 0) AS puntos,
               t.nombre AS agente, properties(t) AS base
        """,
        enfermedad_id=enfermedad_id,
    )
    return records[0].data() if records else None


def obtener_adquiridas(enfermedad_id):
    records = _correr(
        """
        MATCH (:Enfermedad {id: $enfermedad_id})-[q:ADQUIRIO]->(m:Mutacion)
        RETURN m.codigo AS codigo, m.nombre AS nombre, q.dia AS dia, q.costo_pagado AS costo_pagado,
               [(m)-[x:MODIFICA]->(a:Atributo) | {atributo: a.nombre, variacion: x.delta}] AS efectos
        ORDER BY q.dia, m.codigo
        """,
        enfermedad_id=enfermedad_id,
    )
    return [r.data() for r in records]


TTL_DISPONIBLES = 300

def _clave_disponibles(enfermedad_id):
    return f"mutaciones:disponibles:{enfermedad_id}"


def obtener_disponibles(enfermedad_id):
    # Primero Redis; si no está, Neo4j y se guarda en Redis. Si Redis falla, se sigue con Neo4j.
    clave = _clave_disponibles(enfermedad_id)
    try:
        en_cache = conexiones.cliente_redis.get(clave)
    except redis.RedisError:
        en_cache = None
    if en_cache is not None:
        return json.loads(en_cache)

    records = _correr(
        """
        MATCH (e:Enfermedad {id: $enfermedad_id})-[:ES_DE_TIPO]->(:TipoAgente)<-[:APLICA_A]-(m:Mutacion)
        WHERE NOT (e)-[:ADQUIRIO]->(m)
          AND NOT EXISTS { MATCH (m)-[:REQUIERE]->(r:Mutacion) WHERE NOT (e)-[:ADQUIRIO]->(r) }
          AND NOT EXISTS { MATCH (m)-[:INCOMPATIBLE_CON]-(inc:Mutacion) WHERE (e)-[:ADQUIRIO]->(inc) }
        RETURN m.codigo AS codigo, m.nombre AS nombre, m.tipo AS tipo, m.costo_base AS costo_base,
               [(m)-[x:MODIFICA]->(a:Atributo) | {atributo: a.nombre, variacion: x.delta}] AS efectos
        ORDER BY m.codigo
        """,
        enfermedad_id=enfermedad_id,
    )
    disponibles = [r.data() for r in records]

    try:
        conexiones.cliente_redis.setex(clave, TTL_DISPONIBLES, json.dumps(disponibles))
    except redis.RedisError:
        pass
    return disponibles


def registrar_compra(enfermedad_id, codigo, dia, costo):
    # ON CREATE evita cobrar dos veces si la compra se repite
    records = _correr(
        """
        MATCH (e:Enfermedad {id: $enfermedad_id}), (m:Mutacion {codigo: $codigo})
        MERGE (e)-[q:ADQUIRIO]->(m)
          ON CREATE SET q.dia = $dia, q.costo_pagado = $costo, e.puntos = e.puntos - $costo
        RETURN e.puntos AS puntos
        """,
        enfermedad_id=enfermedad_id, codigo=codigo, dia=dia, costo=costo,
    )
    invalidar_disponibles(enfermedad_id)
    return records[0]["puntos"]

#PostgreSQL: enfermedades

def existe_agente(agente):
    records = _correr(
        "MATCH (t:TipoAgente {nombre: $agente}) RETURN count(t) AS n",
        agente=agente,
    )
    return records[0]["n"] > 0


def crear_enfermedad(enfermedad_id, nombre, agente):

    _correr(
        """
        MATCH (t:TipoAgente {nombre: $agente})
        OPTIONAL MATCH (vieja:Enfermedad {id: $enfermedad_id})
        DETACH DELETE vieja
        WITH t
        CREATE (e:Enfermedad {id: $enfermedad_id, nombre: $nombre, puntos: 0, puntos_por_muertes: 0})-[:ES_DE_TIPO]->(t)
        """,
        enfermedad_id=enfermedad_id, nombre=nombre, agente=agente,
    )

def obtener_contadores_puntos(enfermedad_id):
    records = _correr(
        """
        MATCH (e:Enfermedad {id: $enfermedad_id})
        RETURN coalesce(e.puntos, 0) AS puntos, coalesce(e.puntos_por_muertes, 0) AS puntos_por_muertes
        """,
        enfermedad_id=enfermedad_id,
    )
    return records[0].data() if records else None


def sumar_puntos(enfermedad_id, ganados, por_muertes):
    records = _correr(
        """
        MATCH (e:Enfermedad {id: $enfermedad_id})
        SET e.puntos = coalesce(e.puntos, 0) + $ganados,
            e.puntos_por_muertes = coalesce(e.puntos_por_muertes, 0) + $por_muertes
        RETURN e.puntos AS puntos
        """,
        enfermedad_id=enfermedad_id, ganados=ganados, por_muertes=por_muertes,
    )
    return records[0]["puntos"]


def invalidar_disponibles(enfermedad_id):
    try:
        conexiones.cliente_redis.delete(_clave_disponibles(enfermedad_id))
    except redis.RedisError:
        pass


def invalidar_todos_los_disponibles():
    # al recargar el árbol cambian costos y efectos: se borra la caché de todas las enfermedades
    try:
        for clave in conexiones.cliente_redis.scan_iter(match="mutaciones:disponibles:*"):
            conexiones.cliente_redis.delete(clave)
    except redis.RedisError:
        pass


def obtener_evolucion(enfermedad_id):
    # Mutaciones adquiridas con su día y sus requisitos: el camino evolutivo de la enfermedad
    records = _correr(
        """
        MATCH (:Enfermedad {id: $enfermedad_id})-[q:ADQUIRIO]->(m:Mutacion)
        RETURN m.codigo AS codigo, m.nombre AS nombre, m.tipo AS tipo, q.dia AS dia, q.costo_pagado AS costo_pagado,
               [(m)-[:REQUIERE]->(r:Mutacion) | r.codigo] AS requiere
        ORDER BY q.dia, m.codigo
        """,
        enfermedad_id=enfermedad_id,
    )
    return [r.data() for r in records]


def obtener_historial_puntos(enfermedad_id):
    if not enfermedad_id.isdigit():
        return []
    filas = conexiones.conexion_pg.execute(
        """
        SELECT dia, puntos_ganados, puntos_disponibles
        FROM historial_partida_dia
        WHERE partida_id = %s
        ORDER BY dia
        """,
        (int(enfermedad_id),),
    ).fetchall()
    return [{"dia": d, "puntos_ganados": g, "puntos_disponibles": s} for d, g, s in filas]
