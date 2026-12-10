import { useEffect, useMemo, useRef, useState } from "react";
import "./PanelEvolucion.css";

const API_BASE = "http://localhost:8000";

const SELECTOR_RESUMEN = ".exp-cont-carpeta-wrap";

const NOMBRE_ATRIBUTO = {
    infectividad: "Infectividad",
    transmision_aire: "Transmisión por aire",
    transmision_agua: "Transmisión por agua",
    transmision_vector: "Transmisión por vector",
    transmision_contacto: "Transmisión por contacto",
    resistencia_ambiental: "Resistencia ambiental",
    resistencia_cura: "Resistencia a la cura",
    letalidad: "Letalidad",
    rapidez_sintomas: "Rapidez de síntomas",
    visibilidad: "Visibilidad",
    velocidad_mutacion: "Velocidad de mutación",
};

function nombreAtributo(codigo) {
    return NOMBRE_ATRIBUTO[codigo] ?? String(codigo).replaceAll("_", " ");
}

function signo(n) {
    return n > 0 ? `+${n}` : `${n}`;
}

/* ---------- Normalizadores ----------
 * No conozco la forma exacta de /evolucion ni de /puntos/historial, así que
 * estos helpers prueban varios nombres. Si algún campo no coincide con tu
 * API, se ajusta aquí y el resto del componente no cambia. */

function aLista(datos, claves) {
    if (Array.isArray(datos)) return datos;
    for (const clave of claves) {
        if (Array.isArray(datos?.[clave])) return datos[clave];
    }
    return [];
}

function normalizarEfectos(m) {
    const crudo = m.efectos ?? m.modifica ?? [];
    if (Array.isArray(crudo)) {
        return crudo.map((e) => ({
            atributo: e.atributo ?? e.codigo ?? e.nombre,
            delta: Number(e.variacion ?? e.delta ?? 0),
        }));
    }
    if (crudo && typeof crudo === "object") {
        return Object.entries(crudo).map(([atributo, delta]) => ({
            atributo,
            delta: Number(delta),
        }));
    }
    return [];
}

function agruparEvolucionPorDia(datos, efectosPorCodigo = {}) {
    const lista = aLista(datos, ["pasos"]).map((p) => ({
        dia: Number(p.dia ?? 0),
        codigo: p.codigo,
        nombre: p.nombre ?? p.codigo,
        costo: p.costo_pagado ?? null,
        efectos: efectosPorCodigo[p.codigo] ?? [],
    }));

    const porDia = new Map();
    for (const m of lista) {
        if (!porDia.has(m.dia)) porDia.set(m.dia, []);
        porDia.get(m.dia).push(m);
    }
    return [...porDia.entries()]
        .sort((a, b) => b[0] - a[0])
        .map(([dia, mutaciones]) => ({ dia, mutaciones }));
}

function normalizarHistorial(datos) {
    return aLista(datos, [])
        .map((h) => ({
            dia: Number(h.dia ?? 0),
            ganados: Number(h.puntos_ganados ?? 0),
            gastados: Number(h.puntos_gastados ?? 0),
            saldo: h.puntos_disponibles ?? null,
        }))
        .sort((a, b) => b.dia - a.dia);
}

async function pedir(url) {
    const resp = await fetch(url);
    if (!resp.ok) {
        let detalle = `Error ${resp.status}`;
        try {
            const cuerpo = await resp.json();
            if (typeof cuerpo?.detail === "string") detalle = cuerpo.detail;
        } catch {
            // sin JSON
        }
        throw new Error(detalle);
    }
    return resp.json();
}

function PanelEvolucion({ estado }) {
    const [minimizado, setMinimizado] = useState(true);
    const [tab, setTab] = useState("evolucion");
    const [evolucion, setEvolucion] = useState([]);
    const [historial, setHistorial] = useState([]);
    const [cargando, setCargando] = useState(false);
    const [error, setError] = useState(null);
    const [saldoActual, setSaldoActual] = useState(null);

    const carpetaRef = useRef(null);
    const [escala, setEscala] = useState(1);
    const [altoMax, setAltoMax] = useState(null);

    const hayEstado = Boolean(estado);
    const diaActual = estado?.dia ?? 0;

    // Refresca al cargar y cada vez que cambia el día.
    useEffect(() => {
        if (!hayEstado) return;
        let cancelado = false;

        async function sincronizar() {
            setCargando(true);
            setError(null);
            try {
                const partida = await pedir(`${API_BASE}/partidas/en-curso`);
                const base = `${API_BASE}/mutaciones/enfermedades/${String(partida.id)}`;
                const [datosEvolucion, datosHistorial, datosEnfermedad] =
                    await Promise.all([
                        pedir(`${base}/evolucion`),
                        pedir(`${base}/puntos/historial`),
                        pedir(base),
                    ]);
                if (cancelado) return;

                const efectosPorCodigo = {};
                for (const m of datosEnfermedad?.mutaciones_adquiridas ?? []) {
                    efectosPorCodigo[m.codigo] = normalizarEfectos(m);
                }

                setEvolucion(agruparEvolucionPorDia(datosEvolucion, efectosPorCodigo));
                setHistorial(normalizarHistorial(datosHistorial));
                setSaldoActual(datosEnfermedad?.puntos ?? null);
            } catch (e) {
                if (!cancelado) setError(e.message);
            } finally {
                if (!cancelado) setCargando(false);
            }
        }

        sincronizar();
        return () => {
            cancelado = true;
        };
    }, [hayEstado, diaActual]);

    // Se encoge con el zoom y no sube sobre el panel de "Avance del contagio".
    useEffect(() => {
        if (!hayEstado) return;

        function ajustar() {
            const s = Math.min(
                1,
                Math.max(
                    0.55,
                    Math.min(window.innerWidth / 1400, window.innerHeight / 800)
                )
            );
            setEscala(s);

            const resumen = document.querySelector(SELECTOR_RESUMEN);
            const piso = resumen ? resumen.getBoundingClientRect().bottom + 12 : 80;
            // 66 = distancia al borde inferior; 26 = alto aproximado de la pestaña
            const libre = window.innerHeight - 66 - piso;
            setAltoMax(Math.min(360, Math.max(120, libre / s - 26)));
        }

        ajustar();
        window.addEventListener("resize", ajustar);
        const resumen = document.querySelector(SELECTOR_RESUMEN);
        const observador = resumen ? new ResizeObserver(ajustar) : null;
        if (observador) observador.observe(resumen);

        return () => {
            window.removeEventListener("resize", ajustar);
            if (observador) observador.disconnect();
        };
    }, [hayEstado, minimizado]);

    const totalMutaciones = useMemo(
        () => evolucion.reduce((acc, d) => acc + d.mutaciones.length, 0),
        [evolucion]
    );

    if (!estado) {
        return null;
    }

    return (
        <div className="exp-evo-capa" aria-label="Expediente de evolución">
            <aside
                ref={carpetaRef}
                className={`exp-evo-carpeta ${minimizado ? "exp-evo-carpeta--minimizado" : ""
                    }`}
                style={{ transform: `scale(${escala})`, transformOrigin: "bottom left" }}
            >
                {!minimizado && (
                    <div
                        className="exp-evo-hoja"
                        style={{ maxHeight: altoMax ?? undefined }}
                    >
                        <div className="exp-evo-tabs">
                            <button
                                type="button"
                                className={`exp-evo-tab ${tab === "evolucion" ? "exp-evo-tab--activo" : ""
                                    }`}
                                onClick={() => setTab("evolucion")}
                            >
                                Evolución ({totalMutaciones})
                            </button>
                            <button
                                type="button"
                                className={`exp-evo-tab ${tab === "puntos" ? "exp-evo-tab--activo" : ""
                                    }`}
                                onClick={() => setTab("puntos")}
                            >
                                Puntos ({historial.length})
                            </button>
                        </div>

                        <div className="exp-evo-cuerpo">
                            {error && (
                                <p className="exp-evo-aviso" role="alert">
                                    No se pudo cargar: {error}
                                </p>
                            )}

                            {cargando && evolucion.length === 0 && historial.length === 0 && (
                                <p className="exp-evo-nota-vacia">Abriendo expediente…</p>
                            )}

                            {tab === "evolucion" &&
                                (evolucion.length === 0 ? (
                                    <p className="exp-evo-nota-vacia">
                                        Aún no hay mutaciones adquiridas.
                                    </p>
                                ) : (
                                    evolucion.map((grupo) => (
                                        <section key={grupo.dia} className="exp-evo-dia">
                                            <h3 className="exp-evo-dia-titulo">Día {grupo.dia}</h3>
                                            {grupo.mutaciones.map((m) => (
                                                <div key={m.codigo} className="exp-evo-item">
                                                    <div className="exp-evo-item-top">
                                                        <span className="exp-evo-item-nombre">
                                                            {m.nombre}
                                                        </span>
                                                        {m.costo != null && (
                                                            <span className="exp-evo-item-costo">
                                                                {m.costo} pts
                                                            </span>
                                                        )}
                                                    </div>
                                                    {m.efectos.length > 0 && (
                                                        <span className="exp-evo-efectos">
                                                            {m.efectos
                                                                .map(
                                                                    (ef) =>
                                                                        `${signo(ef.delta)} ${nombreAtributo(
                                                                            ef.atributo
                                                                        )}`
                                                                )
                                                                .join(" · ")}
                                                        </span>
                                                    )}
                                                </div>
                                            ))}
                                        </section>
                                    ))
                                ))}

                            {tab === "puntos" && (
                                <>
                                    {saldoActual != null && (
                                        <p
                                            className="exp-evo-aviso"
                                            style={{ color: "inherit", borderLeftColor: "var(--sello)" }}
                                        >
                                            Saldo actual: {saldoActual} pts
                                        </p>
                                    )}
                                    {historial.length === 0 ? (
                                        <p className="exp-evo-nota-vacia">Aún no hay movimientos de puntos.</p>
                                    ) : (
                                        <ul className="exp-evo-lista">
                                            {historial.map((h) => (
                                                <li key={h.dia} className="exp-evo-movimiento">
                                                    <span className="exp-evo-movimiento-dia">Día {h.dia}</span>
                                                    <span className="exp-evo-movimiento-motivo">
                                                        +{h.ganados} ganados · −{h.gastados} gastados
                                                    </span>
                                                    <span className="exp-evo-movimiento-cambio">
                                                        {h.saldo != null ? `${h.saldo} pts` : ""}
                                                    </span>
                                                </li>
                                            ))}
                                        </ul>
                                    )}
                                </>
                            )}
                        </div>
                    </div>
                )}

                <div className="exp-evo-pestana">
                    <span>Evolución · Día {diaActual}</span>
                    <button
                        type="button"
                        className="exp-evo-pestana-btn"
                        onClick={() => setMinimizado((v) => !v)}
                        title={minimizado ? "Abrir expediente" : "Guardar expediente"}
                        aria-label={minimizado ? "Abrir expediente" : "Guardar expediente"}
                    >
                        {minimizado ? "+" : "−"}
                    </button>
                </div>
            </aside>
        </div>
    );
}

export default PanelEvolucion;