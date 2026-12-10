import { useEffect, useState } from "react";
import "./Partidas.css";

const API = "http://localhost:8000";

// Menú principal.
// Al abrirse pregunta si hay una partida en curso (GET /partidas/en-curso):
//   200 -> muestra "Continuar partida"
//   404 -> no lo muestra
function Menu({ onNueva, onContinuar, onRanking, onHistoria }) {
    // La partida activa o pausada; null si no hay ninguna
    const [enCurso, setEnCurso] = useState(null);
    const [mensaje, setMensaje] = useState(null);
    const [cargando, setCargando] = useState(false);

    useEffect(() => {
        fetch(`${API}/partidas/en-curso`)
            .then((r) => (r.ok ? r.json() : null)) // 404 = no hay partida en curso
            .then((partida) => setEnCurso(partida))
            .catch(() => setMensaje("No se pudo conectar con el servidor."));
    }, []);

    // Si la partida está pausada, primero se reanuda y luego se entra al juego
    function continuar() {
        if (enCurso.estado !== "pausada") {
            onContinuar(enCurso);
            return;
        }

        setCargando(true);
        fetch(`${API}/partidas/${enCurso.id}/reanudar`, { method: "POST" })
            .then((r) => r.json().then((datos) => ({ ok: r.ok, datos })))
            .then(({ ok, datos }) => {
                setCargando(false);
                if (ok) onContinuar(datos);
                else setMensaje(datos.detail);
            })
            .catch(() => {
                setCargando(false);
                setMensaje("No se pudo conectar con el servidor.");
            });
    }

    return (
        <div className="exp-part-capa">
            <div className="exp-part-hoja exp-part-hoja--menu">
                <p className="exp-part-org">Expediente epidemiológico · Archivo reservado</p>
                <h1 className="exp-part-titulo">Country Chaos</h1>
                <span className="exp-part-sello">Confidencial</span>

                <div className="exp-part-botones">
                    {enCurso && (
                        <button type="button" className="exp-part-btn" onClick={continuar} disabled={cargando}>
                            Continuar partida
                            <span className="exp-part-btn-nota">
                                {enCurso.nombre_enfermedad} · día {enCurso.dia_actual}
                                {enCurso.estado === "pausada" ? " · pausada" : ""}
                            </span>
                        </button>
                    )}
                    {/* Solo un botón negro: "Continuar partida" si hay una en curso; si no, "Nueva partida" */}
                    <button type="button" className={enCurso ? "exp-part-btn exp-part-btn--claro" : "exp-part-btn"} onClick={onNueva}>
                        Nueva partida
                    </button>
                    <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={onRanking}>Ranking</button>
                    <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={onHistoria}>Historia</button>
                </div>

                {mensaje && <p className="exp-part-error">{mensaje}</p>}
            </div>
        </div>
    );
}

export default Menu;
