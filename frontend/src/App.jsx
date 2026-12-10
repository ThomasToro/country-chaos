
import { useEffect, useState } from "react";
import MapaJuego from "./componentes/MapaJuego";
import PanelResumen from "./componentes/PanelResumen";
import PanelPais from "./componentes/PanelPais";



function App(){
    const [ciudades, setCiudades] = useState([]);   // empieza como lista vacía
    const [rutas, setRutas] = useState([]);   // empieza como lista vacía

    //traer el estad de la partida
    const [estado, setEstado]= useState(null)

    const [mensaje, setMensaje]= useState(null)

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

      <button disabled={estado==null || terminada} onClick={avanzar_dia}>Avanzar Día</button>
      {mensaje && <p>{mensaje}</p>}
      {terminada && <p>{estado.resultado==="ganada"?"¡Has ganado, acabaste con Colombia!" : "Perdiste, el país desarrolló la cura"}</p>}
      <PanelResumen estado={estado}></PanelResumen>
      <PanelPais estado={estado} />
      <MapaJuego ciudades={ciudades} rutas={rutas} estado={estado} />

      
          </div>
  }

export default  App;