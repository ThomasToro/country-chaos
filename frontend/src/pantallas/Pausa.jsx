import { useEffect, useState } from "react";
import "./Partidas.css";

const API = "http://localhost:8000";

// Hace un POST y devuelve { ok, datos } con el JSON de la respuesta
function postJson(url, cuerpo) {
    const opciones = { method: "POST" };
    if (cuerpo) {
        opciones.headers = { "Content-Type": "application/json" };
        opciones.body = JSON.stringify(cuerpo);
    }
    return fetch(url, opciones).then((r) => r.json().then((datos) => ({ ok: r.ok, status: r.status, datos })));
}

// Overlay de pausa, encima del juego.
// Al abrirse pausa la partida (POST /partidas/{id}/pausar).
function Pausa({ partidaId, onReanudar, onAbandonar, onMenu }) {
    const [error, setError] = useState(null);
    const [ocupado, setOcupado] = useState(false);
    // true = se está mostrando la pregunta "¿Seguro?" antes de abandonar
    const [confirmando, setConfirmando] = useState(false);

    useEffect(() => {
        postJson(`${API}/partidas/${partidaId}/pausar`)
            .then(({ ok, status, datos }) => {
                if (ok) return;
                // 409 puede ser porque ya estaba pausada (por ejemplo, React monta dos veces en desarrollo).
                // Eso no es un error: se confirma leyendo la partida.
                if (status === 409) {
                    return fetch(`${API}/partidas/${partidaId}`)
                        .then((r) => r.json())
                        .then((partida) => {
                            if (partida.estado !== "pausada") setError(datos.detail);
                        });
                }
                setError(datos.detail);
            })
            .catch(() => setError("No se pudo conectar con el servidor."));
    }, [partidaId]);

    function reanudar() {
        setOcupado(true);
        setError(null);
        postJson(`${API}/partidas/${partidaId}/reanudar`)
            .then(({ ok, datos }) => {
                setOcupado(false);
                if (ok) onReanudar();
                else setError(datos.detail);
            })
            .catch(() => {
                setOcupado(false);
                setError("No se pudo conectar con el servidor.");
            });
    }

    function abandonar() {
        setOcupado(true);
        setError(null);
        postJson(`${API}/partidas/${partidaId}/terminar`, { resultado: "perdida" })
            .then(({ ok, datos }) => {
                setOcupado(false);
                if (ok) onAbandonar(datos);
                else {
                    setError(datos.detail);
                    setConfirmando(false);
                }
            })
            .catch(() => {
                setOcupado(false);
                setError("No se pudo conectar con el servidor.");
            });
    }

    return (
        <div className="exp-part-capa exp-part-capa--overlay">
            <div className="exp-part-hoja exp-part-hoja--menu">
                <p className="exp-part-org">Expediente en espera · Caso {partidaId}</p>
                <h1 className="exp-part-titulo exp-part-titulo--chico">Partida en pausa</h1>
                <span className="exp-part-sello">Pausa</span>

                {!confirmando && (
                    <div className="exp-part-botones">
                        <button type="button" className="exp-part-btn" onClick={reanudar} disabled={ocupado}>Reanudar</button>
                        <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={onMenu} disabled={ocupado}>Volver al menú</button>
                        <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={() => setConfirmando(true)} disabled={ocupado}>Abandonar</button>
                    </div>
                )}

                {confirmando && (
                    <div className="exp-part-confirmar">
                        <p className="exp-part-confirmar-texto">¿Seguro? La partida contará como perdida.</p>
                        <div className="exp-part-botones exp-part-botones--fila">
                            <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={() => setConfirmando(false)} disabled={ocupado}>Cancelar</button>
                            <button type="button" className="exp-part-btn exp-part-btn--peligro" onClick={abandonar} disabled={ocupado}>Sí, abandonar</button>
                        </div>
                    </div>
                )}

                {error && <p className="exp-part-error">{error}</p>}
            </div>
        </div>
    );
}

export default Pausa;
