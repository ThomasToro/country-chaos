import { MapContainer, TileLayer, Popup, CircleMarker } from 'react-leaflet'
import { useEffect, useState } from "react";

//useeffect ejecuta code luego de que el comp de dibuja, con [] al final, se ejecuta una sola vez al cargar

//un componente necesita memoria para los datos que llegan de la api, eso es usestate

function App(){
  const [ciudades, setCiudades] = useState([]);   // empieza como lista vacía
  
  useEffect(() => {
    fetch("http://localhost:8000/contagio/mapa")
      .then((respuesta) => respuesta.json())   // convierte la respuesta a objeto
      .then((json) => setCiudades(json.ciudades));    // guarda lo que te interesa
  }, []);

  

  const listaCiudades = ciudades.map(
    ciudad => 
    <CircleMarker key={ciudad.nombre} center={[ciudad.latitud, ciudad.longitud]} radius={6}>

      <Popup>{ciudad.nombre}</Popup>
      
    </CircleMarker>
  )


  return<MapContainer style={{height: "100vh"}} center={[4.5, -74]} zoom={6} scrollWheelZoom={true}>
    <TileLayer
      attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
    />
    
    {listaCiudades}
  </MapContainer>

}

export default App;