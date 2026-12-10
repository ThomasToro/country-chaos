
import { useEffect, useState } from "react";
import MapaJuego from "./componentes/MapaJuego";
import PanelResumen from "./componentes/PanelResumen";
import PanelPais from "./componentes/PanelPais";



function App(){
    const [ciudades, setCiudades] = useState([]);   // empieza como lista vacía
    const [rutas, setRutas] = useState([]);   // empieza como lista vacía

    //traer el estad de la partida
    const [estado, setEstado]= useState(null)

    function avanzar_dia(){
      fetch("http://localhost:8000/contagio/avanzar-dia", { method: "POST" })
        .then((r) => { if (!r.ok) return null; return r.json(); })
        .then((datos) => { if (datos) { setEstado(datos); cargarMapa();}});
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



    return <div>

      <button onClick={avanzar_dia}>Avanzar Día</button>
      <PanelResumen estado={estado}></PanelResumen>
      <PanelPais estado={estado} />
      <MapaJuego ciudades={ciudades} rutas={rutas} estado={estado} />

      
          </div>
  }

export default  App;