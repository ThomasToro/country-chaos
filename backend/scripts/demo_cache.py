# Demostración de la caché del ranking para la presentación.
# Se corre desde backend/ con:
#   python -m scripts.demo_cache          -> 30 partidas
#   python -m scripts.demo_cache 20000    -> 20.000 partidas
# Crea datos de prueba (jugadores demo_*), mide PostgreSQL contra Redis, muestra TTL e invalidación
# y al final borra todo lo que creó, aunque algo falle en medio.

import sys
import time

from app.comun import conexiones
from app.partidas import repositorio, servicio

REPETICIONES = 50


def demo(cantidad):
    conexiones.abrir_conexiones()

    # 0. No tocar una partida real: si hay una en curso, la demo no corre (y no limpia nada)
    if repositorio.obtener_partida_en_curso() is not None:
        print("Hay una partida en curso; termínala antes de correr la demo.")
        conexiones.cerrar_conexiones()
        return

    try:
        # 1. Datos de prueba: N partidas ganadas con días, ciudades y agentes variados.
        #    SOLO la demo inserta así, con generate_series de PostgreSQL (3 INSERT masivos en vez de
        #    miles de llamadas al repositorio), por velocidad. El juego real usa el repositorio.
        #    En el SQL, %% es el operador módulo de PostgreSQL escrito así para que psycopg no lo confunda con %s.
        inicio = time.perf_counter()
        with conexiones.conexion_pg.transaction():
            with conexiones.conexion_pg.cursor() as cur:
                cur.execute(
                    "INSERT INTO jugadores (nombre) SELECT 'demo_' || n FROM generate_series(1, %s) AS n",
                    (cantidad,),
                )
                cur.execute(
                    """
                    INSERT INTO partidas (jugador_id, estado, dia_actual, ciudad_inicial, terminada_en)
                    SELECT j.id, 'ganada',
                           20 + (n * 7) %% 60,                                    -- entre 20 y 79 días
                           (ARRAY['Bogotá','Medellín','Cali','Quibdó','Leticia','Pasto'])[1 + n %% 6],
                           now() - n * interval '1 minute'                       -- fechas distintas para desempatar
                    FROM generate_series(1, %s) AS n
                    JOIN jugadores j ON j.nombre = 'demo_' || n
                    """,
                    (cantidad,),
                )
                cur.execute(
                    """
                    INSERT INTO enfermedades (partida_id, nombre, agente)
                    SELECT p.id, 'Enfermedad ' || n,
                           (ARRAY['virus','bacteria','hongo','parasito'])[1 + n %% 4]
                    FROM generate_series(1, %s) AS n
                    JOIN jugadores j ON j.nombre = 'demo_' || n
                    JOIN partidas p ON p.jugador_id = j.id
                    """,
                    (cantidad,),
                )
        # Tras una carga masiva se actualizan las estadísticas; sin esto la primera consulta
        # puede elegir un mal plan y tardar segundos, lo que falsearía la comparación.
        with conexiones.conexion_pg.cursor() as cur:
            cur.execute("ANALYZE jugadores, partidas, enfermedades")
        segundos = time.perf_counter() - inicio
        print(f"1. Creadas {cantidad} partidas 'ganada' de prueba (jugadores demo_1 ... demo_{cantidad}) en {segundos:.2f} s\n")

        # 2. Medir PostgreSQL: la consulta del ranking (JOIN + ORDER BY + LIMIT) 50 veces
        tiempos_pg = []
        for _ in range(REPETICIONES):
            inicio = time.perf_counter()
            filas = repositorio.leer_ranking_bd()
            tiempos_pg.append((time.perf_counter() - inicio) * 1000)

        # 3. Medir Redis: se llena la caché una vez y se lee 50 veces
        repositorio.guardar_ranking_cache(filas)
        tiempos_redis = []
        for _ in range(REPETICIONES):
            inicio = time.perf_counter()
            repositorio.leer_ranking_cache()
            tiempos_redis.append((time.perf_counter() - inicio) * 1000)

        promedio_pg = sum(tiempos_pg) / REPETICIONES
        promedio_redis = sum(tiempos_redis) / REPETICIONES
        print(f"2. Lectura del ranking top 10, {REPETICIONES} veces cada una (ms)")
        print(f"   {'Origen':<12}{'Promedio':>10}{'Mínimo':>10}{'Máximo':>10}")
        print(f"   {'PostgreSQL':<12}{promedio_pg:>10.3f}{min(tiempos_pg):>10.3f}{max(tiempos_pg):>10.3f}")
        print(f"   {'Redis':<12}{promedio_redis:>10.3f}{min(tiempos_redis):>10.3f}{max(tiempos_redis):>10.3f}")
        print(f"   Redis fue {promedio_pg / promedio_redis:.1f} veces más rápido en promedio")
        print(f"   Total de partidas en la prueba: {cantidad}\n")

        # 4. TTL: la clave expira sola a los 60 s (SET con ex=60)
        repositorio.guardar_ranking_cache(filas)
        ttl = conexiones.cliente_redis.ttl(repositorio.CLAVE_RANKING)
        print(f"3. TTL de {repositorio.CLAVE_RANKING} justo después de guardarlo: {ttl} s\n")

        # 5. Invalidación: terminar una partida borra la caché del ranking
        print("4. Invalidación")
        jugador_id = repositorio.obtener_o_crear_jugador("demo_en_curso")
        partida_id = repositorio.crear_partida_y_enfermedad(jugador_id, "Bogotá", "Demo en curso", "virus")
        repositorio.guardar_partida_activa(partida_id)
        print(f"   ¿Existe {repositorio.CLAVE_RANKING} antes de terminar?   {bool(conexiones.cliente_redis.exists(repositorio.CLAVE_RANKING))}")
        servicio.terminar(partida_id, "ganada")
        print(f"   ¿Existe {repositorio.CLAVE_RANKING} después de terminar? {bool(conexiones.cliente_redis.exists(repositorio.CLAVE_RANKING))}")
        print("   Siguiente lectura del ranking:")
        servicio.obtener_ranking()  # imprime "desde PostgreSQL" y vuelve a llenar la caché
        servicio.obtener_ranking()  # ahora imprime "desde Redis"
        print(f"\n   Resumen: {cantidad} partidas de prueba; PostgreSQL {promedio_pg:.3f} ms vs Redis "
              f"{promedio_redis:.3f} ms en promedio ({promedio_pg / promedio_redis:.1f}x)")

    finally:
        # 6. Limpieza: borrar todo lo de los jugadores demo_* (en orden por las FK) y las claves de Redis
        with conexiones.conexion_pg.cursor() as cur:
            cur.execute(
                "SELECT p.id FROM partidas p JOIN jugadores j ON j.id = p.jugador_id "
                "WHERE j.nombre LIKE 'demo\\_%'"
            )
            ids = [fila[0] for fila in cur.fetchall()]
            for tabla in ("decisiones_pais", "historial_pais_dia", "historial_partida_dia",
                          "historial_ciudad_dia", "enfermedades"):
                cur.execute(f"DELETE FROM {tabla} WHERE partida_id = ANY(%s)", (ids,))
            cur.execute("DELETE FROM partidas WHERE id = ANY(%s)", (ids,))
            cur.execute("DELETE FROM jugadores WHERE nombre LIKE 'demo\\_%'")
            print(f"\n5. Limpieza: borradas {len(ids)} partidas de prueba y sus jugadores demo_*")
        repositorio.borrar_ranking_cache()
        repositorio.borrar_partida_activa()
        conexiones.cerrar_conexiones()


if __name__ == "__main__":
    # Cantidad de partidas: primer argumento opcional, 30 si no se pasa
    demo(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
