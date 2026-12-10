import "./Partidas.css";

// Historia del doctor Simón (versión A de documentos/historia_simon.md).
// El texto va copiado aquí; no se lee el .md mientras corre el juego.
// No llama al backend, así que no necesita la constante API.
function Historia({ onVolver, onNueva }) {
    return (
        <div className="exp-part-capa">
            <article className="exp-part-hoja exp-part-hoja--ancha">
                <p className="exp-part-org">Informe de incidente · Laboratorio sin nombre</p>
                <h1 className="exp-part-titulo exp-part-titulo--chico">El caso del doctor Simón</h1>
                <span className="exp-part-sello">Reservado</span>

                <div className="exp-part-documento">
                    <p>
                        <strong>Bogotá, 3:40 a. m.</strong> El doctor Simón Restrepo lleva once años sin dormir bien.
                        En un laboratorio sin nombre, en el sótano de una universidad, persigue una sola idea:
                        una <strong>vacuna universal</strong>, capaz de enseñarle al cuerpo a reconocer cualquier enfermedad.
                    </p>
                    <p>
                        Para lograrlo necesitaba enemigos de verdad. Reunió cuatro muestras modificadas:
                        un <strong>virus</strong>, una <strong>bacteria</strong>, un <strong>hongo</strong> y
                        un <strong>parásito</strong>. Cada una más fuerte que su versión natural.
                    </p>
                    <p>
                        El ministerio le dio una semana para presentar resultados en un congreso. Simón empacó las
                        cuatro muestras en una nevera sellada y salió a recorrer el país en busca de financiación.
                    </p>
                    <p>La nevera nunca llegó.</p>
                    <p>
                        En algún punto del viaje, un sello cedió. <strong>Tú decides cuál de las cuatro muestras
                        escapó y en qué ciudad se abrió la nevera.</strong> Ahí estará el paciente cero.
                    </p>
                    <p>
                        Simón tiene una ventaja: conoce la enfermedad mejor que nadie. Cuando el país la detecte,
                        será él quien guíe a los laboratorios hacia la cura. Si la cura llega al 100 %, todo habrá
                        sido un susto. Si antes la enfermedad no deja un solo sano en las 22 ciudades, no quedará
                        nadie para contarlo.
                    </p>
                    <p className="exp-part-documento-cierre">
                        <strong>Tú eres la enfermedad. Simón es el reloj.</strong>
                    </p>
                </div>

                <div className="exp-part-botones exp-part-botones--fila">
                    <button type="button" className="exp-part-btn exp-part-btn--claro" onClick={onVolver}>Volver</button>
                    <button type="button" className="exp-part-btn" onClick={onNueva}>Nueva partida</button>
                </div>
            </article>
        </div>
    );
}

export default Historia;
