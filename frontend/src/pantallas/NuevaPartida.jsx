import { useEffect, useState } from "react";
import "./Partidas.css";

const API = "http://localhost:8000";

// Los 4 agentes, con una línea de cómo se comporta cada uno (documentos/pantallas.md)
const AGENTES = [
    { valor: "virus", nombre: "Virus", texto: "Muy contagioso por el aire, síntomas rápidos y muta barato; prefiere el frío. Es fácil de detectar." },
    { valor: "bacteria", nombre: "Bacteria", texto: "Se mueve por el agua; golpea fuerte donde falta agua potable (Quibdó, Buenaventura); prefiere el calor." },
    { valor: "hongo", nombre: "Hongo", texto: "Lento para contagiar, pero muy resistente al ambiente y a la cura; prefiere el calor." },
    { valor: "parasito", nombre: "Parásito", texto: "Viaja en mosquitos; fuerte en tierras cálidas y bajas (menos de 1.800 m), casi invisible al principio." },
];

// Formulario para crear una partida (POST /partidas).
// 201 -> onCreada(partida). 409 o 422 -> se muestra el error dentro del formulario.
function NuevaPartida({ onCreada, onVolver }) {
    const [jugador, setJugador] = useState("");
    const [nombreEnfermedad, setNombreEnfermedad] = useState("");
    const [agente, setAgente] = useState("virus");
    const [ciudad, setCiudad] = useState("");

    const [ciudades, setCiudades] = useState([]);
    const [error, setError] = useState(null);
    const [enviando, setEnviando] = useState(false);

    // Las ciudades salen del mapa, con los nombres exactos (con tildes), ordenadas
    useEffect(() => {
        fetch(`${API}/contagio/mapa`)
            .then((r) => r.json())
            .then((mapa) => {
                const nombres = mapa.ciudades.map((c) => c.nombre).sort((a, b) => a.localeCompare(b, "es"));
                setCiudades(nombres);
                setCiudad(nombres[0] ?? "");
            })
            .catch(() => setError("No se pudieron cargar las ciudades. ¿Está corriendo el backend?"));
    }, []);

    // FastAPI devuelve detail como texto (409) o como lista de errores (422)
    function textoError(detail) {
        if (Array.isArray(detail)) return detail.map((d) => d.msg).join(". ");
        return detail;
    }

    function enviar(evento) {
        evento.preventDefault();
        setEnviando(true);
        setError(null);

        const datos = { jugador, nombre_enfermedad: nombreEnfermedad, agente, ciudad_inicial: ciudad };

        fetch(`${API}/partidas`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(datos),
        })
            .then((r) => r.json().then((cuerpo) => ({ ok: r.ok, cuerpo })))
            .then(({ ok, cuerpo }) => {
                setEnviando(false);
                if (ok) onCreada(cuerpo);
                else setError(textoError(cuerpo.detail));
            })
            .catch(() => {
                setEnviando(false);
                setError("No se pudo conectar con el servidor.");
            });
    }

    return (
        <div className="exp-part-capa">
            <form className="exp-part-hoja" onSubmit={enviar}>
                <p className="exp-part-org">Formulario de registro · Caso nuevo</p>
                <h1 className="exp-part-titulo exp-part-titulo--chico">Nueva partida</h1>

                <label className="exp-part-campo">
                    <span className="exp-part-etiqueta">Nombre del jugador</span>
                    <input className="exp-part-input" value={jugador} onChange={(e) => setJugador(e.target.value)} required />
                </label>

                <label className="exp-part-campo">
                    <span className="exp-part-etiqueta">Nombre de la enfermedad</span>
                    <input className="exp-part-input" value={nombreEnfermedad} onChange={(e) => setNombreEnfermedad(e.target.value)} required />
                </label>

                <fieldset className="exp-part-campo exp-part-agentes">
                    <legend className="exp-part-etiqueta">Tipo de agente</legend>
                    {AGENTES.map((a) => (
                        <label key={a.valor} className={`exp-part-agente ${agente === a.valor ? "exp-part-agente--elegido" : ""}`}>
                            <input type="radio" name="agente" value={a.valor} checked={agente === a.valor} onChange={() => setAgente(a.valor)} />
                            <span>
                                <strong>{a.nombre}</strong>
                                <span className="exp-part-agente-texto">{a.texto}</span>
                            </span>
                        </label>
                    ))}
                </fieldset>

                <label className="exp-part-campo">
                    <span className="exp-part-etiqueta">Ciudad del paciente cero</span>
                    <select className="exp-part-input" value={ciudad} onChange={(e) => setCiudad(e.target.value)} required>
                        {ciudades.map((c) => (
                            <option key={c} value={c}>{c}</option>
                        ))}
                    </select>
                </label>

                {error && <p className="exp-part-error">{error}</p>}

                <div className="exp-part-botones exp-part-botones--fila">
                    <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={onVolver}>Volver</button>
                    <button type="submit" className="exp-part-btn" disabled={enviando || ciudades.length === 0}>
                        {enviando ? "Registrando..." : "Empezar partida"}
                    </button>
                </div>
            </form>
        </div>
    );
}

export default NuevaPartida;
