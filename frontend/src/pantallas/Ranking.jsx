import { useEffect, useState } from "react";
import "./Partidas.css";

const API = "http://localhost:8000";

// Nombre bonito de cada agente
const AGENTES = { virus: "Virus", bacteria: "Bacteria", hongo: "Hongo", parasito: "Parásito" };

// "2026-12-08T22:13:57" -> "08/12/2026" (se corta el texto, sin pasar por Date, para no mover el día por la zona horaria)
function fechaCorta(iso) {
    const [anio, mes, dia] = iso.slice(0, 10).split("-");
    return `${dia}/${mes}/${anio}`;
}

// Top 10 de partidas ganadas (GET /partidas/ranking): menos días primero
function Ranking({ onVolver }) {
    // null = cargando; [] = no hay partidas ganadas
    const [filas, setFilas] = useState(null);
    const [error, setError] = useState(null);

    useEffect(() => {
        fetch(`${API}/partidas/ranking`)
            .then((r) => {
                if (!r.ok) throw new Error();
                return r.json();
            })
            .then((datos) => setFilas(datos))
            .catch(() => setError("No se pudo cargar el ranking. ¿Está corriendo el backend?"));
    }, []);

    return (
        <div className="exp-part-capa">
            <div className="exp-part-hoja exp-part-hoja--ancha">
                <p className="exp-part-org">Registro de casos cerrados · Top 10</p>
                <h1 className="exp-part-titulo exp-part-titulo--chico">Ranking</h1>

                {error && <p className="exp-part-error">{error}</p>}

                {!error && filas === null && <p className="exp-part-nota">Consultando el archivo...</p>}

                {filas !== null && filas.length === 0 && (
                    <p className="exp-part-nota">Todavía no hay partidas ganadas.</p>
                )}

                {filas !== null && filas.length > 0 && (
                    <table className="exp-part-tabla">
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Jugador</th>
                                <th>Enfermedad</th>
                                <th>Agente</th>
                                <th className="exp-part-num">Días</th>
                                <th>Fecha</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filas.map((f) => (
                                <tr key={f.posicion}>
                                    <td>{f.posicion}</td>
                                    <td>{f.jugador}</td>
                                    <td>{f.nombre_enfermedad}</td>
                                    <td>{AGENTES[f.agente] ?? f.agente}</td>
                                    <td className="exp-part-num">{f.dias}</td>
                                    <td>{fechaCorta(f.fecha)}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}

                <div className="exp-part-botones">
                    <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={onVolver}>Volver</button>
                </div>
            </div>
        </div>
    );
}

export default Ranking;
