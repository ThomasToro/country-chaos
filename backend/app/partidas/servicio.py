# Reglas de las partidas: cuándo se puede crear, pausar, reanudar o terminar, y el ranking con caché.
# Aquí no hay SQL ni Redis directos: todo eso lo hace el repositorio.
# Errores: ValueError = se rompe una regla (el router lo convierte en 409);
#          LookupError = la partida no existe (el router lo convierte en 404).

import time

from app.partidas import repositorio
from app.partidas.esquemas import PartidaIn
from app.pais import servicio as pais_servicio
from app.contagio import servicio as contagio_servicio
from app.mutaciones import servicio as mutaciones_servicio


# Busca la partida y lanza LookupError si no existe.
def _buscar_partida(partida_id):
    partida = repositorio.obtener_partida(partida_id)
    if partida is None:
        raise LookupError(f"Partida {partida_id} no existe")
    return partida


# Crea una partida nueva si no hay otra en curso. Devuelve la partida creada.
def crear_partida(datos: PartidaIn):
    en_curso = repositorio.obtener_partida_en_curso()
    if en_curso is not None:
        raise ValueError(f"Ya hay una partida en curso (id {en_curso['id']}, {en_curso['estado']})")

    # La ciudad se valida antes de insertar, con el mapa del módulo de contagio
    ciudades = {c.nombre for c in contagio_servicio.obtener_mapa().ciudades}
    if not ciudades:
        raise ValueError("No hay ciudades en Neo4j: corre python -m scripts.cargar_mapa")
    if datos.ciudad_inicial not in ciudades:
        raise ValueError(f"La ciudad {datos.ciudad_inicial} no está en la lista de ciudades")

    jugador_id = repositorio.obtener_o_crear_jugador(datos.jugador)
    partida_id = repositorio.crear_partida_y_enfermedad(
        jugador_id, datos.ciudad_inicial, datos.nombre_enfermedad, datos.agente
    )

    # Crear la enfermedad en Neo4j (id = str(partida_id)), reiniciar el país (rutas abiertas, cura en 0)
    # y arrancar el motor en memoria.
    # Si alguno falla (por ejemplo, el árbol de mutaciones no está cargado), se borra lo insertado
    # en PostgreSQL, incluido el jugador si era nuevo, para no dejar una partida a medias; luego se relanza.
    try:
        mutaciones_servicio.crear_enfermedad(str(partida_id), datos.nombre_enfermedad, datos.agente)
        pais_servicio.reiniciar_pais()
        contagio_servicio.iniciar_partida(partida_id, datos.agente, datos.ciudad_inicial)
    except Exception as e:
        repositorio.borrar_partida_fallida(partida_id, jugador_id)
        repositorio.borrar_partida_activa()
        # AgenteNoCargado es RuntimeError (árbol de mutaciones sin cargar): no es un fallo del servidor,
        # sino una condición previa que falta. Se convierte en ValueError para que el router responda 409
        # con el mensaje de Diana, sin tocar el router. Cualquier otro error se relanza igual (500).
        if isinstance(e, mutaciones_servicio.AgenteNoCargado):
            raise ValueError(str(e)) from e
        raise

    repositorio.guardar_partida_activa(partida_id)
    return repositorio.obtener_partida(partida_id)


# Pausa la partida; solo se puede si está 'activa'.
def pausar(partida_id):
    partida = _buscar_partida(partida_id)
    if partida["estado"] != "activa":
        raise ValueError(f"Solo se puede pausar una partida activa (la {partida_id} está {partida['estado']})")

    repositorio.cambiar_estado(partida_id, "pausada")
    return repositorio.obtener_partida(partida_id)


# Reanuda la partida; solo se puede si está 'pausada'.
def reanudar(partida_id):
    partida = _buscar_partida(partida_id)
    if partida["estado"] != "pausada":
        raise ValueError(f"Solo se puede reanudar una partida pausada (la {partida_id} está {partida['estado']})")

    repositorio.cambiar_estado(partida_id, "activa")
    return repositorio.obtener_partida(partida_id)


# Termina la partida como 'ganada' o 'perdida' e invalida la caché. La llaman el endpoint y el motor.
def terminar(partida_id, resultado):
    if resultado not in ("ganada", "perdida"):
        raise ValueError(f"Resultado no válido: {resultado} (debe ser 'ganada' o 'perdida')")

    partida = _buscar_partida(partida_id)
    if partida["estado"] not in ("activa", "pausada"):
        raise ValueError(f"La partida {partida_id} ya terminó ({partida['estado']})")

    repositorio.cambiar_estado(partida_id, resultado)

    # Invalidación de la caché (sección 9): el ranking cambió y ya no hay partida en curso.
    repositorio.borrar_ranking_cache()
    repositorio.borrar_partida_activa()
    return repositorio.obtener_partida(partida_id)


# Top 10 con el patrón cache-aside: primero Redis; si no está, PostgreSQL y se guarda en Redis.
def obtener_ranking():
    inicio = time.perf_counter()

    filas = repositorio.leer_ranking_cache()
    if filas is not None:
        origen = "Redis"
    else:
        origen = "PostgreSQL"
        filas = repositorio.leer_ranking_bd()
        for posicion, fila in enumerate(filas, start=1):
            fila["posicion"] = posicion
            # Fecha como texto ISO (2026-12-08T22:13:57), igual venga de PostgreSQL o de Redis
            fila["fecha"] = fila["fecha"].isoformat()
        repositorio.guardar_ranking_cache(filas)

    ms = (time.perf_counter() - inicio) * 1000
    print(f"[ranking] desde {origen} en {ms:.2f} ms")
    return filas


# Devuelve la partida o lanza LookupError si no existe (GET /partidas/{id}).
def obtener(partida_id):
    return _buscar_partida(partida_id)


# Partida activa o pausada con cache-aside: el id sale de Redis (partida:activa); si no está, de PostgreSQL.
def obtener_en_curso():
    inicio = time.perf_counter()

    partida_id = repositorio.leer_partida_activa()
    if partida_id is not None:
        origen = "Redis"
        partida = repositorio.obtener_partida(partida_id)
        # Dato viejo: la clave apunta a una partida que ya no existe o ya terminó
        if partida is None or partida["estado"] not in ("activa", "pausada"):
            repositorio.borrar_partida_activa()
            partida = None
    else:
        origen = "PostgreSQL"
        partida = repositorio.obtener_partida_en_curso()
        if partida is not None:
            repositorio.guardar_partida_activa(partida["id"])

    ms = (time.perf_counter() - inicio) * 1000
    print(f"[en-curso] desde {origen} en {ms:.2f} ms")

    if partida is None:
        raise LookupError("No hay ninguna partida en curso")
    return partida


# La usa el motor en /contagio/avanzar-dia para no avanzar partidas pausadas.
# True solo si la partida existe y está 'activa'; en cualquier otro caso False, sin excepciones.
def esta_activa(partida_id):
    partida = repositorio.obtener_partida(partida_id)
    return partida is not None and partida["estado"] == "activa"


# La llama el motor (Thomas) al cerrar cada día: guarda el historial por ciudad y el de la partida.
def guardar_dia(partida_id, dia, ciudades, puntos_ganados, puntos_disponibles, cura_pct):
    repositorio.guardar_historial_ciudades(partida_id, dia, ciudades)
    repositorio.guardar_historial_partida(partida_id, dia, puntos_ganados, puntos_disponibles, cura_pct)


# Al arrancar uvicorn: las partidas sin terminar pasan a 'perdida', porque su estado en memoria se perdió.
def al_arrancar_servidor():
    marcadas = repositorio.marcar_en_curso_como_perdidas()
    repositorio.borrar_partida_activa()
    if marcadas is None:
        # El servidor arranca igual; crear partidas fallará hasta que existan las tablas
        print("[partidas] AVISO: faltan las tablas de PostgreSQL. Corre python -m scripts.crear_tablas desde backend/")
        return
    print(f"[partidas] {marcadas} partida(s) sin terminar marcadas como 'perdida' al arrancar")
