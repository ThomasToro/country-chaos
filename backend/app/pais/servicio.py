# Estado en memoria y motor diario de decisiones del país (Rol 3 — Santiago).
# Implementa las reglas de la sección 5 de CONTRATO.md.
# Regla de capas: este módulo nunca ejecuta Cypher ni Redis directo;
# delega toda persistencia en app.pais.repositorio.

from dataclasses import dataclass, field
import random

from app.pais import repositorio
from app.pais.esquemas import (
    CiudadDia,
    DecisionPais,
    EstadoPais,
    EstadoRuta,
    HistorialPaisDia,
    MedidaActiva,
    ModificadoresContagio,
    MultiplicadoresContagio,
    NivelAlerta,
    PaisInput,
    PaisOutput,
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

SEVERIDAD_RUTA: dict[str, int] = {
    "abierta": 0,
    "restringida": 1,
    "casi_cerrada": 2,
}

PASO_REAPERTURA: dict[str, EstadoRuta] = {
    "casi_cerrada": "restringida",
    "restringida": "abierta",
}

BASE_CURA_ALERTA: dict[str, float] = {
    "desapercibido": 0.0,
    "bajo_riesgo": 0.4,
    "potencialmente_peligroso": 1.1,
    "crisis_total": 2.2,
}

CIUDADES_CIENTIFICAS = {"Bogotá", "Medellín", "Cali"}

COSTO_PRESION_MEDIDA: dict[str, float] = {
    "campana_tapabocas_y_aislamiento": 1.2,
    "cierre_espacios_cerrados_y_vacunacion_emergencia": 2.0,
    "cloracion_y_potabilizacion_agua": 0.8,
    "distribucion_antibioticos_masiva": 1.0,
    "desinfeccion_antifungica_y_deshumidificacion": 1.0,
    "cuarentena_estricta_zonas_humedas": 2.2,
    "fumigacion_aerea_y_control_vectores": 1.1,
    "entrega_toldillos_y_antiparasitarios": 0.9,
}

TITULO_MEDIDA: dict[str, str] = {
    "campana_tapabocas_y_aislamiento": "Campaña de tapabocas y aislamiento preventivo",
    "cierre_espacios_cerrados_y_vacunacion_emergencia": "Cierre de espacios cerrados y vacunación de emergencia",
    "cloracion_y_potabilizacion_agua": "Plan de cloración y potabilización de agua",
    "distribucion_antibioticos_masiva": "Distribución masiva de antibióticos",
    "desinfeccion_antifungica_y_deshumidificacion": "Jornadas de desinfección antifúngica y deshumidificación",
    "cuarentena_estricta_zonas_humedas": "Cuarentena estricta en zonas cálidas y húmedas",
    "fumigacion_aerea_y_control_vectores": "Fumigación aérea y control de vectores",
    "entrega_toldillos_y_antiparasitarios": "Entrega masiva de toldillos y antiparasitarios",
}

NOTICIAS_DETECCION: dict[str, tuple[str, ...]] = {
    "virus": (
        "El INS confirma un virus respiratorio desconocido en {ciudad}; hospitales activan aislamiento.",
        "Laboratorios en {ciudad} identifican un nuevo agente viral de rápida propagación.",
    ),
    "bacteria": (
        "Alerta sanitaria en {ciudad}: el INS aísla una cepa bacteriana inusual en pacientes clínicos.",
        "Clínicas de {ciudad} reportan un brote bacteriano agresivo; inicia vigilancia epidemiológica.",
    ),
    "hongo": (
        "Hallazgo inusual en {ciudad}: médicos detectan infección fúngica invasiva de origen desconocido.",
        "El INS confirma brote por hongo patógeno en {ciudad} y activa protocolo de vigilancia.",
    ),
    "parasito": (
        "Centros de salud en {ciudad} confirman brote parasitario atípico; se activa alerta regional.",
        "El INS identifica un parásito desconocido circulando en {ciudad} y decreta fase de vigilancia.",
    ),
}

NOTICIAS_MEDIDA: dict[str, tuple[str, ...]] = {
    "campana_tapabocas_y_aislamiento": (
        "Tapabocas obligatorio en transporte público y aislamiento preventivo en {objetivo}.",
        "Autoridades sanitarias ordenan uso estricto de mascarilla y distanciamiento en {objetivo}.",
    ),
    "cierre_espacios_cerrados_y_vacunacion_emergencia": (
        "Arranca plan nacional de vacunación de emergencia y cierre de espacios cerrados en todo el país.",
        "El Ministerio de Salud despliega jornadas masivas de vacunación y restringe aforos a nivel nacional.",
    ),
    "cloracion_y_potabilizacion_agua": (
        "Acueductos y Defensa Civil despliegan plantas de cloración y agua potable en {objetivo}.",
        "Operativo urgente de desinfección de agua y control sanitario en {objetivo}.",
    ),
    "distribucion_antibioticos_masiva": (
        "El Ministerio de Salud distribuye antibióticos masivos en hospitales y centros de atención del país.",
        "Red hospitalaria recibe dotación de emergencia de antibióticos ante la expansión bacteriana.",
    ),
    "desinfeccion_antifungica_y_deshumidificacion": (
        "Brigadas sanitarias ejecutan desinfección antifúngica y deshumidificación en {objetivo}.",
        "Activan protocolos de limpieza de superficies y control de humedad en {objetivo}.",
    ),
    "cuarentena_estricta_zonas_humedas": (
        "Decretan cuarentena estricta y contención de esporas en zonas cálidas de {objetivo}.",
        "Confinamiento focalizado en {objetivo} para frenar la dispersión del hongo en zonas húmedas.",
    ),
    "fumigacion_aerea_y_control_vectores": (
        "Inician jornadas de fumigación aérea y eliminación de criaderos de mosquitos en {objetivo}.",
        "Brigadas de salud pública fumigan barrios y humedales de {objetivo} para cortar el vector.",
    ),
    "entrega_toldillos_y_antiparasitarios": (
        "Reparten toldillos medicados y tratamientos antiparasitarios gratuitos en {objetivo}.",
        "El INS activa distribución masiva de antiparasitarios y protección nocturna en {objetivo}.",
    ),
}


def _noticia_cierre_ruta(origen: str, destino: str, tipo: str, estado: str) -> str:
    if tipo == "vuelo":
        if estado == "casi_cerrada":
            return random.choice((
                f"Aerocivil suspende vuelos comerciales de {origen} a {destino}; solo opera flujo humanitario (10%).",
                f"Cierre casi total en la terminal aérea de {origen} rumbo a {destino} (10% del flujo).",
            ))
        return random.choice((
            f"Aerocivil recorta al 40% las frecuencias aéreas salientes desde {origen} hacia {destino}.",
            f"Restricción aérea en {origen}: vuelos hacia {destino} operan al 40% de capacidad.",
        ))
    if tipo == "carretera":
        if estado == "casi_cerrada":
            return random.choice((
                f"Bloqueo sanitario en el corredor vial {origen}–{destino}; solo pasa carga esencial (10%).",
                f"Fuerza Pública restringe al mínimo (10%) la salida terrestre de {origen} hacia {destino}.",
            ))
        return random.choice((
            f"INVÍAS y Policía de Carreteras instalan retenes en la vía {origen}–{destino} (flujo al 40%).",
            f"Control vial estricto saliendo de {origen} rumbo a {destino}: tránsito reducido al 40%.",
        ))
    if estado == "casi_cerrada":
        return f"Cuarentena portuaria en {origen}: la Dimar limita al 10% la ruta fluvial/marítima hacia {destino}."
    return f"La Dimar restringe al 40% el zarpe de embarcaciones desde {origen} hacia {destino}."


def _noticia_reapertura_ruta(origen: str, destino: str, tipo: str, nuevo_estado: str) -> str:
    if tipo == "vuelo":
        return f"Aerocivil flexibiliza la ruta aérea {origen}–{destino} a '{nuevo_estado}' tras mejora en {origen}."
    if tipo == "carretera":
        return f"Se levantan parcialmente retenes en la vía {origen}–{destino} ('{nuevo_estado}') por alivio en {origen}."
    return f"La Dimar relaja restricciones portuarias de {origen} hacia {destino} ('{nuevo_estado}')."

CLAVES_MULTIPLICADORES = (
    "infectividad_mult",
    "transmision_aire_mult",
    "transmision_agua_mult",
    "transmision_vector_mult",
    "transmision_contacto_mult",
    "resistencia_ambiental_mult",
    "letalidad_mult",
)


@dataclass
class EstadoInternoPais:
    """Estado en memoria de la partida activa (una sola partida a la vez)."""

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


# ---------------------------------------------------------------------------
# Utilidades base y operaciones de estado / rutas
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Sub-pasos del motor diario de decisiones (sección 5 de CONTRATO.md)
# ---------------------------------------------------------------------------


def _factor_ciudad_deteccion(ciudades: list[CiudadDia]) -> float:
    """Factor máximo de detección según el tamaño de las ciudades con presencia."""
    factor = 0.6
    for c in ciudades:
        if c.infectados > 0 or c.muertos > 0:
            if c.es_capital or c.poblacion >= 1_000_000:
                return 1.5
            if c.poblacion >= 300_000:
                factor = max(factor, 1.0)
    return factor


def _evaluar_deteccion(
    entrada: PaisInput,
    poblacion_total: int,
    infectados_totales: int,
    muertes_totales: int,
    decisiones: list[DecisionPais],
) -> None:
    """Sección 5.1: retraso probabilístico en la detección con techo de emergencia."""
    if _estado.detectada:
        return
    if infectados_totales == 0 and muertes_totales == 0:
        return

    pct_inf = (infectados_totales / poblacion_total) if poblacion_total > 0 else 0.0
    if muertes_totales >= 500 or pct_inf >= 0.05:
        p_det = 1.0
        motivo = (
            f"Techo de emergencia alcanzado ({muertes_totales} muertes, "
            f"{pct_inf * 100:.2f}% de población infectada)"
        )
    else:
        atrib = entrada.atributos_enfermedad
        factor_ciudad = _factor_ciudad_deteccion(entrada.ciudades)
        term_inf = (
            (atrib.visibilidad / 100.0)
            * (0.5 + 0.5 * (atrib.rapidez_sintomas / 100.0))
            * pct_inf
            * 12.0
        )
        term_mue = muertes_totales / 800.0
        p_det = min(1.0, 0.002 + (term_inf + term_mue) * factor_ciudad)
        motivo = (
            f"Detección clínica confirmada (P_det={p_det:.3f}, "
            f"{infectados_totales} infectados, {muertes_totales} muertes)"
        )

    if random.random() < p_det:
        _estado.detectada = True
        _estado.nivel_alerta = "bajo_riesgo"
        ciudad_principal = max(
            entrada.ciudades,
            key=lambda c: c.infectados + c.muertos,
            default=None,
        )
        objetivo = ciudad_principal.nombre if ciudad_principal else "Colombia"
        plantillas_det = NOTICIAS_DETECCION.get(
            entrada.tipo_agente,
            ("El INS confirma un brote activo en {ciudad}; el país pasa a alerta de bajo riesgo.",),
        )
        decisiones.append(
            DecisionPais(
                tipo_medida="deteccion_brote",
                objetivo=objetivo,
                dia=entrada.dia,
                motivo=motivo,
                noticia=random.choice(plantillas_det).format(ciudad=objetivo),
            )
        )


def _evaluar_nivel_alerta(
    entrada: PaisInput,
    poblacion_total: int,
    infectados_totales: int,
    muertes_totales: int,
    muertes_hoy: int,
    decisiones: list[DecisionPais],
) -> None:
    """Sección 5.2: escalamiento de alerta y descenso con regla anti-rebote."""
    if not _estado.detectada:
        return

    pct_inf_nac = (infectados_totales / poblacion_total) if poblacion_total > 0 else 0.0
    ciudades_presencia = sum(
        1 for c in entrada.ciudades if c.infectados > 0 or c.muertos > 0
    )
    bogota = next((c for c in entrada.ciudades if c.es_capital), None)
    bogota_afectada_pct = (
        (bogota.infectados + bogota.muertos) / bogota.poblacion
        if (bogota and bogota.poblacion > 0)
        else 0.0
    )

    if muertes_hoy > _estado.muertes_diarias_previas:
        _estado.dias_repunte += 1
    else:
        _estado.dias_repunte = 0

    def _motivo_crisis() -> str | None:
        if pct_inf_nac >= 0.12:
            return f"Infectados activos nacionales alcanzaron {pct_inf_nac * 100:.2f}%"
        if _estado.descendio_desde == "crisis_total":
            if _estado.dias_repunte >= 2:
                return "Repunte de muertes diarias durante 2 días consecutivos"
            return None
        if muertes_totales >= 25_000:
            return f"Muertes acumuladas alcanzaron {muertes_totales}"
        if ciudades_presencia >= 16:
            return f"Presencia confirmada en {ciudades_presencia} de 22 ciudades"
        if bogota_afectada_pct >= 0.10:
            return f"Bogotá superó el {bogota_afectada_pct * 100:.1f}% de población afectada"
        return None

    def _motivo_peligroso() -> str | None:
        if pct_inf_nac >= 0.025:
            return f"Infectados activos nacionales alcanzaron {pct_inf_nac * 100:.2f}%"
        if _estado.descendio_desde in ("potencialmente_peligroso", "crisis_total"):
            if _estado.dias_repunte >= 2:
                return "Repunte de muertes diarias durante 2 días consecutivos"
            return None
        if muertes_totales >= 1_500:
            return f"Muertes acumuladas alcanzaron {muertes_totales}"
        if ciudades_presencia >= 8:
            return f"Presencia confirmada en {ciudades_presencia} de 22 ciudades"
        return None

    # 1. Escalamiento (puede saltar directo a crisis_total si cumple sus condiciones)
    motivo_crisis = _motivo_crisis()
    if _estado.nivel_alerta != "crisis_total" and motivo_crisis is not None:
        anterior = _estado.nivel_alerta
        _estado.nivel_alerta = "crisis_total"
        _estado.dias_bajo_umbral = 0
        _estado.descendio_desde = None
        decisiones.append(
            DecisionPais(
                tipo_medida="cambio_alerta",
                objetivo="Colombia",
                dia=entrada.dia,
                motivo=f"Escalamiento {anterior} -> crisis_total: {motivo_crisis}",
                noticia=random.choice((
                    "El Gobierno decreta CRISIS TOTAL sanitaria en todo el territorio colombiano.",
                    "Emergencia máxima: red hospitalaria saturada obliga a declarar estado de CRISIS TOTAL.",
                    "Protocolo extremo activado: Colombia entra en CRISIS TOTAL con control nacional de rutas.",
                )),
            )
        )
        return

    motivo_peligroso = _motivo_peligroso()
    if _estado.nivel_alerta == "bajo_riesgo" and motivo_peligroso is not None:
        _estado.nivel_alerta = "potencialmente_peligroso"
        _estado.dias_bajo_umbral = 0
        _estado.descendio_desde = None
        decisiones.append(
            DecisionPais(
                tipo_medida="cambio_alerta",
                objetivo="Colombia",
                dia=entrada.dia,
                motivo=f"Escalamiento bajo_riesgo -> potencialmente_peligroso: {motivo_peligroso}",
                noticia=random.choice((
                    "El Ministerio de Salud eleva la alerta nacional a ALERTA ALTA y endurece controles.",
                    "Colombia entra en fase potencialmente peligrosa; se amplían restricciones en focos activos.",
                )),
            )
        )
        return

    # 2. Descenso gradual (5 días seguidos bajo mitad del umbral y muertes en descenso)
    muertes_bajando = muertes_hoy < _estado.muertes_diarias_previas
    if _estado.nivel_alerta == "crisis_total":
        if pct_inf_nac < 0.06 and muertes_bajando:
            _estado.dias_bajo_umbral += 1
        else:
            _estado.dias_bajo_umbral = 0
        if _estado.dias_bajo_umbral >= 5:
            _estado.nivel_alerta = "potencialmente_peligroso"
            _estado.descendio_desde = "crisis_total"
            _estado.dias_bajo_umbral = 0
            decisiones.append(
                DecisionPais(
                    tipo_medida="cambio_alerta",
                    objetivo="Colombia",
                    dia=entrada.dia,
                    motivo="5 días consecutivos con infectados < 6.0% y muertes diarias en descenso",
                    noticia=(
                        "Tras cinco días de desaceleración sostenida, el país reduce "
                        "la alerta de crisis total a potencialmente peligroso."
                    ),
                )
            )
    elif _estado.nivel_alerta == "potencialmente_peligroso":
        if pct_inf_nac < 0.0125 and muertes_bajando:
            _estado.dias_bajo_umbral += 1
        else:
            _estado.dias_bajo_umbral = 0
        if _estado.dias_bajo_umbral >= 5:
            _estado.nivel_alerta = "bajo_riesgo"
            _estado.descendio_desde = "potencialmente_peligroso"
            _estado.dias_bajo_umbral = 0
            decisiones.append(
                DecisionPais(
                    tipo_medida="cambio_alerta",
                    objetivo="Colombia",
                    dia=entrada.dia,
                    motivo="5 días consecutivos con infectados < 1.25% y muertes diarias en descenso",
                    noticia=(
                        "La contención epidemiológica permite bajar la alerta nacional "
                        "a bajo riesgo."
                    ),
                )
            )


def _es_ciudad_foco(ciudad: CiudadDia) -> bool:
    if not _estado.detectada or ciudad.poblacion <= 0:
        return False
    return (ciudad.infectados / ciudad.poblacion) >= 0.015 or ciudad.muertos >= 50


def _estado_objetivo_ruta(
    nivel: NivelAlerta,
    tipo_ruta: str,
    es_foco: bool,
    pct_muertes_local: float,
) -> EstadoRuta:
    """Tabla de la sección 5.3 de CONTRATO.md."""
    if nivel == "desapercibido":
        return "abierta"
    if nivel == "bajo_riesgo":
        if tipo_ruta == "vuelo" and es_foco:
            return "restringida"
        return "abierta"
    if nivel == "potencialmente_peligroso":
        if tipo_ruta == "vuelo":
            return "casi_cerrada" if es_foco else "restringida"
        if tipo_ruta in ("fluvial_maritimo", "carretera"):
            return "restringida" if es_foco else "abierta"
        return "abierta"
    # crisis_total
    if tipo_ruta == "vuelo":
        return "casi_cerrada"
    if tipo_ruta == "fluvial_maritimo":
        return "casi_cerrada" if es_foco else "restringida"
    if tipo_ruta == "carretera":
        return "casi_cerrada" if pct_muertes_local > 0.15 else "restringida"
    return "abierta"


def _retraso_reaccion_ciudad(ciudad: CiudadDia) -> int:
    """Velocidad de reacción en días según tamaño poblacional (sección 5.3)."""
    if ciudad.es_capital or ciudad.poblacion >= 1_000_000:
        return 0
    if ciudad.poblacion >= 300_000:
        return 1
    return random.randint(2, 3)


def _evaluar_rutas(
    entrada: PaisInput,
    rutas_actuales: list[dict],
    decisiones: list[DecisionPais],
) -> int:
    """Secciones 5.3, 5.4 (reapertura por alivio) y 5.7 (rebeldía local)."""
    rutas_por_clave = {
        (r["origen"], r["destino"], r["tipo"]): r for r in rutas_actuales
    }
    rutas_por_origen: dict[str, list[dict]] = {}
    for r in rutas_actuales:
        rutas_por_origen.setdefault(r["origen"], []).append(r)

    ciudades_por_nombre = {c.nombre: c for c in entrada.ciudades}
    cambios_lote: dict[tuple[str, str, str], dict] = {}

    # 1. Actualizar contador de alivio por ciudad y encolar nuevos cierres más estrictos
    pendientes_por_clave: dict[tuple[str, str, str], dict] = {
        (a["origen"], a["destino"], a["tipo"]): a for a in _estado.acciones_pendientes
    }

    for ciudad in entrada.ciudades:
        pct_inf = (ciudad.infectados / ciudad.poblacion) if ciudad.poblacion > 0 else 0.0
        pct_mue = (ciudad.muertos / ciudad.poblacion) if ciudad.poblacion > 0 else 0.0

        if pct_inf < 0.003:
            _estado.dias_alivio_por_ciudad[ciudad.nombre] = (
                _estado.dias_alivio_por_ciudad.get(ciudad.nombre, 0) + 1
            )
        else:
            _estado.dias_alivio_por_ciudad[ciudad.nombre] = 0

        es_foco = _es_ciudad_foco(ciudad)
        retraso = _retraso_reaccion_ciudad(ciudad)

        for r in rutas_por_origen.get(ciudad.nombre, []):
            clave = (r["origen"], r["destino"], r["tipo"])
            objetivo = _estado_objetivo_ruta(
                _estado.nivel_alerta, r["tipo"], es_foco, pct_mue
            )

            if SEVERIDAD_RUTA[objetivo] > SEVERIDAD_RUTA[r["estado"]]:
                existente = pendientes_por_clave.get(clave)
                if existente is None or SEVERIDAD_RUTA[objetivo] > SEVERIDAD_RUTA[existente["nuevo_estado"]]:
                    motivo = (
                        f"Infección local en {ciudad.nombre} ({pct_inf * 100:.1f}%, "
                        f"{ciudad.muertos} muertes) bajo alerta {_estado.nivel_alerta}"
                        if es_foco
                        else f"Medida nacional por alerta {_estado.nivel_alerta}"
                    )
                    pendientes_por_clave[clave] = {
                        "origen": r["origen"],
                        "destino": r["destino"],
                        "tipo": r["tipo"],
                        "nuevo_estado": objetivo,
                        "dia_aplicacion": entrada.dia + retraso,
                        "motivo": motivo,
                    }

    # 2. Aplicar cierres pendientes que vencen hoy (con chequeo de rebeldía por ciudad)
    vencidas_por_ciudad: dict[str, list[dict]] = {}
    siguientes_pendientes: list[dict] = []

    for accion in pendientes_por_clave.values():
        clave = (accion["origen"], accion["destino"], accion["tipo"])
        ruta_actual = rutas_por_clave.get(clave)
        if ruta_actual is None:
            continue
        # Descartar si la ruta ya está igual o más estricta
        if SEVERIDAD_RUTA[accion["nuevo_estado"]] <= SEVERIDAD_RUTA[ruta_actual["estado"]]:
            continue
        if accion["dia_aplicacion"] <= entrada.dia:
            vencidas_por_ciudad.setdefault(accion["origen"], []).append(accion)
        else:
            siguientes_pendientes.append(accion)

    prob_rebeldia = 0.30 if _estado.presion_social > 60.0 else 0.15

    for nombre_ciudad, acciones_ciudad in vencidas_por_ciudad.items():
        if random.random() < prob_rebeldia:
            for accion in acciones_ciudad:
                accion["dia_aplicacion"] = entrada.dia + 1
                siguientes_pendientes.append(accion)
            decisiones.append(
                DecisionPais(
                    tipo_medida="rebeldia_social",
                    objetivo=nombre_ciudad,
                    dia=entrada.dia,
                    motivo=(
                        f"Incumplimiento local en {nombre_ciudad} "
                        f"(presión social {_estado.presion_social:.1f})"
                    ),
                    noticia=random.choice((
                        f"Transportadores y comercios en {nombre_ciudad} desafían el cierre sanitario; se retrasa 1 día.",
                        f"Inconformidad ciudadana en {nombre_ciudad} bloquea los retenes previstos para hoy.",
                    )),
                )
            )
            continue

        for accion in acciones_ciudad:
            clave = (accion["origen"], accion["destino"], accion["tipo"])
            ruta = rutas_por_clave[clave]
            nuevo_estado = accion["nuevo_estado"]
            nuevo_flujo = calcular_flujo_actual(ruta["flujo_base"], nuevo_estado)
            ruta["estado"] = nuevo_estado
            ruta["flujo_actual"] = nuevo_flujo
            cambios_lote[clave] = {
                "origen": ruta["origen"],
                "destino": ruta["destino"],
                "tipo": ruta["tipo"],
                "estado": nuevo_estado,
                "flujo_actual": nuevo_flujo,
            }
            decisiones.append(
                DecisionPais(
                    tipo_medida="cierre_ruta",
                    objetivo=f"{ruta['origen']} -> {ruta['destino']} ({ruta['tipo']})",
                    dia=entrada.dia,
                    motivo=accion["motivo"],
                    noticia=_noticia_cierre_ruta(
                        ruta["origen"], ruta["destino"], ruta["tipo"], nuevo_estado
                    ),
                )
            )

    # 3. Reapertura gradual por alivio epidemiológico (< 0.3% infectados por 4 días seguidos)
    for ciudad in entrada.ciudades:
        if _estado.dias_alivio_por_ciudad.get(ciudad.nombre, 0) < 4:
            continue

        es_foco = _es_ciudad_foco(ciudad)
        if es_foco:
            continue

        reabrio_alguna = False
        for r in rutas_por_origen.get(ciudad.nombre, []):
            if r["estado"] in PASO_REAPERTURA:
                nuevo_estado = PASO_REAPERTURA[r["estado"]]
                nuevo_flujo = calcular_flujo_actual(r["flujo_base"], nuevo_estado)
                r["estado"] = nuevo_estado
                r["flujo_actual"] = nuevo_flujo
                clave = (r["origen"], r["destino"], r["tipo"])
                cambios_lote[clave] = {
                    "origen": r["origen"],
                    "destino": r["destino"],
                    "tipo": r["tipo"],
                    "estado": nuevo_estado,
                    "flujo_actual": nuevo_flujo,
                }
                reabrio_alguna = True
                decisiones.append(
                    DecisionPais(
                        tipo_medida="reapertura_ruta",
                        objetivo=f"{r['origen']} -> {r['destino']} ({r['tipo']})",
                        dia=entrada.dia,
                        motivo=f"Alivio epidemiológico en {ciudad.nombre} (< 0.3% infectados por 4 días)",
                        noticia=_noticia_reapertura_ruta(
                            r["origen"], r["destino"], r["tipo"], nuevo_estado
                        ),
                    )
                )

        if reabrio_alguna:
            _estado.dias_alivio_por_ciudad[ciudad.nombre] = 0
            # Limpiar cierres pendientes de esa ciudad en alivio
            siguientes_pendientes = [
                a for a in siguientes_pendientes if a["origen"] != ciudad.nombre
            ]

    _estado.acciones_pendientes = siguientes_pendientes

    # Persistir lote en Neo4j (invalida Redis automáticamente si hubo cambios)
    if cambios_lote:
        return repositorio.actualizar_rutas_lote(list(cambios_lote.values()))
    return 0


def _evaluar_medidas_y_modificadores(
    entrada: PaisInput,
    decisiones: list[DecisionPais],
) -> ModificadoresContagio:
    """Secciones 5.5 y 5.7 (ruido ±10%): medidas por agente y multiplicadores."""
    nivel = _estado.nivel_alerta
    atrib = entrada.atributos_enfermedad
    ciudades = entrada.ciudades

    # 1. Descontar días restantes a medidas temporales vigentes
    vigentes_previas: dict[str, MedidaActiva] = {}
    for m in _estado.medidas_activas:
        if m.dias_restantes is None:
            vigentes_previas[m.codigo] = m
        else:
            restantes = m.dias_restantes - 1
            if restantes > 0:
                vigentes_previas[m.codigo] = MedidaActiva(
                    codigo=m.codigo,
                    alcance=list(m.alcance),
                    dias_restantes=restantes,
                )

    nuevas_activas: list[MedidaActiva] = []
    # Cada entrada de efecto: (es_global, alcance, {clave_mult: reduccion_base})
    efectos_hoy: list[tuple[bool, list[str], dict[str, float]]] = []

    def _registrar_medida(
        codigo: str,
        alcance: list[str],
        duracion: int | None,
        es_global: bool,
        efectos: dict[str, float],
        motivo: str,
    ) -> None:
        if not alcance:
            return
        previa = vigentes_previas.get(codigo)
        if previa is not None:
            medida = MedidaActiva(
                codigo=codigo,
                alcance=alcance,
                dias_restantes=previa.dias_restantes,
            )
        else:
            medida = MedidaActiva(
                codigo=codigo,
                alcance=alcance,
                dias_restantes=duracion,
            )
            objetivo_txt = "Nacional" if es_global else ", ".join(alcance[:3]) + (
                f" (+{len(alcance) - 3})" if len(alcance) > 3 else ""
            )
            plantillas_med = NOTICIAS_MEDIDA.get(
                codigo,
                (f"Se activa '{TITULO_MEDIDA[codigo]}' en {{objetivo}}.",),
            )
            decisiones.append(
                DecisionPais(
                    tipo_medida="medida_sanitaria",
                    objetivo=objetivo_txt,
                    dia=entrada.dia,
                    motivo=motivo,
                    noticia=random.choice(plantillas_med).format(objetivo=objetivo_txt),
                )
            )
        nuevas_activas.append(medida)
        efectos_hoy.append((es_global, alcance, efectos))

    if nivel != "desapercibido":
        es_alerta_alta = nivel in ("potencialmente_peligroso", "crisis_total")
        focos = [c for c in ciudades if _es_ciudad_foco(c)]

        if entrada.tipo_agente == "virus":
            if atrib.transmision_aire >= 25 or atrib.visibilidad >= 20:
                alcance_v1 = [c.nombre for c in ciudades if c.urbano_pct >= 75]
                _registrar_medida(
                    codigo="campana_tapabocas_y_aislamiento",
                    alcance=alcance_v1,
                    duracion=None,
                    es_global=False,
                    efectos={"transmision_aire_mult": 0.30, "infectividad_mult": 0.15},
                    motivo="Alerta activa con transmisión aérea o visibilidad elevada",
                )
            if es_alerta_alta and _estado.cura_pct >= 40.0:
                _registrar_medida(
                    codigo="cierre_espacios_cerrados_y_vacunacion_emergencia",
                    alcance=["Nacional"],
                    duracion=None,
                    es_global=True,
                    efectos={"infectividad_mult": 0.35, "letalidad_mult": 0.20},
                    motivo=f"Alerta {nivel} y avance de cura >= 40% ({_estado.cura_pct:.1f}%)",
                )

        elif entrada.tipo_agente == "bacteria":
            foco_baja_agua = any(c.agua_potable_pct < 70 for c in focos)
            if "cloracion_y_potabilizacion_agua" in vigentes_previas or (
                atrib.transmision_agua >= 25 or foco_baja_agua
            ):
                alcance_b1 = [c.nombre for c in ciudades if c.agua_potable_pct < 75]
                _registrar_medida(
                    codigo="cloracion_y_potabilizacion_agua",
                    alcance=alcance_b1,
                    duracion=10,
                    es_global=False,
                    efectos={"transmision_agua_mult": 0.50},
                    motivo="Transmisión por agua o foco en ciudad con bajo acceso a agua potable",
                )
            if es_alerta_alta:
                escala_ab = max(0.0, 1.0 - atrib.resistencia_cura / 100.0)
                _registrar_medida(
                    codigo="distribucion_antibioticos_masiva",
                    alcance=["Nacional"],
                    duracion=None,
                    es_global=True,
                    efectos={
                        "infectividad_mult": 0.25 * escala_ab,
                        "letalidad_mult": 0.40 * escala_ab,
                    },
                    motivo=f"Alerta {nivel}: distribución masiva de antibióticos (eficacia {escala_ab * 100:.0f}%)",
                )

        elif entrada.tipo_agente == "hongo":
            alcance_h1 = [
                c.nombre for c in ciudades if c.temperatura_c >= 25 and c.altitud_m < 1000
            ]
            _registrar_medida(
                codigo="desinfeccion_antifungica_y_deshumidificacion",
                alcance=alcance_h1,
                duracion=7,
                es_global=False,
                efectos={
                    "transmision_contacto_mult": 0.35,
                    "resistencia_ambiental_mult": 0.20,
                },
                motivo="Brote fúngico detectado en ciudades cálidas y húmedas",
            )
            if es_alerta_alta:
                prev_cuarentena = set(
                    vigentes_previas["cuarentena_estricta_zonas_humedas"].alcance
                ) if "cuarentena_estricta_zonas_humedas" in vigentes_previas else set()
                alcance_h2: list[str] = []
                for c in ciudades:
                    if c.temperatura_c >= 24 and c.altitud_m <= 1200 and c.poblacion > 0:
                        pct = c.infectados / c.poblacion
                        if pct > 0.03 or (c.nombre in prev_cuarentena and pct > 0.01):
                            alcance_h2.append(c.nombre)
                if alcance_h2:
                    _registrar_medida(
                        codigo="cuarentena_estricta_zonas_humedas",
                        alcance=alcance_h2,
                        duracion=None,
                        es_global=False,
                        efectos={"infectividad_mult": 0.45, "transmision_aire_mult": 0.30},
                        motivo="Ciudades cálidas/húmedas superaron el 3% de infección por hongo",
                    )

        elif entrada.tipo_agente == "parasito":
            foco_baja_alt = any(c.altitud_m < 1800 for c in focos)
            if "fumigacion_aerea_y_control_vectores" in vigentes_previas or (
                atrib.transmision_vector >= 25 or foco_baja_alt
            ):
                alcance_p1 = [c.nombre for c in ciudades if c.altitud_m < 1800]
                _registrar_medida(
                    codigo="fumigacion_aerea_y_control_vectores",
                    alcance=alcance_p1,
                    duracion=8,
                    es_global=False,
                    efectos={"transmision_vector_mult": 0.55},
                    motivo="Transmisión por vector o foco en zonas por debajo de 1800 m",
                )
            if es_alerta_alta:
                alcance_p2 = [
                    c.nombre
                    for c in ciudades
                    if c.altitud_m < 1800
                    or (c.poblacion > 0 and (c.infectados / c.poblacion) > 0.02)
                ]
                _registrar_medida(
                    codigo="entrega_toldillos_y_antiparasitarios",
                    alcance=alcance_p2,
                    duracion=None,
                    es_global=False,
                    efectos={"transmision_vector_mult": 0.25, "letalidad_mult": 0.30},
                    motivo=f"Alerta {nivel}: despliegue de toldillos y antiparasitarios",
                )

    _estado.medidas_activas = nuevas_activas

    # 2. Construir modificadores_contagio con ruido diario ±10% y piso 0.15
    global_vals = {k: 1.0 for k in CLAVES_MULTIPLICADORES}
    ciudades_vals: dict[str, dict[str, float]] = {}

    for es_global, alcance, efectos in efectos_hoy:
        for clave, red_base in efectos.items():
            if red_base <= 0.0:
                continue
            red_real = max(0.0, red_base * random.uniform(0.90, 1.10))
            factor = max(0.15, 1.0 - red_real)
            if es_global:
                global_vals[clave] = max(0.15, global_vals[clave] * factor)
            else:
                for ciudad_nombre in alcance:
                    bucket = ciudades_vals.setdefault(
                        ciudad_nombre, {k: 1.0 for k in CLAVES_MULTIPLICADORES}
                    )
                    bucket[clave] = max(0.15, bucket[clave] * factor)

    global_redondeado = {k: round(v, 4) for k, v in global_vals.items()}
    por_ciudad_model: dict[str, MultiplicadoresContagio] = {}
    for ciudad_nombre, vals in ciudades_vals.items():
        redondeado = {k: round(v, 4) for k, v in vals.items()}
        if any(v != 1.0 for v in redondeado.values()):
            por_ciudad_model[ciudad_nombre] = MultiplicadoresContagio(**redondeado)

    return ModificadoresContagio(
        global_=MultiplicadoresContagio(**global_redondeado),
        por_ciudad=por_ciudad_model,
    )


def _evaluar_presion_social(
    entrada: PaisInput,
    rutas_actuales: list[dict],
    decisiones: list[DecisionPais],
) -> int:
    """Sección 5.4: presión social diaria y relajación forzada por desborde (>= 85)."""
    total_rutas = len(rutas_actuales) if rutas_actuales else 138
    n_restringidas = sum(1 for r in rutas_actuales if r["estado"] == "restringida")
    n_casi_cerradas = sum(1 for r in rutas_actuales if r["estado"] == "casi_cerrada")

    delta_rutas = 10.0 * (0.4 * n_restringidas + 1.0 * n_casi_cerradas) / total_rutas
    delta_medidas = sum(
        COSTO_PRESION_MEDIDA.get(m.codigo, 0.0) for m in _estado.medidas_activas
    )

    if (
        _estado.nivel_alerta in ("desapercibido", "bajo_riesgo")
        and n_casi_cerradas == 0
        and not _estado.medidas_activas
    ):
        delta = delta_rutas - 2.0
    else:
        delta = delta_rutas + delta_medidas

    _estado.presion_social = min(100.0, max(0.0, _estado.presion_social + delta))

    en_cooldown = (
        _estado.ultimo_dia_protesta is not None
        and (entrada.dia - _estado.ultimo_dia_protesta) < 4
    )
    if _estado.presion_social < 85.0 or en_cooldown:
        return 0

    candidatas = [
        r for r in rutas_actuales if r["estado"] in ("casi_cerrada", "restringida")
    ]
    elegidas = random.sample(candidatas, min(2, len(candidatas))) if candidatas else []
    cambios: list[dict] = []
    nombres_relajadas: list[str] = []

    for r in elegidas:
        nuevo_estado = PASO_REAPERTURA[r["estado"]]
        nuevo_flujo = calcular_flujo_actual(r["flujo_base"], nuevo_estado)
        r["estado"] = nuevo_estado
        r["flujo_actual"] = nuevo_flujo
        cambios.append(
            {
                "origen": r["origen"],
                "destino": r["destino"],
                "tipo": r["tipo"],
                "estado": nuevo_estado,
                "flujo_actual": nuevo_flujo,
            }
        )
        nombres_relajadas.append(f"{r['origen']} -> {r['destino']} ({r['tipo']})")

    actualizadas = repositorio.actualizar_rutas_lote(cambios) if cambios else 0
    _estado.presion_social = max(0.0, _estado.presion_social - 20.0)
    _estado.ultimo_dia_protesta = entrada.dia

    detalle_rutas = (
        f"Se ven forzadas a relajarse {len(nombres_relajadas)} rutas: "
        + "; ".join(nombres_relajadas)
        if nombres_relajadas
        else "Se registran protestas nacionales por fatiga ante las medidas"
    )
    decisiones.append(
        DecisionPais(
            tipo_medida="rebeldia_social",
            objetivo="Colombia",
            dia=entrada.dia,
            motivo="Presión social alcanzó el umbral crítico (>= 85.0)",
            noticia=random.choice((
                f"Cacerolazos y marchas por desabastecimiento sacuden al país. {detalle_rutas}.",
                f"Estallan protestas masivas por fatiga social; el Gobierno cede en movilidad. {detalle_rutas}.",
            )),
        )
    )
    return actualizadas


def _evaluar_cura(
    entrada: PaisInput,
    poblacion_total: int,
    muertes_totales: int,
    decisiones: list[DecisionPais],
) -> None:
    """Sección 5.6: progreso diario de la cura, colapso científico y retroceso por mutación."""
    if not _estado.detectada:
        _estado.tasa_cura_diaria = 0.0
        return

    res_cura = entrada.atributos_enfermedad.resistencia_cura
    penalizacion_mutacion = 0.0
    if (
        _estado.resistencia_cura_previa is not None
        and res_cura > _estado.resistencia_cura_previa
        and _estado.cura_pct > 0.0
    ):
        penalizacion_mutacion = 3.0
        decisiones.append(
            DecisionPais(
                tipo_medida="retroceso_cura",
                objetivo="Investigación de la cura",
                dia=entrada.dia,
                motivo=(
                    f"Aumento de resistencia_cura "
                    f"({_estado.resistencia_cura_previa:.0f} -> {res_cura:.0f})"
                ),
                noticia=random.choice((
                    "Nueva resistencia del patógeno obliga a rehacer pruebas clínicas: la cura retrocede 3.0%.",
                    "Revés en los laboratorios del país: mutación resistente hace perder 3.0% del avance de la cura.",
                )),
            )
        )

    bono_urgencia = (
        min(1.0, 1.5 * (muertes_totales / poblacion_total) * 100.0)
        if poblacion_total > 0
        else 0.0
    )
    avance_base = BASE_CURA_ALERTA[_estado.nivel_alerta] + bono_urgencia
    factor_resist = 1.0 - 0.75 * (res_cura / 100.0)

    colapsadas = sum(
        1
        for c in entrada.ciudades
        if c.nombre in CIUDADES_CIENTIFICAS
        and c.poblacion > 0
        and (c.muertos / c.poblacion) > 0.50
    )
    factor_cientifico = 1.0 - 0.15 * colapsadas

    delta_cura = avance_base * factor_resist * factor_cientifico * random.uniform(0.85, 1.15)
    cura_antes = _estado.cura_pct
    _estado.cura_pct = min(100.0, max(0.0, _estado.cura_pct - penalizacion_mutacion + delta_cura))
    _estado.tasa_cura_diaria = delta_cura

    if cura_antes < 100.0 and _estado.cura_pct >= 100.0:
        decisiones.append(
            DecisionPais(
                tipo_medida="cura_completada",
                objetivo="Colombia",
                dia=entrada.dia,
                motivo="El progreso de la cura alcanzó 100.0%",
                noticia=(
                    "¡Los laboratorios del país completaron la cura al 100%! "
                    "Inicia la distribución nacional para erradicar la enfermedad."
                ),
            )
        )


# ---------------------------------------------------------------------------
# Función principal llamada por el motor (y por POST /pais/evaluar)
# ---------------------------------------------------------------------------


def evaluar_dia(entrada: PaisInput) -> PaisOutput:
    """Evalúa un día de la partida y ejecuta la respuesta autónoma del país."""
    poblacion_total = sum(c.poblacion for c in entrada.ciudades)
    infectados_totales = sum(c.infectados for c in entrada.ciudades)
    muertes_totales = sum(c.muertos for c in entrada.ciudades)
    muertes_hoy = max(0, muertes_totales - _estado.muertes_totales_previas)

    # Inicializar resistencia_cura_previa con el valor base del agente en el primer día
    if _estado.resistencia_cura_previa is None:
        _estado.resistencia_cura_previa = entrada.atributos_enfermedad.resistencia_cura

    decisiones: list[DecisionPais] = []

    # 1. Detección inicial
    _evaluar_deteccion(
        entrada, poblacion_total, infectados_totales, muertes_totales, decisiones
    )

    # 2. Nivel de alerta (escalamiento y descenso anti-rebote)
    _evaluar_nivel_alerta(
        entrada,
        poblacion_total,
        infectados_totales,
        muertes_totales,
        muertes_hoy,
        decisiones,
    )

    # 3. Rutas en Neo4j (cierres graduales, retrasos por ciudad, rebeldía y reaperturas)
    rutas_actuales = repositorio.obtener_rutas()
    rutas_actualizadas = _evaluar_rutas(entrada, rutas_actuales, decisiones)

    # 4. Medidas sanitarias específicas del agente y modificadores_contagio
    modificadores = _evaluar_medidas_y_modificadores(entrada, decisiones)

    # 5. Presión social y posible desborde con relajación de rutas
    rutas_actualizadas += _evaluar_presion_social(entrada, rutas_actuales, decisiones)

    # 6. Avance diario de la cura
    _evaluar_cura(entrada, poblacion_total, muertes_totales, decisiones)

    # 7. Actualizar memoria para el día siguiente
    _estado.resistencia_cura_previa = entrada.atributos_enfermedad.resistencia_cura
    _estado.muertes_totales_previas = muertes_totales
    _estado.muertes_diarias_previas = muertes_hoy

    cura_redondeada = round(_estado.cura_pct, 2)
    tasa_redondeada = round(_estado.tasa_cura_diaria, 2)
    presion_redondeada = round(_estado.presion_social, 2)

    # 8. Persistir historial del día y decisiones en PostgreSQL
    repositorio.guardar_historial_dia(
        partida_id=entrada.partida_id,
        dia=entrada.dia,
        detectada=_estado.detectada,
        nivel_alerta=_estado.nivel_alerta,
        cura_pct=cura_redondeada,
        presion_social=presion_redondeada,
    )
    if decisiones:
        repositorio.guardar_decisiones(
            partida_id=entrada.partida_id,
            decisiones=[d.model_dump() for d in decisiones],
        )

    return PaisOutput(
        detectada=_estado.detectada,
        nivel_alerta=_estado.nivel_alerta,
        cura_pct=cura_redondeada,
        tasa_cura_diaria=tasa_redondeada,
        presion_social=presion_redondeada,
        medidas_activas=list(_estado.medidas_activas),
        modificadores_contagio=modificadores,
        rutas_actualizadas=rutas_actualizadas,
        decisiones_dia=decisiones,
    )


def obtener_decisiones(partida_id: int, limit: int = 50) -> list[DecisionPais]:
    """Devuelve el historial de decisiones/noticias del país para una partida."""
    filas = repositorio.obtener_decisiones(partida_id=partida_id, limit=limit)
    return [DecisionPais(**fila) for fila in filas]


def obtener_historial_cura(partida_id: int) -> list[HistorialPaisDia]:
    """Devuelve la evolución diaria de cura, alerta y presión social de una partida."""
    filas = repositorio.obtener_historial_cura(partida_id=partida_id)
    return [HistorialPaisDia(**fila) for fila in filas]
