

function PanelResumen({estado}){

    if (estado==null){
        return "Sin partida activa"
    }

    //calculamos los datos de contagio

    const infectados_totales= estado.ciudades.reduce((suma,ciudad) => suma + ciudad.infectados,0)

    //calcular los muertos totales
    const muertos_totales = estado.ciudades.reduce((suma,ciudad)=> suma +ciudad.muertos,0)

    //contamos las ciudades infectadas

    const ciudades_infectadas = estado.ciudades.filter(c => c.infectados>0).length;


    //sacamos los datos del pais

    const cura= estado.pais?.cura_pct ?? 0;
    const alerta= estado.pais?.nivel_alerta ?? "desapercibido";


    return <div>

        Día: {estado.dia}
        <br /> Infectados: {infectados_totales.toLocaleString("es-CO")}
        <br /> Muertos: {muertos_totales.toLocaleString("es-CO")}
        <br /> Ciudades Infectadas: {ciudades_infectadas} / {estado.ciudades.length} 
        <br /> Cura: {cura.toFixed(1)}%
        <br /> Alerta: {alerta}
    </div>

}

export default PanelResumen