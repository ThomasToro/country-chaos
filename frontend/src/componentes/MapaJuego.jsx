

import { MapContainer, TileLayer, Popup, CircleMarker, Polyline, ZoomControl } from 'react-leaflet'

//no se usa ni usestate ni useeffect porque las ciudades y rutas llegan hechas

function estilo_ruta(estadoRuta){

    if (estadoRuta=== "abierta"){
        return {color:"#1565c0",  weight: 3, opacity: 0.9}
    }
    else if (estadoRuta==="restringida"){

        return {color: "#64b5f6", weight: 2, dashArray: "6, 6", opacity: 0.8 }


    }else if (estadoRuta==="casi_cerrada"){

        return {color:"#90a4ae", weight: 1, dashArray: "2, 6", opacity: 0.6 }
    }else{

        return {color:"gray"}
    }   

}


function porcentaje_a_color(pct, aniquilada){
    // aniquilada la decide el motor (sanos bajo el umbral de su población)
    if (aniquilada){
        return "black"
    }
    else if (pct===0){
        
        return "gray"
    }
    else if (pct>0 && pct<1){
        return "green"

    }else if (pct>=1 && pct<=5){
        return "yellow"
    }else if (pct>=5 && pct<=15){
        return "orange"
    }else{
        return "red"
    }
}



function MapaJuego({ciudades,rutas,estado}){

    //miro el estado que llega
    //console.log(estado)

    const latitud_longitud = {};
    const estadoPorCiudad={}

    //guardo las latitudes y longitudes de cada ciudad
    ciudades.forEach(c => {
        latitud_longitud[c.nombre]=[c.latitud,c.longitud];
        
    });

    if (estado != null){

        estado.ciudades.forEach(e=>{
            estadoPorCiudad[e.nombre]=e
        }
        )
    } 

    //con esto miro las ciudades que llegan 
    //console.log(estadoPorCiudad)


    //console.log(latitud_longitud)
    //console.log(rutas)
    
    const listaRutas = rutas.map (
        ruta => {
        
    

        return <Polyline key={`${ruta.origen}-${ruta.destino}-${ruta.tipo}`} positions={[latitud_longitud[ruta.origen],latitud_longitud[ruta.destino]]} pathOptions={estilo_ruta(ruta.estado)}>


        </Polyline>
        
        
        }

    );


    const listaCiudades = ciudades.map(
        ciudad => {
            
            const datos= estadoPorCiudad[ciudad.nombre]   
            
        
            const infectados= datos?.infectados ?? 0  

            const muertos = datos?.muertos ?? 0

            const pct= (infectados/ciudad.poblacion * 100)
            
            const color= porcentaje_a_color(pct, datos?.aniquilada ?? false)
        
        return(<CircleMarker key={ciudad.nombre} center={[ciudad.latitud, ciudad.longitud]} radius={6}  pathOptions={{ color: color, fillColor: color, fillOpacity: 0.8 }}>

        <Popup>
            {ciudad.nombre} 
            <br/> Infectados: {infectados.toLocaleString("es-CO")} 
            <br/> Muertos: {muertos.toLocaleString("es-CO")}
                
        </Popup>
        
        </CircleMarker>);
    }
    
    );

    //console.log(ciudades)
    //console.log(rutas.length)



    return<MapContainer style={{height: "90vh"}} center={[4.5, -74]} zoom={6} scrollWheelZoom={true} zoomControl={false}>
        <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ZoomControl position="topright" />
        {listaRutas}
        {listaCiudades}
    </MapContainer>

    }

export default MapaJuego;