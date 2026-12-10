import { useEffect, useMemo, useState } from "react";
import "./PanelPais.css";

const API_BASE = "http://localhost:8000";

const SELLO_ALERTA = {
  desapercibido: "SIN NOVEDAD",
  bajo_riesgo: "VIGILANCIA",
  potencialmente_peligroso: "ALERTA ALTA",
  crisis_total: "CRISIS TOTAL",
};

const TITULO_MEDIDA = {
  campana_tapabocas_y_aislamiento: "Tapabocas y aislamiento",
  cierre_espacios_cerrados_y_vacunacion_emergencia:
    "Cierre de espacios y vacunación",
  cloracion_y_potabilizacion_agua: "Cloración y agua potable",
  distribucion_antibioticos_masiva: "Antibióticos masivos",
  desinfeccion_antifungica_y_deshumidificacion:
    "Desinfección y deshumidificación",
  cuarentena_estricta_zonas_humedas: "Cuarentena en zonas húmedas",
  fumigacion_aerea_y_control_vectores: "Fumigación contra vectores",
  entrega_toldillos_y_antiparasitarios: "Toldillos y antiparasitarios",
};

const ETIQUETA_TIPO = {
  deteccion_brote: "Detección",
  cambio_alerta: "Cambio de alerta",
  medida_sanitaria: "Medida sanitaria",
  cierre_ruta: "Cierre de rutas",
  reapertura_ruta: "Reapertura de rutas",
  rebeldia_social: "Desobediencia",
  retroceso_cura: "Retroceso cura",
  cura_completada: "Cura completada",
};

const PRIORIDAD_TITULAR = {
  cura_completada: 1,
  cambio_alerta: 2,
  deteccion_brote: 3,
  rebeldia_social: 4,
  retroceso_cura: 5,
  medida_sanitaria: 6,
  reapertura_ruta: 7,
  cierre_ruta: 8,
};

function nombreMedida(codigo) {
  return TITULO_MEDIDA[codigo] ?? codigo.replaceAll("_", " ");
}

function colorPresion(valor) {
  if (valor >= 85) return "#a61c1c";
  if (valor >= 60) return "#b43c09";
  if (valor >= 35) return "#8f5c00";
  return "#3e5c45";
}

function textoPresion(valor) {
  if (valor >= 85) return "Riesgo de protestas";
  if (valor >= 60) return "Rebeldía local al 30%";
  if (valor >= 35) return "Tensión social en alza";
  return "Orden público estable";
}

function agruparDecisiones(lista) {
  const resultado = [];
  const grupos = new Map();

  for (const dec of lista) {
    if (dec.tipo_medida === "cierre_ruta" || dec.tipo_medida === "reapertura_ruta") {
      const ciudadOrigen = dec.objetivo.split("->")[0].trim();
      const clave = `${dec.dia}|${dec.tipo_medida}|${ciudadOrigen}`;
      let grupo = grupos.get(clave);
      if (!grupo) {
        grupo = {
          esGrupo: true,
          clave,
          dia: dec.dia,
          tipo_medida: dec.tipo_medida,
          ciudadOrigen,
          items: [],
        };
        grupos.set(clave, grupo);
        resultado.push(grupo);
      }
      grupo.items.push(dec);
    } else {
      resultado.push({ esGrupo: false, item: dec });
    }
  }

  return resultado;
}

function construirTitularesTicker(decisionesHoy, historial) {
  const fuente = decisionesHoy.length > 0 ? decisionesHoy : historial;
  if (fuente.length === 0) {
    return [
      {
        clave: "base-1",
        dia: null,
        texto:
          "Red de vigilancia del Instituto Nacional de Salud operando con normalidad en las 22 ciudades.",
      },
      {
        clave: "base-2",
        dia: null,
        texto:
          "Aerocivil, INVÍAS y Dimar reportan movilidad aérea, terrestre y portuaria sin restricciones.",
      },
    ];
  }

  // Combinar hoy + historial reciente sin duplicar, priorizando noticias críticas
  const combinadas = [...decisionesHoy];
  for (const d of historial) {
    if (combinadas.length >= 60) break;
    if (
      !combinadas.some(
        (x) =>
          x.dia === d.dia &&
          x.tipo_medida === d.tipo_medida &&
          x.objetivo === d.objetivo
      )
    ) {
      combinadas.push(d);
    }
  }

  const agrupadas = agruparDecisiones(combinadas);
  const items = agrupadas.map((entrada, idx) => {
    if (entrada.esGrupo) {
      const verbo =
        entrada.tipo_medida === "cierre_ruta"
          ? "restringe o cierra"
          : "reabre";
      return {
        clave: `${entrada.clave}-${idx}`,
        dia: entrada.dia,
        prioridad: PRIORIDAD_TITULAR[entrada.tipo_medida] ?? 99,
        texto: `${entrada.ciudadOrigen} ${verbo} ${entrada.items.length} ${
          entrada.items.length === 1 ? "ruta saliente" : "rutas salientes"
        }.`,
      };
    }
    const dec = entrada.item;
    return {
      clave: `${dec.dia}-${dec.tipo_medida}-${dec.objetivo}-${idx}`,
      dia: dec.dia,
      prioridad: PRIORIDAD_TITULAR[dec.tipo_medida] ?? 99,
      texto: dec.noticia,
    };
  });

  items.sort((a, b) => {
    if (b.dia !== a.dia) return b.dia - a.dia;
    return a.prioridad - b.prioridad;
  });

  return items.slice(0, 6);
}

function PanelPais({ estado }) {
  const [minimizado, setMinimizado] = useState(false);
  const [archivoAbierto, setArchivoAbierto] = useState(false);
  const [tab, setTab] = useState("historial");
  const [soloCriticas, setSoloCriticas] = useState(false);
  const [historial, setHistorial] = useState([]);

  const pais = estado?.pais ?? null;
  const diaActual = estado?.dia ?? 0;

  // Sincroniza historial real desde PostgreSQL (GET /pais/decisiones/{partida_id})
  // con respaldo local en memoria si /partidas/en-curso no está disponible.
  useEffect(() => {
    if (!estado || diaActual === 0) return;

    let cancelado = false;
    const nuevasDia = estado.pais?.decisiones_dia ?? [];

    async function sincronizarHistorial() {
      try {
        const respPartida = await fetch(`${API_BASE}/partidas/en-curso`);
        if (respPartida.ok) {
          const partida = await respPartida.json();
          if (partida?.id && !cancelado) {
            const respDec = await fetch(
              `${API_BASE}/pais/decisiones/${partida.id}?limit=500`
            );
            if (respDec.ok && !cancelado) {
              const datos = await respDec.json();
              if (!cancelado && Array.isArray(datos)) {
                setHistorial(datos);
                return;
              }
            }
          }
        }
      } catch {
        // Respaldo local basado en estado.pais.decisiones_dia
      }

      if (!cancelado && nuevasDia.length > 0) {
        setHistorial((prev) => {
          const sinDiaActual = prev.filter((d) => d.dia !== diaActual);
          return [...nuevasDia, ...sinDiaActual].slice(0, 500);
        });
      }
    }

    sincronizarHistorial();
    return () => {
      cancelado = true;
    };
  }, [estado, diaActual]);

  const decisionesHoy = useMemo(() => pais?.decisiones_dia ?? [], [pais]);

  const decisionesHistorial = useMemo(() => {
    if (!estado || diaActual === 0) return [];
    return historial.length > 0 ? historial : decisionesHoy;
  }, [estado, diaActual, historial, decisionesHoy]);

  const itemsArchivo = useMemo(() => {
    const base = tab === "hoy" ? decisionesHoy : decisionesHistorial;
    const filtrados = soloCriticas
      ? base.filter(
          (d) =>
            d.tipo_medida !== "cierre_ruta" &&
            d.tipo_medida !== "reapertura_ruta"
        )
      : base;
    return agruparDecisiones(filtrados);
  }, [tab, soloCriticas, decisionesHoy, decisionesHistorial]);

  const titularesTicker = useMemo(
    () => construirTitularesTicker(decisionesHoy, decisionesHistorial),
    [decisionesHoy, decisionesHistorial]
  );

  const duracionTickerSeg = useMemo(() => {
    const totalChars = titularesTicker.reduce((acc, t) => acc + t.texto.length + 14, 0);
    return Math.max(18, Math.round(totalChars * 0.14));
  }, [titularesTicker]);

  if (!estado) {
    return null;
  }

  const nivelAlerta = pais?.nivel_alerta ?? "desapercibido";
  const presion = Number(pais?.presion_social ?? 0);
  const tasaCura = Number(pais?.tasa_cura_diaria ?? 0);
  const rutasActualizadas = Number(pais?.rutas_actualizadas ?? 0);
  const medidasActivas = pais?.medidas_activas ?? [];

  const selloTeletipo =
    nivelAlerta === "crisis_total"
      ? "EXTRA · CRISIS"
      : decisionesHoy.length > 0
        ? "PARTE DEL DÍA"
        : "BOLETÍN INS";

  return (
    <div
      className={`exp-pais-capa exp-pais-capa--${nivelAlerta}`}
      aria-label="Expediente de respuesta del país"
    >
      {/* Carpeta de expediente a la derecha */}
      <aside
        className={`exp-pais-carpeta-wrap ${
          minimizado ? "exp-pais-carpeta-wrap--minimizado" : ""
        }`}
      >
        <div className="exp-pais-pestana">
          <span>EXP. INS-COL · DÍA {diaActual}</span>
          <button
            type="button"
            className="exp-pais-pestana-btn"
            onClick={() => setMinimizado((v) => !v)}
            title={minimizado ? "Abrir expediente" : "Guardar expediente"}
            aria-label={minimizado ? "Abrir expediente" : "Guardar expediente"}
          >
            {minimizado ? "+" : "−"}
          </button>
        </div>

        {!minimizado && (
          <div className="exp-pais-hoja">
            <div className="exp-pais-hoja-header">
              <div className="exp-pais-doc-meta">
                <span className="exp-pais-doc-org">
                  Ministerio de Salud · INS
                </span>
                <h2 className="exp-pais-doc-titulo">Respuesta Nacional</h2>
              </div>
              <span className="exp-pais-sello">
                {SELLO_ALERTA[nivelAlerta] ?? nivelAlerta}
              </span>
            </div>

            <div className="exp-pais-tabla">
              <div className="exp-pais-celda">
                <span className="exp-pais-celda-lbl">Avance cura</span>
                <span className="exp-pais-celda-val">
                  +{tasaCura.toFixed(2)}%/d
                </span>
              </div>
              <div className="exp-pais-celda">
                <span className="exp-pais-celda-lbl">Rutas hoy</span>
                <span className="exp-pais-celda-val">{rutasActualizadas}</span>
              </div>
            </div>

            <div className="exp-pais-campo">
              <div className="exp-pais-campo-top">
                <span className="exp-pais-campo-lbl">Presión social</span>
                <span
                  className="exp-pais-campo-val"
                  style={{ color: colorPresion(presion) }}
                >
                  {presion.toFixed(1)} / 100
                </span>
              </div>

              <div
                className="exp-pais-regla-track"
                role="progressbar"
                aria-valuenow={presion}
                aria-valuemin={0}
                aria-valuemax={100}
              >
                <div
                  className="exp-pais-regla-fill"
                  style={{
                    width: `${Math.min(100, Math.max(0, presion))}%`,
                    backgroundColor: colorPresion(presion),
                  }}
                />
                <span
                  className="exp-pais-regla-marca"
                  style={{ left: "60%" }}
                  title="60: rebeldía local 30%"
                />
                <span
                  className="exp-pais-regla-marca"
                  style={{ left: "85%" }}
                  title="85: protestas y reapertura forzada"
                />
              </div>

              <div className="exp-pais-regla-pie">
                <span
                  className="exp-pais-regla-estado"
                  style={{ color: colorPresion(presion) }}
                >
                  {textoPresion(presion)}
                </span>
                <span className="exp-pais-regla-umbrales">60 | 85</span>
              </div>
            </div>

            <div className="exp-pais-campo">
              <div className="exp-pais-campo-top">
                <span className="exp-pais-campo-lbl">
                  Medidas vigentes ({medidasActivas.length})
                </span>
                <span className="exp-pais-campo-lbl">Vigencia</span>
              </div>

              {medidasActivas.length === 0 ? (
                <p className="exp-pais-nota-vacia">
                  {pais?.detectada
                    ? "Ninguna medida sanitaria decretada."
                    : "Brote aún sin detectar por las autoridades."}
                </p>
              ) : (
                <div className="exp-pais-medidas">
                  {medidasActivas.map((medida) => {
                    const esNacional =
                      medida.alcance.length === 1 &&
                      medida.alcance[0].toLowerCase() === "nacional";
                    return (
                      <details key={medida.codigo} className="exp-pais-medida">
                        <summary>
                          <span className="exp-pais-medida-nombre">
                            <span className="exp-pais-medida-check">[✓]</span>
                            {nombreMedida(medida.codigo)}
                          </span>
                          <span className="exp-pais-medida-meta">
                            {medida.dias_restantes == null
                              ? "Fija"
                              : `${medida.dias_restantes}d`}{" "}
                            ·{" "}
                            {esNacional
                              ? "Nac."
                              : `${medida.alcance.length} ciud.`}
                          </span>
                        </summary>
                        <div className="exp-pais-medida-zonas">
                          {esNacional
                            ? "Alcance: Todo el país."
                            : `Ciudades: ${medida.alcance.join(", ")}.`}
                        </div>
                      </details>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}
      </aside>

      {/* Tira inferior de teletipo + hoja desplegable de archivo */}
      <div className="exp-pais-inferior">
        {archivoAbierto && (
          <section
            className="exp-pais-archivo"
            aria-label="Archivo de partes y decisiones"
          >
            <div className="exp-pais-archivo-top">
              <div className="exp-pais-tabs">
                <button
                  type="button"
                  className={`exp-pais-tab ${
                    tab === "hoy" ? "exp-pais-tab--activo" : ""
                  }`}
                  onClick={() => setTab("hoy")}
                >
                  Día {diaActual} ({decisionesHoy.length})
                </button>
                <button
                  type="button"
                  className={`exp-pais-tab ${
                    tab === "historial" ? "exp-pais-tab--activo" : ""
                  }`}
                  onClick={() => setTab("historial")}
                >
                  Archivo ({decisionesHistorial.length})
                </button>
              </div>

              <div className="exp-pais-tabs">
                <button
                  type="button"
                  className={`exp-pais-tab ${
                    soloCriticas ? "exp-pais-tab--activo" : ""
                  }`}
                  onClick={() => setSoloCriticas((v) => !v)}
                >
                  {soloCriticas ? "Solo críticas" : "Todas"}
                </button>
                <button
                  type="button"
                  className="exp-pais-pestana-btn"
                  onClick={() => setArchivoAbierto(false)}
                  title="Cerrar archivo"
                  aria-label="Cerrar archivo"
                >
                  ×
                </button>
              </div>
            </div>

            <div className="exp-pais-archivo-lista">
              {itemsArchivo.length === 0 ? (
                <p className="exp-pais-nota-vacia">
                  Sin registros para este filtro.
                </p>
              ) : (
                itemsArchivo.map((entrada, idx) => {
                  if (entrada.esGrupo) {
                    const verbo =
                      entrada.tipo_medida === "cierre_ruta"
                        ? "restringe o cierra"
                        : "reabre";
                    return (
                      <details
                        key={`${entrada.clave}-${idx}`}
                        className={`exp-pais-entrada exp-pais-grupo exp-pais-entrada--${entrada.tipo_medida}`}
                      >
                        <summary>
                          <span className="exp-pais-entrada-dia">
                            Día {entrada.dia}
                          </span>
                          <span className="exp-pais-entrada-tipo">
                            {ETIQUETA_TIPO[entrada.tipo_medida]}
                          </span>
                          <span>
                            <strong>{entrada.ciudadOrigen}</strong> {verbo}{" "}
                            {entrada.items.length}{" "}
                            {entrada.items.length === 1 ? "ruta" : "rutas"}
                          </span>
                          <span className="exp-pais-grupo-ver">
                            Ver detalle
                          </span>
                        </summary>
                        <ul className="exp-pais-grupo-lista">
                          {entrada.items.map((sub, subIdx) => (
                            <li key={`${sub.objetivo}-${subIdx}`}>
                              <strong>{sub.objetivo}:</strong> {sub.noticia}
                            </li>
                          ))}
                        </ul>
                      </details>
                    );
                  }

                  const dec = entrada.item;
                  return (
                    <article
                      key={`${dec.dia}-${dec.tipo_medida}-${dec.objetivo}-${idx}`}
                      className={`exp-pais-entrada exp-pais-entrada--${dec.tipo_medida}`}
                    >
                      <div className="exp-pais-entrada-meta">
                        <span className="exp-pais-entrada-dia">
                          Día {dec.dia}
                        </span>
                        <span className="exp-pais-entrada-tipo">
                          {ETIQUETA_TIPO[dec.tipo_medida] ?? dec.tipo_medida}
                        </span>
                        <span className="exp-pais-entrada-obj">
                          — {dec.objetivo}
                        </span>
                      </div>
                      <p className="exp-pais-entrada-texto">{dec.noticia}</p>
                      <p className="exp-pais-entrada-motivo">{dec.motivo}</p>
                    </article>
                  );
                })
              )}
            </div>
          </section>
        )}

        <div className="exp-pais-teletipo">
          <span className="exp-pais-teletipo-sello">{selloTeletipo}</span>

          <div
            className="exp-pais-teletipo-ventana"
            title="Pasa el cursor para pausar los titulares"
          >
            <div
              className="exp-pais-teletipo-pista"
              style={{ "--duracion-ticker": `${duracionTickerSeg}s` }}
            >
              {[0, 1].map((copia) => (
                <div
                  key={copia}
                  className="exp-pais-teletipo-bloque"
                  aria-hidden={copia === 1}
                >
                  {titularesTicker.map((item) => (
                    <span
                      key={`${copia}-${item.clave}`}
                      className="exp-pais-teletipo-item"
                    >
                      {item.dia != null && (
                        <span className="exp-pais-teletipo-dia">
                          DÍA {item.dia} —
                        </span>
                      )}
                      {item.texto}
                      <span className="exp-pais-teletipo-sep">◆</span>
                    </span>
                  ))}
                </div>
              ))}
            </div>
          </div>

          <button
            type="button"
            className="exp-pais-teletipo-btn"
            onClick={() => {
              setArchivoAbierto((abierto) => {
                if (!abierto) setTab("historial");
                return !abierto;
              });
            }}
          >
            {archivoAbierto
              ? "Ocultar ▼"
              : `Archivo (${decisionesHistorial.length}) ▲`}
          </button>
        </div>
      </div>
    </div>
  );
}

export default PanelPais;
