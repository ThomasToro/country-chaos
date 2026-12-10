import { useState } from "react";
import "./Contagio.css";

// Panel de resumen de la partida, con el mismo estilo "expediente" del panel del país.
// Está dividido en piezas pequeñas; cada una muestra una sola cosa:
//   Cifras       -> población, sanos, infectados y muertos
//   BarraCura    -> progreso de la cura
//   Leyenda      -> qué significa cada color del mapa
//   BotonAvanzar -> avanza un día (y muestra el error si lo hay)


// Texto del sello según el nivel de alerta del país
const SELLO_ALERTA = {
    desapercibido: "SIN NOVEDAD",
    bajo_riesgo: "VIGILANCIA",
    potencialmente_peligroso: "ALERTA ALTA",
    crisis_total: "CRISIS TOTAL",
};

// Los mismos colores que usa MapaJuego para las ciudades
const LEYENDA_CIUDADES = [
    { color: "gray", texto: "Sin casos" },
    { color: "green", texto: "Menos de 1%" },
    { color: "yellow", texto: "1% a 5%" },
    { color: "orange", texto: "5% a 15%" },
    { color: "red", texto: "Más de 15%" },
    { color: "black", texto: "Aniquilada" },
];

// Los mismos colores y trazos que usa MapaJuego para las rutas
const LEYENDA_RUTAS = [
    { color: "#1565c0", trazo: "solid", texto: "Abierta" },
    { color: "#64b5f6", trazo: "dashed", texto: "Restringida" },
    { color: "#90a4ae", trazo: "dotted", texto: "Casi cerrada" },
];


// Suma un dato (sanos, infectados...) de todas las ciudades
function sumar(ciudades, dato){
    return ciudades.reduce((suma, ciudad) => suma + ciudad[dato], 0)
}


function PanelResumen({estado, onAvanzar, deshabilitado, mensaje}){

    // Para guardar (minimizar) o abrir el panel
    const [minimizado, setMinimizado] = useState(false)

    const dia= estado?.dia ?? 0
    const alerta= estado?.pais?.nivel_alerta ?? "desapercibido"

    // Si está minimizado, la carpeta ocupa solo lo que mide la pestaña
    const clase_carpeta= minimizado ? "exp-cont-carpeta-wrap exp-cont-carpeta-wrap--minimizado" : "exp-cont-carpeta-wrap"

    return <div className={`exp-cont-capa exp-cont-capa--${alerta}`}>
        <aside className={clase_carpeta}>

            {/* Pestaña de la carpeta, con el botón para minimizar */}
            <div className="exp-cont-pestana">
                <span>INF. EPIDEMIOLÓGICO · DÍA {dia}</span>
                <button type="button" className="exp-cont-pestana-btn" onClick={() => setMinimizado(!minimizado)}>
                    {minimizado ? "+" : "−"}
                </button>
            </div>

            {/* Hoja con el contenido (no se muestra si está minimizado) */}
            {!minimizado && <div className="exp-cont-hoja">

                {estado==null
                    ? <p className="exp-cont-nota-vacia">Sin partida activa.</p>
                    : <DatosPartida estado={estado} alerta={alerta} />}

                <BotonAvanzar onAvanzar={onAvanzar} deshabilitado={deshabilitado} mensaje={mensaje} />
            </div>}

        </aside>
    </div>
}


// Todo lo que se muestra cuando hay una partida
function DatosPartida({estado, alerta}){

    const ciudades= estado.ciudades

    // Ciudades que tienen al menos un infectado
    const ciudades_infectadas= ciudades.filter(c => c.infectados > 0).length

    // El progreso de la cura lo calcula el país
    const cura= estado.pais?.cura_pct ?? 0

    return <>
        {/* Encabezado: título y sello de alerta */}
        <div className="exp-cont-hoja-header">
            <div className="exp-cont-doc-meta">
                <span className="exp-cont-doc-org">Agente: {estado.agente}</span>
                <h2 className="exp-cont-doc-titulo">Avance del Contagio</h2>
            </div>
            <span className="exp-cont-sello">{SELLO_ALERTA[alerta]}</span>
        </div>

        <Cifras ciudades={ciudades} />

        <div className="exp-cont-campo">
            <div className="exp-cont-campo-top">
                <span className="exp-cont-campo-lbl">Ciudades infectadas</span>
                <span className="exp-cont-campo-val">{ciudades_infectadas} / {ciudades.length}</span>
            </div>
        </div>

        <BarraCura cura={cura} />

        <Leyenda />
    </>
}


// Tabla de 2x2 con los totales del país
function Cifras({ciudades}){
    return <div className="exp-cont-tabla">
        <Celda etiqueta="Población" valor={sumar(ciudades, "poblacion")} />
        <Celda etiqueta="Sanos" valor={sumar(ciudades, "sanos")} />
        <Celda etiqueta="Infectados" valor={sumar(ciudades, "infectados")} />
        <Celda etiqueta="Muertos" valor={sumar(ciudades, "muertos")} />
    </div>
}


// Una casilla de la tabla: etiqueta arriba y número abajo
function Celda({etiqueta, valor}){
    return <div className="exp-cont-celda">
        <span className="exp-cont-celda-lbl">{etiqueta}</span>
        <span className="exp-cont-celda-val">{valor.toLocaleString("es-CO")}</span>
    </div>
}


// Barra que se llena de 0% a 100% según el avance de la cura
function BarraCura({cura}){
    return <div className="exp-cont-campo">
        <div className="exp-cont-campo-top">
            <span className="exp-cont-campo-lbl">Progreso de la cura</span>
            <span className="exp-cont-campo-val">{cura.toFixed(1)}%</span>
        </div>
        <div className="exp-cont-regla-track">
            <div className="exp-cont-regla-fill" style={{ width: `${cura}%` }} />
        </div>
    </div>
}


// Explica los colores de las ciudades y de las rutas del mapa
function Leyenda(){
    return <div className="exp-cont-campo">
        <div className="exp-cont-campo-top">
            <span className="exp-cont-campo-lbl">Ciudades (% infectados)</span>
        </div>
        <div className="exp-cont-leyenda">
            {LEYENDA_CIUDADES.map(item => (
                <span key={item.texto} className="exp-cont-leyenda-item">
                    <span className="exp-cont-punto" style={{ background: item.color }} />
                    {item.texto}
                </span>
            ))}
        </div>

        <div className="exp-cont-campo-top">
            <span className="exp-cont-campo-lbl">Rutas</span>
        </div>
        <div className="exp-cont-leyenda">
            {LEYENDA_RUTAS.map(item => (
                <span key={item.texto} className="exp-cont-leyenda-item">
                    <span className="exp-cont-linea" style={{ borderTopStyle: item.trazo, borderTopColor: item.color }} />
                    {item.texto}
                </span>
            ))}
        </div>
    </div>
}


// Botón para avanzar el día; encima muestra el error del backend si lo hay
function BotonAvanzar({onAvanzar, deshabilitado, mensaje}){
    return <>
        {mensaje && <p className="exp-cont-error">{mensaje}</p>}

        <button type="button" className="exp-cont-btn" disabled={deshabilitado} onClick={onAvanzar}>
            Avanzar día ▸
        </button>
    </>
}


export default PanelResumen
