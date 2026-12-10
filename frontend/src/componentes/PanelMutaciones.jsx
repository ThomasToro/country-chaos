import { useCallback, useEffect, useMemo, useState } from "react";
import "./PanelMutaciones.css";

const API_BASE = "http://localhost:8000";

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

/* ---------- Normalizadores ----------
 * El backend puede devolver listas u objetos según el endpoint; estos helpers
 * absorben las dos formas */

function aLista(datos) {
    if (Array.isArray(datos)) return datos;
    if (Array.isArray(datos?.mutaciones)) return datos.mutaciones;
    if (Array.isArray(datos?.disponibles)) return datos.disponibles;
    return [];
}

function normalizarAtributos(atributos) {
    if (Array.isArray(atributos)) {
        return atributos.map((a) => ({
            codigo: a.codigo ?? a.nombre ?? a.atributo,
            valor: Number(a.valor ?? 0),
        }));
    }
    if (atributos && typeof atributos === "object") {
        return Object.entries(atributos).map(([codigo, valor]) => ({
            codigo,
            valor: Number(valor),
        }));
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

function normalizarAdquirida(m) {
    if (typeof m === "string") return { codigo: m, nombre: m };
    return {
        codigo: m.codigo,
        nombre: m.nombre ?? m.codigo,
        dia: m.dia ?? null,
        costo: m.costo_pagado ?? m.costo ?? null,
    };
}

function signo(delta) {
    return delta > 0 ? `+${delta}` : `${delta}`;
}

async function pedir(url, opciones) {
    const resp = await fetch(url, opciones);
    let cuerpo = null;
    try {
        cuerpo = await resp.json();
    } catch {
        // respuesta sin JSON
    }
    if (!resp.ok) {
        const detalle = cuerpo?.detail;
        const texto =
            typeof detalle === "string"
                ? detalle
                : Array.isArray(detalle)
                    ? detalle.map((d) => d.msg).join("; ")
                    : `Error ${resp.status}`;
        throw new Error(texto);
    }
    return cuerpo;
}

function PanelMutaciones({ estado }) {
    const [minimizado, setMinimizado] = useState(false);
    const [tab, setTab] = useState("disponibles");
    const [soloAsequibles, setSoloAsequibles] = useState(false);

    const [partidaId, setPartidaId] = useState(null);
    const [enfermedad, setEnfermedad] = useState(null);
    const [disponibles, setDisponibles] = useState([]);
    const [cargando, setCargando] = useState(false);
    const [errorCarga, setErrorCarga] = useState(null);

    const [confirmando, setConfirmando] = useState(null);
    const [comprando, setComprando] = useState(null);
    const [mensaje, setMensaje] = useState(null);

    const hayEstado = Boolean(estado);
    const diaActual = estado?.dia ?? 0;

    const cargarDatos = useCallback(async (id) => {
        const base = `${API_BASE}/mutaciones/enfermedades/${id}`;
        const [datosEnfermedad, datosDisponibles] = await Promise.all([
            pedir(base),
            pedir(`${base}/disponibles`),
        ]);
        setEnfermedad(datosEnfermedad);
        setDisponibles(aLista(datosDisponibles));
    }, []);

    // Refresca al cargar y cada vez que cambia el día.
    useEffect(() => {
        if (!hayEstado) return;

        let cancelado = false;

        async function sincronizar() {
            setCargando(true);
            setErrorCarga(null);
            try {
                const partida = await pedir(`${API_BASE}/partidas/en-curso`);
                if (cancelado) return;
                const id = String(partida.id);
                setPartidaId(id);
                await cargarDatos(id);
            } catch (e) {
                if (!cancelado) setErrorCarga(e.message);
            } finally {
                if (!cancelado) setCargando(false);
            }
        }

        sincronizar();
        return () => {
            cancelado = true;
        };
    }, [hayEstado, diaActual, cargarDatos]);

    const puntos = Number(
        enfermedad?.puntos_disponibles ?? enfermedad?.puntos ?? 0
    );

    const atributos = useMemo(
        () => normalizarAtributos(enfermedad?.atributos),
        [enfermedad]
    );

    const adquiridas = useMemo(
        () =>
            aLista(
                enfermedad?.mutaciones_adquiridas ??
                enfermedad?.adquiridas ??
                enfermedad?.mutaciones_compradas
            ).map(normalizarAdquirida),
        [enfermedad]
    );

    const mutacionesVisibles = useMemo(() => {
        const lista = disponibles
            .map((m) => ({
                codigo: m.codigo,
                nombre: m.nombre ?? m.codigo,
                costo: Number(m.costo_final ?? m.costo ?? 0),
                efectos: normalizarEfectos(m),
            }))
            .sort((a, b) => a.costo - b.costo);
        return soloAsequibles ? lista.filter((m) => m.costo <= puntos) : lista;
    }, [disponibles, soloAsequibles, puntos]);

    async function comprar(mutacion) {
        if (!partidaId) return;
        setComprando(mutacion.codigo);
        setMensaje(null);
        try {
            await pedir(`${API_BASE}/mutaciones/enfermedades/${partidaId}/comprar`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ codigo: mutacion.codigo, dia: diaActual }),
            });
            setMensaje({
                tipo: "ok",
                texto: `${mutacion.nombre} adquirida. Se aplica desde el día ${diaActual + 1
                    }.`,
            });
            await cargarDatos(partidaId);
        } catch (e) {
            setMensaje({ tipo: "error", texto: e.message });
        } finally {
            setComprando(null);
            setConfirmando(null);
        }
    }

    if (!estado) {
        return null;
    }

    return (
        <div className="exp-mut-capa" aria-label="Expediente de mutaciones">
            <aside
                className={`exp-mut-carpeta ${minimizado ? "exp-mut-carpeta--minimizado" : ""
                    }`}
            >
                <div className="exp-mut-pestana">
                    <span>Mutaciones · Día {diaActual}</span>
                    <button
                        type="button"
                        className="exp-mut-pestana-btn"
                        onClick={() => setMinimizado((v) => !v)}
                        title={minimizado ? "Abrir expediente" : "Guardar expediente"}
                        aria-label={minimizado ? "Abrir expediente" : "Guardar expediente"}
                    >
                        {minimizado ? "+" : "−"}
                    </button>
                </div>

                {!minimizado && (
                    <div className="exp-mut-hoja">
                        <div className="exp-mut-hoja-header">
                            <div className="exp-mut-doc-meta">
                                <span className="exp-mut-doc-org">Laboratorio de evolución</span>
                                <h2 className="exp-mut-doc-titulo">Árbol de mutaciones</h2>
                            </div>
                            <span className="exp-mut-sello" aria-label="Puntos disponibles">
                                {puntos} pts
                            </span>
                        </div>

                        {errorCarga && (
                            <p className="exp-mut-aviso exp-mut-aviso--error" role="alert">
                                No se pudo cargar el expediente: {errorCarga}
                            </p>
                        )}

                        {mensaje && (
                            <p
                                className={`exp-mut-aviso exp-mut-aviso--${mensaje.tipo}`}
                                role={mensaje.tipo === "error" ? "alert" : "status"}
                            >
                                {mensaje.texto}
                            </p>
                        )}

                        <div className="exp-mut-tabs">
                            {[
                                ["disponibles", `Disponibles (${disponibles.length})`],
                                ["atributos", "Atributos"],
                                ["adquiridas", `Adquiridas (${adquiridas.length})`],
                            ].map(([clave, texto]) => (
                                <button
                                    key={clave}
                                    type="button"
                                    className={`exp-mut-tab ${tab === clave ? "exp-mut-tab--activo" : ""
                                        }`}
                                    onClick={() => setTab(clave)}
                                >
                                    {texto}
                                </button>
                            ))}
                        </div>

                        <div className="exp-mut-cuerpo">
                            {cargando && !enfermedad && (
                                <p className="exp-mut-nota-vacia">Abriendo expediente…</p>
                            )}

                            {tab === "disponibles" && (
                                <div className="exp-mut-seccion">
                                    <label className="exp-mut-filtro">
                                        <input
                                            type="checkbox"
                                            checked={soloAsequibles}
                                            onChange={(e) => setSoloAsequibles(e.target.checked)}
                                        />
                                        Solo las que alcanzo a pagar
                                    </label>

                                    {mutacionesVisibles.length === 0 ? (
                                        <p className="exp-mut-nota-vacia">
                                            {disponibles.length === 0
                                                ? "No hay mutaciones disponibles por ahora."
                                                : "Ninguna mutación está al alcance de tus puntos."}
                                        </p>
                                    ) : (
                                        <ul className="exp-mut-lista">
                                            {mutacionesVisibles.map((m) => {
                                                const alcanza = m.costo <= puntos;
                                                const enConfirmacion = confirmando === m.codigo;
                                                const ocupada = comprando === m.codigo;
                                                return (
                                                    <li
                                                        key={m.codigo}
                                                        className={`exp-mut-tarjeta ${alcanza ? "" : "exp-mut-tarjeta--cara"
                                                            }`}
                                                    >
                                                        <div className="exp-mut-tarjeta-top">
                                                            <span className="exp-mut-tarjeta-nombre">
                                                                {m.nombre}
                                                            </span>
                                                            <span className="exp-mut-tarjeta-costo">
                                                                {m.costo} pts
                                                            </span>
                                                        </div>
                                                        <span className="exp-mut-tarjeta-codigo">
                                                            {m.codigo}
                                                        </span>

                                                        {m.efectos.length > 0 && (
                                                            <ul className="exp-mut-efectos">
                                                                {m.efectos.map((ef) => (
                                                                    <li key={`${m.codigo}-${ef.atributo}`}>
                                                                        <span className="exp-mut-efecto-delta">
                                                                            {signo(ef.delta)}
                                                                        </span>{" "}
                                                                        {nombreAtributo(ef.atributo)}
                                                                    </li>
                                                                ))}
                                                            </ul>
                                                        )}

                                                        <div className="exp-mut-acciones">
                                                            {enConfirmacion ? (
                                                                <>
                                                                    <button
                                                                        type="button"
                                                                        className="exp-mut-btn exp-mut-btn--primario"
                                                                        disabled={ocupada}
                                                                        onClick={() => comprar(m)}
                                                                    >
                                                                        {ocupada
                                                                            ? "Comprando…"
                                                                            : `Confirmar (${m.costo} pts)`}
                                                                    </button>
                                                                    <button
                                                                        type="button"
                                                                        className="exp-mut-btn"
                                                                        disabled={ocupada}
                                                                        onClick={() => setConfirmando(null)}
                                                                    >
                                                                        Cancelar
                                                                    </button>
                                                                </>
                                                            ) : (
                                                                <button
                                                                    type="button"
                                                                    className="exp-mut-btn"
                                                                    disabled={!alcanza || comprando !== null}
                                                                    onClick={() => {
                                                                        setMensaje(null);
                                                                        setConfirmando(m.codigo);
                                                                    }}
                                                                >
                                                                    {alcanza
                                                                        ? "Comprar"
                                                                        : `Faltan ${m.costo - puntos} pts`}
                                                                </button>
                                                            )}
                                                        </div>
                                                    </li>
                                                );
                                            })}
                                        </ul>
                                    )}
                                </div>
                            )}

                            {tab === "atributos" && (
                                <div className="exp-mut-seccion">
                                    {atributos.length === 0 ? (
                                        <p className="exp-mut-nota-vacia">Sin atributos registrados.</p>
                                    ) : (
                                        atributos.map((a) => {
                                            const valor = Math.min(100, Math.max(0, a.valor));
                                            return (
                                                <div key={a.codigo} className="exp-mut-atributo">
                                                    <div className="exp-mut-atributo-top">
                                                        <span className="exp-mut-atributo-lbl">
                                                            {nombreAtributo(a.codigo)}
                                                        </span>
                                                        <span className="exp-mut-atributo-val">
                                                            {a.valor} / 100
                                                        </span>
                                                    </div>
                                                    <div
                                                        className="exp-mut-regla"
                                                        role="progressbar"
                                                        aria-label={nombreAtributo(a.codigo)}
                                                        aria-valuenow={valor}
                                                        aria-valuemin={0}
                                                        aria-valuemax={100}
                                                    >
                                                        <div
                                                            className="exp-mut-regla-fill"
                                                            style={{ width: `${valor}%` }}
                                                        />
                                                    </div>
                                                </div>
                                            );
                                        })
                                    )}
                                </div>
                            )}

                            {tab === "adquiridas" && (
                                <div className="exp-mut-seccion">
                                    {adquiridas.length === 0 ? (
                                        <p className="exp-mut-nota-vacia">
                                            Aún no has adquirido ninguna mutación.
                                        </p>
                                    ) : (
                                        <ul className="exp-mut-lista">
                                            {adquiridas.map((m) => (
                                                <li key={m.codigo} className="exp-mut-tarjeta">
                                                    <div className="exp-mut-tarjeta-top">
                                                        <span className="exp-mut-tarjeta-nombre">
                                                            <span className="exp-mut-check">[✓]</span>
                                                            {m.nombre}
                                                        </span>
                                                        {m.dia != null && (
                                                            <span className="exp-mut-tarjeta-costo">
                                                                Día {m.dia}
                                                            </span>
                                                        )}
                                                    </div>
                                                    <span className="exp-mut-tarjeta-codigo">
                                                        {m.codigo}
                                                        {m.costo != null ? ` · ${m.costo} pts` : ""}
                                                    </span>
                                                </li>
                                            ))}
                                        </ul>
                                    )}
                                </div>
                            )}
                        </div>
                    </div>
                )}
            </aside>
        </div>
    );
}

export default PanelMutaciones;