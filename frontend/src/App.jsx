
import { useEffect, useState } from "react";
import MapaJuego from "./componentes/MapaJuego";
import PanelResumen from "./componentes/PanelResumen";
import PanelPais from "./componentes/PanelPais";
import PanelMutaciones from "./componentes/PanelMutaciones";



function App(){
    const [ciudades, setCiudades] = useState([]);   // empieza como lista vacía
    const [rutas, setRutas] = useState([]);   // empieza como lista vacía

    //traer el estad de la partida
    const [estado, setEstado]= useState(null)

    const [mensaje, setMensaje]= useState(null)

    //para poder cerrar la hoja de fin de partida y ver el mapa final
    const [finCerrado, setFinCerrado]= useState(false)

    function avanzar_dia(){
      fetch("http://localhost:8000/contagio/avanzar-dia", { method: "POST" })
        .then((r) => { 
          if (!r.ok) {
            r.json().then((err)=> setMensaje(err.detail))
            return null //hubo error
          }
          return r.json() //todo salio bien
        })
        .then((datos) => { if (datos) { setEstado(datos); cargarMapa(); setMensaje(null)}});
    }

    function cargarMapa(){

      fetch("http://localhost:8000/contagio/mapa")
        .then((respuesta) => respuesta.json())   // convierte la respuesta a objeto
        .then((json) => {
            setCiudades(json.ciudades);
            setRutas(json.rutas);
        });    // guarda lo que te interesa
      
    }
    
    useEffect(() => {

        
        cargarMapa();

        fetch("http://localhost:8000/contagio/estado")
        .then((respuesta)=>{
          if (!respuesta.ok) return null;
          return respuesta.json();
        }).then((json)=> {
          setEstado(json)
          
        })
        
    }, []);

    //Es verdadera solo si hay estado y tiene resultado
    const terminada = estado?.resultado != null; 



    return <div>

      <MapaJuego ciudades={ciudades} rutas={rutas} estado={estado} />
      <PanelResumen estado={estado} onAvanzar={avanzar_dia} deshabilitado={estado==null || terminada} mensaje={mensaje}></PanelResumen>
      <PanelPais estado={estado} />
      <PanelMutaciones estado={estado} />

      {terminada && !finCerrado && <div className="exp-cont-capa">
        <div className={`exp-cont-fin exp-cont-fin--${estado.resultado}`}>
          <div className="exp-cont-fin-hoja">
            <span className="exp-cont-fin-sello">{estado.resultado==="ganada" ? "Caso cerrado" : "Cura hallada"}</span>
            <p className="exp-cont-fin-texto">{estado.resultado==="ganada"?"¡Has ganado, acabaste con Colombia!" : "Perdiste, el país desarrolló la cura"}</p>
            <p className="exp-cont-doc-org">Día {estado.dia}</p>
            <button type="button" className="exp-cont-btn" onClick={() => setFinCerrado(true)}>Ver mapa final</button>
          </div>
        </div>
      </div>}

      
          </div>
  }

export default  App;