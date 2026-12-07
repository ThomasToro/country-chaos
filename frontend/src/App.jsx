import { MapContainer, TileLayer, Popup, CircleMarker, Polyline } from 'react-leaflet'
import { useEffect, useState } from "react";

//useeffect ejecuta code luego de que el comp de dibuja, con [] al final, se ejecuta una sola vez al cargar

//un componente necesita memoria para los datos que llegan de la api, eso es usestate

function App(){
  const [ciudades, setCiudades] = useState([]);   // empieza como lista vacía
  const [rutas, setRutas] = useState([]);   // empieza como lista vacía

  const latitud_longitud = {};


  
  useEffect(() => {
    fetch("http://localhost:8000/contagio/mapa")
      .then((respuesta) => respuesta.json())   // convierte la respuesta a objeto
      .then((json) => {
        setCiudades(json.ciudades);
        setRutas(json.rutas);
      
      });    // guarda lo que te interesa
  }, []);

  //guardo las latitudes y longitudes de cada ciudad
  ciudades.forEach(c => {
    latitud_longitud[c.nombre]=[c.latitud,c.longitud];
    
  });

  //console.log(latitud_longitud)
  //console.log(rutas)
  
  const listaRutas = rutas.map (
    ruta =>
      <Polyline key={`${ruta.origen}-${ruta.destino}-${ruta.tipo}`} positions={[latitud_longitud[ruta.origen],latitud_longitud[ruta.destino]]}>


      </Polyline>

  );

  const listaCiudades = ciudades.map(
    ciudad => 
    <CircleMarker key={ciudad.nombre} center={[ciudad.latitud, ciudad.longitud]} radius={6}>

      <Popup>{ciudad.nombre}</Popup>
      
    </CircleMarker>
  );

  //console.log(ciudades)
  //console.log(rutas.length)


  return<MapContainer style={{height: "100vh"}} center={[4.5, -74]} zoom={6} scrollWheelZoom={true}>
    <TileLayer
      attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
    />
    {listaRutas}
    {listaCiudades}
  </MapContainer>

}

export default App;