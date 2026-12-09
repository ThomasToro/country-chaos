

import { MapContainer, TileLayer, Popup, CircleMarker, Polyline } from 'react-leaflet'

//no se usa ni usestate ni useeffect porque las ciudades y rutas llegan hechas



function porcentaje_a_color(pct, sanos){
    if (sanos===0){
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
        ruta =>
        <Polyline key={`${ruta.origen}-${ruta.destino}-${ruta.tipo}`} positions={[latitud_longitud[ruta.origen],latitud_longitud[ruta.destino]]}>


        </Polyline>

    );


    const listaCiudades = ciudades.map(
        ciudad => {
            
            const datos= estadoPorCiudad[ciudad.nombre]   
            
        
            const infectados= datos?.infectados ?? 0  

            const sanos= datos?.sanos ?? ciudad.poblacion

            const muertos = datos?.muertos ?? 0

            const pct= (infectados/ciudad.poblacion * 100)
            
            const color= porcentaje_a_color(pct, sanos)
        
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



    return<MapContainer style={{height: "100vh"}} center={[4.5, -74]} zoom={6} scrollWheelZoom={true}>
        <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {listaRutas}
        {listaCiudades}
    </MapContainer>

    }

export default MapaJuego;