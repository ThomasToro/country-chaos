
import { useEffect, useState } from "react";
import MapaJuego from "./componentes/MapaJuego";



function App(){
    const [ciudades, setCiudades] = useState([]);   // empieza como lista vacía
    const [rutas, setRutas] = useState([]);   // empieza como lista vacía

    //traer el estad de la partida
    const [estado, setEstado]= useState(null)
    
    useEffect(() => {
        fetch("http://localhost:8000/contagio/mapa")
        .then((respuesta) => respuesta.json())   // convierte la respuesta a objeto
        .then((json) => {
            setCiudades(json.ciudades);
            setRutas(json.rutas);
        });    // guarda lo que te interesa

        fetch("http://localhost:8000/contagio/estado")
        .then((respuesta)=>{
          if (!respuesta.ok) return null;
          return respuesta.json();
        }).then((json)=> {
          setEstado(json)
        })
        
    }, []);



    return <MapaJuego ciudades={ciudades} rutas={rutas} estado={estado} />;
  }

export default  App;