
import { useEffect, useState } from "react";
import MapaJuego from "./componentes/MapaJuego";
import PanelResumen from "./componentes/PanelResumen";
import PanelPais from "./componentes/PanelPais";
import PanelMutaciones from "./componentes/PanelMutaciones";
import Menu from "./pantallas/Menu";
import NuevaPartida from "./pantallas/NuevaPartida";
import Ranking from "./pantallas/Ranking";
import Historia from "./pantallas/Historia";
import Pausa from "./pantallas/Pausa";



function App(){
    const [ciudades, setCiudades] = useState([]);   // empieza como lista vacía
    const [rutas, setRutas] = useState([]);   // empieza como lista vacía

    //traer el estad de la partida
    const [estado, setEstado]= useState(null)

    const [mensaje, setMensaje]= useState(null)

    //para poder cerrar la hoja de fin de partida y ver el mapa final
    const [finCerrado, setFinCerrado]= useState(false)

    //navegacion entre pantallas: 'menu', 'nueva', 'juego', 'ranking' o 'historia'
    const [pantalla, setPantalla]= useState("menu")
    //id de la partida que se esta jugando (lo necesita la pausa)
    const [partidaId, setPartidaId]= useState(null)
    //true mientras se muestra la pausa encima del juego
    const [enPausa, setEnPausa]= useState(false)

    //al crear o continuar una partida: guarda el id, trae el estado y el mapa y pasa al juego
    function entrarAlJuego(partida){
      setPartidaId(partida.id)
      setFinCerrado(false)
      setEnPausa(false)
      setMensaje(null)

      fetch("http://localhost:8000/contagio/estado")
        .then((respuesta)=>{
          if (!respuesta.ok) return null;
          return respuesta.json();
        }).then((json)=> setEstado(json))

      cargarMapa();
      setPantalla("juego")
    }

    function irAlMenu(){
      setEnPausa(false)
      setPantalla("menu")
    }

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



    //pantallas fuera del juego; 'juego' sigue abajo con lo de siempre
    if (pantalla === "menu") {
      return <Menu onNueva={() => setPantalla("nueva")} onContinuar={entrarAlJuego} onRanking={() => setPantalla("ranking")} onHistoria={() => setPantalla("historia")} />
    }
    if (pantalla === "nueva") {
      return <NuevaPartida onCreada={entrarAlJuego} onVolver={irAlMenu} />
    }
    if (pantalla === "ranking") {
      return <Ranking onVolver={irAlMenu} />
    }
    if (pantalla === "historia") {
      return <Historia onVolver={irAlMenu} onNueva={() => setPantalla("nueva")} />
    }

    return <div>

      <MapaJuego ciudades={ciudades} rutas={rutas} estado={estado} />
      <PanelResumen estado={estado} onAvanzar={avanzar_dia} deshabilitado={estado==null || terminada} mensaje={mensaje}></PanelResumen>
      <PanelPais estado={estado} />
      <PanelMutaciones estado={estado} />

      {/* boton fijo arriba al centro: Pausa mientras se juega; Menú si la partida ya termino */}
      <div className="exp-part-flotante">
        {terminada
          ? <button type="button" className="exp-part-btn" onClick={irAlMenu}>Menú</button>
          : <button type="button" className="exp-part-btn" onClick={() => setEnPausa(true)} disabled={partidaId == null}>Pausa</button>}
      </div>

      {enPausa && <Pausa partidaId={partidaId} onReanudar={() => setEnPausa(false)} onAbandonar={irAlMenu} onMenu={irAlMenu} />}

      {terminada && !finCerrado && <div className="exp-cont-capa">
        <div className={`exp-cont-fin exp-cont-fin--${estado.resultado}`}>
          <div className="exp-cont-fin-hoja">
            <span className="exp-cont-fin-sello">{estado.resultado==="ganada" ? "Caso cerrado" : "Cura hallada"}</span>
            <p className="exp-cont-fin-texto">{estado.resultado==="ganada"?"¡Has ganado, acabaste con Colombia!" : "Perdiste, el país desarrolló la cura"}</p>
            <p className="exp-cont-doc-org">Día {estado.dia}</p>
            <button type="button" className="exp-cont-btn" onClick={() => setFinCerrado(true)}>Ver mapa final</button>
            <button type="button" className="exp-cont-btn exp-part-fin-menu" onClick={irAlMenu}>Menú</button>
          </div>
        </div>
      </div>}

      
          </div>
  }

export default  App;