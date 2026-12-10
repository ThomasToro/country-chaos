# Contrato del proyecto Country Chaos

Este documento fija los **nombres, formatos y endpoints** que todos usamos. Si algo cambia, se actualiza aquí primero y se avisa al grupo.

Estado de cada sección: **ACORDADO**, **PROVISIONAL** (se puede usar, pero puede cambiar) o **PENDIENTE**.

---

## 0. Convenciones de nombres

| Qué | Formato | Ejemplo |
|---|---|---|
| Etiquetas de nodos (Neo4j) | PascalCase, singular | `:Ciudad`, `:Mutacion` |
| Tipos de relación (Neo4j) | MAYÚSCULAS_CON_GUION_BAJO | `:RUTA`, `:REQUIERE` |
| Propiedades, columnas y claves JSON | snake_case, sin tildes | `flujo_actual`, `agua_potable_pct` |
| Unidades | En el nombre de la propiedad cuando aplique | `altitud_m`, `distancia_km` |
| Valores de texto fijos | minúsculas, sin tildes, con guion bajo | `"casi_cerrada"` |

---

## 1. Mapa en Neo4j — Responsable: Thomas — ACORDADO

### Ciudades (22)

Bogotá, Medellín, Cali, Barranquilla, Cartagena, Cúcuta, Bucaramanga, Villavicencio, Valledupar, Santa Marta, Ibagué, Montería, Pereira, Manizales, Pasto, Neiva, Popayán, Buenaventura, Armenia, Tumaco, Quibdó, Leticia.

### Nodo `:Ciudad`

| Propiedad | Tipo | Unidad / valores | Fuente |
|---|---|---|---|
| `nombre` | string | Único | — |
| `departamento` | string | — | — |
| `poblacion` | int | Habitantes | Proyección DANE 2025 |
| `latitud` | float | Grados | — |
| `longitud` | float | Grados | — |
| `altitud_m` | int | Metros sobre el nivel del mar | — |
| `temperatura_c` | float | Temperatura media anual, °C | — |
| `urbano_pct` | float | 0–100, % de la población que vive en la cabecera municipal | Proyecciones DANE por área, 2023 |
| `agua_potable_pct` | float | 0–100, % de viviendas con acueducto | DANE CNPV 2018 |
| `es_capital` | bool | `true` solo para Bogotá | — |

Restricción: `nombre` es único.

### Relación `:RUTA`

`(:Ciudad)-[:RUTA]->(:Ciudad)`

- **Dirección:** cada conexión se crea **en los dos sentidos** (ida y vuelta), para que el país pueda restringir solo las salidas de una ciudad.

| Propiedad | Tipo | Unidad / valores | ¿Cambia en la partida? |
|---|---|---|---|
| `tipo` | string | `"vuelo"`, `"carretera"`, `"fluvial_maritimo"` | No |
| `distancia_km` | float | Kilómetros: vial si existe; si no, en línea recta (vuelos y `fluvial_maritimo`) | No |
| `flujo_base` | int | Personas por día en condiciones normales | No |
| `flujo_actual` | int | Personas por día ahora | Sí (lo cambia el rol 3) |
| `estado` | string | `"abierta"`, `"restringida"`, `"casi_cerrada"` | Sí (lo cambia el rol 3) |

`fluvial_maritimo` agrupa ríos navegables y rutas por mar entre puertos (Barranquilla, Cartagena y Santa Marta en el Caribe; Buenaventura y Tumaco en el Pacífico).

`flujo_base` (personas por día, en cada sentido) sale de una tabla según el tipo de ruta y el tamaño de las dos ciudades. Tamaño: **grande** ≥ 1.000.000 hab., **mediana** ≥ 300.000, **pequeña** el resto. Tabla en la hoja *Parametros*:

| Combinación | vuelo | carretera | fluvial_maritimo |
|---|---|---|---|
| grande–grande | 7000 | 20000 | 300 |
| grande–mediana | 1500 | 12000 | 150 |
| grande–pequeña | 300 | 2000 | 50 |
| mediana–mediana | 400 | 6000 | 80 |
| mediana–pequeña | 150 | 1500 | 50 |
| pequeña–pequeña | 50 | 500 | 20 |

Referencias para calibrar: Bogotá–Medellín (~101 vuelos diarios, OAG) y Bogotá–Villavicencio (~11.000 vehículos diarios, ANI).

### Decisiones del modelo del mapa

| Decisión | Por qué | Qué descartamos y por qué |
|---|---|---|
| 22 ciudades, incluidas Bogotá, Medellín y Cali | Son los centros de vuelos, y Bogotá es la capital (reacciona más rápido y da bonificación al aniquilarla) | Riohacha, Barrancabermeja y Tunja: no aportaban conexiones nuevas |
| Tumaco incluida | Le da pareja marítima a Buenaventura en el Pacífico | — |
| `urbano_pct` como medida de concentración | Refleja si la gente vive apiñada o dispersa, sin distorsión | Densidad del municipio: el área incluye la zona rural, y Buenaventura o Leticia salían casi vacías aunque sus cascos urbanos están llenos |
| `agua_potable_pct` | Diferencia a la bacteria entre ciudades (Quibdó 25% contra Bogotá 99%) | — |
| Sin capacidad hospitalaria | — | No hay datos confiables por ciudad, solo nacionales o por departamento |
| Un solo tipo de relación `:RUTA` con propiedad `tipo` | Las consultas sobre todas las rutas son más simples | Un tipo de relación por clase de ruta |
| `fluvial_maritimo` agrupa ríos y mar | Casi ningún río navegable conecta dos ciudades de la lista; el mar sí conecta los puertos | Solo ríos: quedaban casi sin rutas de agua |
| Rutas en los dos sentidos | El país puede restringir solo las salidas de una ciudad con muchos casos | Una sola relación por par: no permite cerrar en un solo sentido |
| `flujo_base` por tabla de tamaños | Fácil de explicar y de ajustar; los valores se calibran con dos rutas reales | Modelo de gravedad (población × población ÷ distancia): difícil de justificar; datos reales por ruta: no existen para todas |
| Distancia en línea recta para `fluvial_maritimo` y vuelos | No hay un dato confiable del trayecto real por río o mar, y la distancia no afecta el flujo | — |
| `flujo_base` aparte de `flujo_actual` | El país sabe a cuánto volver al reabrir, y se puede reiniciar la partida | — |
| Una partida activa a la vez | Mucho más simple, y suficiente para una demo local | Estado de cada partida en el grafo: mucho más complejo |

### Estado de la partida

- **Una sola partida activa a la vez.**
- **Sanos, infectados y muertos por ciudad:** viven en memoria en el motor durante la partida. Al cerrar cada día se guardan en PostgreSQL (historial).
- **Rutas:** `estado` y `flujo_actual` se actualizan en Neo4j durante la partida.
- **Al iniciar una partida:** en todas las rutas, `flujo_actual = flujo_base` y `estado = "abierta"`.

---

## 2. Atributos de la enfermedad — Responsable: Diana — ACORDADO

| Atributo | Grupo | Qué significa |
|---|---|---|
| `infectividad` | Infección | Facilidad general de contagiar dentro de una ciudad |
| `transmision_aire` | Infección | Aire y gotas; pesa en vuelos y ciudades densas |
| `transmision_agua` | Infección | Agua y alimentos; pesa en ríos, puertos y ciudades con mal acceso a agua potable |
| `transmision_vector` | Infección | Mosquitos y otros vectores; pesa en clima cálido y baja altitud |
| `transmision_contacto` | Infección | Contacto directo, superficies, suelo y fluidos; pesa en carreteras y fronteras |
| `resistencia_ambiental` | Resistencia | Sobrevivir a clima extremo, altitud y fuera del huésped |
| `resistencia_cura` | Resistencia | Cuánto frena el avance de la cura y las medidas médicas |
| `letalidad` | Letalidad | Probabilidad diaria de que un infectado muera |
| `rapidez_sintomas` | Letalidad | Qué tan rápido avanza la enfermedad hasta resolverse (muerte o recuperación) |
| `visibilidad` | Letalidad | Qué tan evidente es la enfermedad; alimenta el retraso en la detección |
| `velocidad_mutacion` | Control | Abarata o encarece las mutaciones (ver fórmula abajo) |

- **Rango:** 0 a 100. Se guarda el valor base y se suman los `delta` de las mutaciones; el resultado se limita a [0, 100].
- **Costo de una mutación:** `costo_final = max(1, round(costo_base × (150 − velocidad_mutacion) / 100))`

Valores iniciales por agente: ver el documento de diseño de Diana.

---

## 3. Mutaciones en Neo4j — Responsable: Diana — ACORDADO

Nodos:
- `:Mutacion` — `codigo` (ej. `"V-LET-04"`), `nombre`, `tipo`, `costo_base`
- `:TipoAgente` — `nombre` + los 11 atributos con su valor inicial
- `:Enfermedad` — `id`, `nombre` (la enfermedad de la partida)
- `:Atributo` — `nombre`

Relaciones:
- `(:Mutacion)-[:REQUIERE]->(:Mutacion)` — del hijo hacia su requisito. Con varios `REQUIERE`, el jugador debe tener **todos**.
- `(:Mutacion)-[:INCOMPATIBLE_CON]-(:Mutacion)` — **una sola relación por pareja**; se consulta sin flecha. Al listar todas las parejas, filtrar con `a.codigo < b.codigo` para no duplicar.
- `(:Mutacion)-[:APLICA_A]->(:TipoAgente)`
- `(:Mutacion)-[:MODIFICA {delta}]->(:Atributo)`
- `(:Enfermedad)-[:ES_DE_TIPO]->(:TipoAgente)`
- `(:Enfermedad)-[:ADQUIRIO {dia, costo_pagado}]->(:Mutacion)` — `costo_pagado` guarda lo que costó de verdad, que depende de `velocidad_mutacion`.

---

## 4. Sistema de puntos — Responsable: Diana — ACORDADO

- **Muertes:** 1 punto por cada **270.000 muertes acumuladas** (suma de todas las ciudades). Cada día:
  `puntos_nuevos = floor(muertes_acumuladas / 270000) − puntos_ya_otorgados_por_muertes`
  El estado de la partida guarda `puntos_ya_otorgados_por_muertes`.
- **Contagios:** no dan puntos.
- **Bonos:**
  - +2 por la primera muerte de la partida.
  - +1 por cada ciudad infectada por primera vez (la ciudad del paciente cero no cuenta). Bogotá también da +1 aquí.
  - +2 por cada tipo de ruta usado por primera vez.
  - +2 cuando una ciudad queda **aniquilada**: sus sanos bajan al 5 % o menos de su población inicial (`UMBRAL_VICTORIA` del motor, la misma regla que la victoria). Si es la capital (Bogotá), +4 (2 por la ciudad + 2 por ser capital).
- **Interfaz con el motor (Thomas):** el motor entrega cada día las muertes acumuladas y los eventos ("primera infección en X", "primer uso de una ruta de tipo Y", "X quedó aniquilada", "primera muerte"); el módulo de puntos hace la cuenta.

---

## 5. Respuesta del país — Responsable: Santiago — PROVISIONAL

> **Convención crítica de nombres de ciudades:** las claves JSON, propiedades y valores fijos (`nivel_alerta`, `tipo_medida`, `codigo`, `tipo_agente`, `estado`) siguen la sección 0 (`snake_case`, sin tildes). En cambio, los **nombres de ciudades** (`nombre`, claves de `modificadores_contagio.por_ciudad`, elementos de `alcance` y texto de `objetivo`) **conservan las tildes exactas** de `:Ciudad.nombre` en Neo4j y `ciudades.csv`: `"Bogotá"`, `"Medellín"`, `"Cúcuta"`, `"Ibagué"`, `"Montería"`, `"Popayán"`, `"Quibdó"`.

### 5.1 Retraso en la detección (`desapercibido` → `bajo_riesgo`)

Mientras `detectada == false`, al cierre de cada día se evalúa `random.random() < P_det`:

- **Techo de emergencia (detección forzada):** si `muertes_totales >= 500` o `(infectados_totales / poblacion_total) >= 0.05`, entonces `P_det = 1.0`.
- **Si no hay casos (`infectados_totales == 0` y `muertes_totales == 0`):** `P_det = 0.0`.
- **Caso general:**

```text
P_det = min(
    1.0,
    0.002 + (
        (visibilidad / 100) * (0.5 + 0.5 * (rapidez_sintomas / 100)) * (infectados_totales / poblacion_total) * 12
        + (muertes_totales / 800)
    ) * factor_ciudad
)
```

- **Probabilidad base (`0.002`):** fuera del paréntesis multiplicado por `factor_ciudad`; si `visibilidad == 0` y `muertes_totales == 0`, la probabilidad diaria de descubrimiento incidental en laboratorio es exactamente `0.2%`.
- **`factor_ciudad`:** se toma el **máximo** entre todas las ciudades con presencia del brote (`infectados > 0` o `muertos > 0`):
  - `1.5`: si el brote ya alcanzó Bogotá (`es_capital == true`) o cualquier ciudad grande (`poblacion >= 1.000.000`: Bogotá, Medellín, Cali, Barranquilla, Cartagena).
  - `1.0`: si el brote solo está en ciudades medianas (`300.000 <= poblacion < 1.000.000`).
  - `0.6`: si permanece restringido a ciudades pequeñas/apartadas (`poblacion < 300.000`: Tumaco, Quibdó, Leticia).
- **Calibración (`/ 800`):** incluso en Bogotá (`factor_ciudad = 1.5`), con 499 muertes y `visibilidad = 0`, `P_det ≈ 0.938 < 1.0`, de modo que la curva crece progresivamente y el techo de emergencia de 500 muertes sí tiene efecto real.

### 5.2 Niveles de alerta y escalamiento

Valores permitidos de `nivel_alerta`: `"desapercibido"`, `"bajo_riesgo"`, `"potencialmente_peligroso"`, `"crisis_total"`.

Se considera que una ciudad tiene **presencia** de la enfermedad si `infectados > 0` o `muertos > 0`.

| Nivel | Condición de entrada (basta cumplir una) |
|---|---|
| `desapercibido` | Estado inicial (`detectada == false`). |
| `bajo_riesgo` | `detectada == true`. |
| `potencialmente_peligroso` | `detectada == true` y: (a) infectados activos nacionales `>= 2.5%` de `poblacion_total`, (b) `muertes_totales >= 1.500`, o (c) presencia en `>= 8` de las 22 ciudades. |
| `crisis_total` | `detectada == true` y: (a) infectados activos nacionales `>= 12%` de `poblacion_total`, (b) `muertes_totales >= 25.000`, (c) presencia en `>= 16` de las 22 ciudades, o (d) Bogotá supera el `10%` de su población infectada o muerta (`(infectados + muertos) / poblacion >= 0.10`). |

- **Regla de descenso:** una vez `detectada == true`, el país nunca regresa a `"desapercibido"` (el mínimo es `"bajo_riesgo"`). Puede descender un nivel (`crisis_total → potencialmente_peligroso` si infectados activos nacionales `< 6.0%`; `potencialmente_peligroso → bajo_riesgo` si infectados activos nacionales `< 1.25%`) cuando se cumpla esa cota **y** las muertes diarias disminuyan (`muertes_hoy < muertes_diarias_previas`) durante **5 días consecutivos**.
- **Anti-rebote:** tras un descenso por control epidemiológico, los umbrales puramente acumulativos ya superados en el pasado (`muertes_totales`, ciudades históricamente afectadas) no re-escalan inmediatamente la alerta; el país solo vuelve a subir por **repunte activo** (infectados activos superan de nuevo el umbral del nivel superior o las muertes diarias vuelven a crecer por 2 días seguidos).

### 5.3 Cierres graduales de rutas (Neo4j `:RUTA`)

Porcentaje aplicado sobre `flujo_base`:
- `"abierta"` → `flujo_actual = flujo_base` (`100%`).
- `"restringida"` → `flujo_actual = round(flujo_base * 0.40)` (`40%`).
- `"casi_cerrada"` → `flujo_actual = max(1, round(flujo_base * 0.10))` (`10%`, manteniendo flujo mínimo esencial/clandestino).

Se define **ciudad foco** como toda ciudad que (estando el país al menos en `"bajo_riesgo"`) supera el **`1.5%` de su población infectada** o registra **`>= 50` muertes locales**. Los cierres se evalúan siempre sobre las **rutas salientes** (`(origen:Ciudad)-[r:RUTA]->()`) de cada ciudad.

| `nivel_alerta` | `vuelo` | `fluvial_maritimo` | `carretera` |
|---|---|---|---|
| `desapercibido` | `"abierta"` | `"abierta"` | `"abierta"` |
| `bajo_riesgo` | `"restringida"` (salidas de ciudades foco) | `"abierta"` | `"abierta"` |
| `potencialmente_peligroso` | `"casi_cerrada"` (foco) / `"restringida"` (resto del país) | `"restringida"` (foco) | `"restringida"` (solo salidas de foco) |
| `crisis_total` | `"casi_cerrada"` (nacional) | `"casi_cerrada"` (foco) / `"restringida"` (resto) | `"restringida"` (nacional); `"casi_cerrada"` solo si `muertos / poblacion > 0.15` **local de esa ciudad origen** |

- **Velocidad de reacción por ciudad origen:** ciudades grandes (`>= 1.000.000` hab., incluye Bogotá) aplican cambios en **0 días** (inmediato); medianas (`300.000–999.999` hab.) en **1 día**; pequeñas (`< 300.000` hab.) en **2 a 3 días** (`random.randint(2, 3)`).

### 5.4 Presión social (`presion_social`) y reapertura de rutas

`presion_social` vive en `[0.0, 100.0]` e inicia en `0.0`. Al final de cada día:

```text
delta_rutas   = 10.0 * (0.4 * n_restringidas + 1.0 * n_casi_cerradas) / total_rutas
delta_medidas = sum(costo_diario de cada medida sanitaria activa en la tabla 5.5)
```

- Con `total_rutas = 138` (rutas dirigidas en Neo4j), cerrar la totalidad del mapa aporta hasta `+10.0/día`, en proporción coherente con el costo de las medidas sanitarias (`+0.8` a `+2.2/día` por medida según tabla 5.5; no se aplica ningún costo genérico adicional).
- **Recuperación pasiva:** si `nivel_alerta` está en `("desapercibido", "bajo_riesgo")`, `n_casi_cerradas == 0` y no hay medidas sanitarias activas, `presion_social` desciende `-2.0` puntos/día (mínimo `0.0`).
- **Reapertura por alivio epidemiológico:** si una ciudad baja a `< 0.3%` de infectados activos durante **4 días consecutivos**, sus rutas salientes retroceden gradualmente un escalón (`"casi_cerrada" → "restringida" → "abierta"`).
- **Reapertura por desborde social:** si `presion_social >= 85.0` (con enfriamiento mínimo de **4 días** entre episodios de protesta para evitar bucles continuos), estallan protestas: se relajan **2 rutas aleatorias** que estén en `"casi_cerrada"` o `"restringida"` (bajando un escalón cada una), `presion_social` baja **`-20.0`** puntos y se registra una decisión `tipo_medida = "rebeldia_social"`.

### 5.5 Medidas específicas por tipo de agente

| Agente | `codigo` (`snake_case`) | Activación y alcance | Efecto base medible (claves de `modificadores_contagio`) | Duración / Costo |
|---|---|---|---|---|
| `virus` | `campana_tapabocas_y_aislamiento` | `bajo_riesgo+` y (`transmision_aire >= 25` o `visibilidad >= 20`). Local: ciudades con `urbano_pct >= 75`. | `transmision_aire_mult` (`-30%`), `infectividad_mult` (`-15%`) local. | Fija mientras dure la alerta (`dias_restantes: null`). `+1.2` presión/día. |
| `virus` | `cierre_espacios_cerrados_y_vacunacion_emergencia` | `potencialmente_peligroso+` y `cura_pct >= 40`. Alcance nacional (`["Nacional"]`). | `infectividad_mult` (`-35%`), `letalidad_mult` (`-20%`) global. | Fija mientras dure la alerta (`dias_restantes: null`). `+2.0` presión/día. |
| `bacteria` | `cloracion_y_potabilizacion_agua` | `bajo_riesgo+` y (`transmision_agua >= 25` o foco en ciudad con `agua_potable_pct < 70`). Local: ciudades con `agua_potable_pct < 75`. | `transmision_agua_mult` (`-50%`) local. | 10 días (renovable). `+0.8` presión/día. |
| `bacteria` | `distribucion_antibioticos_masiva` | `potencialmente_peligroso+`. Alcance nacional (`["Nacional"]`). | `infectividad_mult` (`-25%`), `letalidad_mult` (`-40%`) global, escalados por `(1 - resistencia_cura / 100)`. | Fija mientras dure la alerta (`dias_restantes: null`). `+1.0` presión/día. |
| `hongo` | `desinfeccion_antifungica_y_deshumidificacion` | `bajo_riesgo+`. Local: ciudades cálidas/húmedas (`temperatura_c >= 25` y `altitud_m < 1000`). | `transmision_contacto_mult` (`-35%`), `resistencia_ambiental_mult` (`-20%`) local. | 7 días (renovable). `+1.0` presión/día. |
| `hongo` | `cuarentena_estricta_zonas_humedas` | `potencialmente_peligroso+`. Local: cada ciudad cálida (`temperatura_c >= 24` y `altitud_m <= 1200`) que supere `3%` de infectados. | `infectividad_mult` (`-45%`), `transmision_aire_mult` (`-30%`, corresponde a propagación por esporas según `mutaciones.csv`) local. | Activa en esa ciudad mientras infectados `> 1%` (`dias_restantes: null`). `+2.2` presión/día. |
| `parasito` | `fumigacion_aerea_y_control_vectores` | `bajo_riesgo+` y (`transmision_vector >= 25` o foco en ciudad con `altitud_m < 1800`). Local: ciudades con `altitud_m < 1800`. | `transmision_vector_mult` (`-55%`) local. | 8 días (renovable). `+1.1` presión/día. |
| `parasito` | `entrega_toldillos_y_antiparasitarios` | `potencialmente_peligroso+`. Local: ciudades con `altitud_m < 1800`, más cualquier ciudad de montaña (`altitud_m >= 1800`) con `> 2%` infectados. | `transmision_vector_mult` (`-25%` adicional), `letalidad_mult` (`-30%`) local. | Fija mientras dure la alerta (`dias_restantes: null`). `+0.9` presión/día. |

- **Combinación de multiplicadores y ruido:** cada reducción porcentual `r` recibe el ruido diario de eficacia (`r_real = r * random.uniform(0.90, 1.10)`), dando un factor `(1.0 - r_real)`. Cuando varias medidas afectan el mismo atributo, sus factores se **multiplican** con piso mínimo `0.15` (ninguna transmisión llega exactamente a `0.0`).
- **Cómo lo aplica el motor (Thomas):** para cada ciudad y atributo, `mult_efectivo = global[clave] * por_ciudad.get(ciudad, {}).get(clave, 1.0)`. `por_ciudad` solo incluye ciudades con al menos un multiplicador distinto de `1.0`.

### 5.6 Avance de la cura (`cura_pct`: 0.0 a 100.0)

Inicia en `0.0%` y solo avanza cuando `detectada == true`:

```text
avance_base       = base_alerta + min(1.0, 1.5 * (muertes_totales / poblacion_total) * 100)
factor_resist     = 1.0 - 0.75 * (resistencia_cura / 100)
factor_cientifico = 1.0 - 0.15 * n_ciudades_cientificas_colapsadas
delta_cura        = avance_base * factor_resist * factor_cientifico * random.uniform(0.85, 1.15)
cura_pct          = min(100.0, max(0.0, cura_pct - penalizacion_mutacion + delta_cura))
```

- **`base_alerta`:** `bajo_riesgo = 0.4`, `potencialmente_peligroso = 1.1`, `crisis_total = 2.2` (%/día).
- **`factor_resist`:** incluso con `resistencia_cura = 100`, conserva un `25%` de velocidad mínima.
- **`n_ciudades_cientificas_colapsadas`:** cuántas ciudades de `{"Bogotá", "Medellín", "Cali"}` tienen `muertos / poblacion > 0.50` (`0` a `3`, hasta `-45%`).
- **`penalizacion_mutacion`:** si `detectada == true` y `atributos_enfermedad.resistencia_cura > resistencia_cura_previa`, se resta `3.0%` al progreso acumulado (mínimo `0.0%`) y se registra una noticia `tipo_medida = "retroceso_cura"`. En el día 1 de la partida se inicializa `resistencia_cura_previa` con el valor base del agente para evitar falsos retrocesos iniciales.
- Al alcanzar `cura_pct == 100.0`, se emite `tipo_medida = "cura_completada"`; el motor (rol 1 / rol 4) evalúa la derrota del jugador.

### 5.7 Aleatoriedad y variabilidad entre partidas

1. **Detección inicial:** tirada diaria `random.random() < P_det`.
2. **Incumplimiento local (rebeldía):** `15%` de probabilidad (`30%` si `presion_social > 60`) de que una ciudad ignore un cierre o medida nueva ese día, retrasándolo 1 turno y generando una noticia `rebeldia_social`.
3. **Ruido en eficacia y cura:** `±10%` diario en la eficacia de medidas sanitarias y `±15%` diario en `delta_cura`.

### 5.8 Entrada y salida del módulo (`PaisInput` y `PaisOutput`)

En partida real, el motor de contagio llama directamente en Python a `app.pais.servicio.evaluar_dia(entrada: PaisInput) -> PaisOutput` (regla de capas del `README.md`). El módulo mantiene en memoria el estado interno de la partida activa (`detectada`, `nivel_alerta`, `cura_pct`, `tasa_cura_diaria`, `presion_social`, `medidas_activas`, `dias_bajo_umbral`, `dias_alivio_por_ciudad`, `acciones_pendientes`, `muertes_totales_previas`, `muertes_diarias_previas`, `resistencia_cura_previa`, `ultimo_dia_protesta`).

**Entrada del día (`PaisInput`):**
> Nota: `atributos_enfermedad` lleva siempre los 11 atributos de la sección 2, incluido `velocidad_mutacion` (obligatorio). El país no lo usa en sus fórmulas: solo afecta el costo de las mutaciones (sección 2).

```json
{
  "partida_id": 1,
  "dia": 14,
  "tipo_agente": "bacteria",
  "atributos_enfermedad": {
    "infectividad": 35,
    "transmision_aire": 10,
    "transmision_agua": 45,
    "transmision_vector": 5,
    "transmision_contacto": 20,
    "resistencia_ambiental": 30,
    "resistencia_cura": 15,
    "letalidad": 12,
    "rapidez_sintomas": 25,
    "visibilidad": 30,
    "velocidad_mutacion": 50
  },
  "ciudades": [
    {
      "nombre": "Quibdó",
      "poblacion": 141778,
      "sanos": 135800,
      "infectados": 5678,
      "muertos": 300,
      "es_capital": false,
      "altitud_m": 43,
      "temperatura_c": 27.0,
      "urbano_pct": 85.57,
      "agua_potable_pct": 25.2
    }
  ]
}
```

**Salida del día (`PaisOutput`) y formato de decisión (`DecisionPais`):**

Valores permitidos de `tipo_medida`: `"deteccion_brote"`, `"cambio_alerta"`, `"cierre_ruta"`, `"reapertura_ruta"`, `"medida_sanitaria"`, `"rebeldia_social"`, `"retroceso_cura"`, `"cura_completada"`.

```json
{
  "detectada": true,
  "nivel_alerta": "potencialmente_peligroso",
  "cura_pct": 18.45,
  "tasa_cura_diaria": 1.05,
  "presion_social": 34.2,
  "medidas_activas": [
    {
      "codigo": "cloracion_y_potabilizacion_agua",
      "alcance": ["Buenaventura", "Tumaco", "Quibdó", "Leticia"],
      "dias_restantes": 8
    }
  ],
  "modificadores_contagio": {
    "global": {
      "infectividad_mult": 1.0,
      "transmision_aire_mult": 1.0,
      "transmision_agua_mult": 1.0,
      "transmision_vector_mult": 1.0,
      "transmision_contacto_mult": 1.0,
      "resistencia_ambiental_mult": 1.0,
      "letalidad_mult": 1.0
    },
    "por_ciudad": {
      "Quibdó": {
        "infectividad_mult": 1.0,
        "transmision_aire_mult": 1.0,
        "transmision_agua_mult": 0.5,
        "transmision_vector_mult": 1.0,
        "transmision_contacto_mult": 1.0,
        "resistencia_ambiental_mult": 1.0,
        "letalidad_mult": 1.0
      }
    }
  },
  "rutas_actualizadas": 6,
  "decisiones_dia": [
    {
      "tipo_medida": "cierre_ruta",
      "objetivo": "Quibdó -> Medellín (vuelo)",
      "dia": 14,
      "motivo": "Infección local en Quibdó alcanzó 4.0%",
      "noticia": "Aerocivil restringe al 40% los vuelos salientes desde Quibdó para contener el brote."
    }
  ]
}
```

### 5.9 Tablas PostgreSQL del módulo (a coordinar con rol 4)

- `decisiones_pais`: `id SERIAL PK`, `partida_id INT FK REFERENCES partidas(id)`, `dia INT`, `tipo_medida VARCHAR(40)`, `objetivo VARCHAR(120)`, `motivo TEXT`, `noticia TEXT`, `creado_en TIMESTAMP DEFAULT NOW()`.
- `historial_pais_dia`: `partida_id INT FK REFERENCES partidas(id)`, `dia INT`, `detectada BOOLEAN`, `nivel_alerta VARCHAR(30)`, `cura_pct NUMERIC(5,2)`, `presion_social NUMERIC(5,2)`, `PRIMARY KEY (partida_id, dia)` (usar `ON CONFLICT (partida_id, dia) DO UPDATE` para idempotencia en pruebas).

### 5.10 Decisiones de diseño de la respuesta del país

| Decisión | Por qué | Qué descartamos y por qué |
|---|---|---|
| Detección probabilística con base `0.002`, divisor `/ 800` y techo en `500` muertes o `5%` infectados | Crea tensión estratégica al estilo *Plague Inc.*: matar rápido alerta al país, pero enfermedades silenciosas no son inmunes para siempre y el techo de 500 muertes sí es alcanzable incluso en Bogotá (`factor = 1.5`) | Divisor `/ 150`: en Bogotá llegaba a `100%` con solo 100 muertes, anulando el techo de 500; umbral fijo único: hacía todas las partidas predecibles |
| Nombres de ciudades con tildes exactas de Neo4j en JSON y consultas Cypher | Garantiza cruce 1:1 con `:Ciudad.nombre` en `ciudades.csv` y evita fallos silenciosos en `por_ciudad` y cierres de rutas | Quitar tildes a las ciudades en rol 3: rompía la compatibilidad con el mapa cargado por Thomas |
| Descenso de alerta basado en métricas activas con regla anti-rebote | Permite que el país relaje la alerta si el brote se contiene por 5 días sin rebotar al turno siguiente por muertes acumuladas del pasado | Evaluar solo umbrales acumulativos en cada turno: impedía descender o generaba oscilación diaria |
| Presión social escalada (`× 10.0` sobre proporción de 138 rutas) + costo específico por medida sanitaria | Balancea el impacto de cerrar rutas (hasta `+10/día`) frente al costo propio de cada medida (`+0.8` a `+2.2/día`) y evita contradicciones entre reglas | Dividir sin escala por 138 (`<= +1.0/día` incluso cerrando todo) y costo plano de `+1.5` por medida |
| 7 multiplicadores en `modificadores_contagio` (incluyendo `resistencia_ambiental_mult`) y esporas mapeadas a `transmision_aire_mult` | Alinea el 100% de las medidas de los 4 agentes (en especial hongo) con los atributos reales de `mutaciones.csv` de Diana | Dejar solo 6 multiplicadores o inventar una clave aparte para esporas que el motor de contagio no consumiría |
| Cierres por ciudad foco (salidas) + criterio local `> 15%` muertes para `carretera` `casi_cerrada` en `crisis_total` | Aprovecha las rutas dirigidas de Neo4j para contener focos gradualmente sin bloquear todo el mapa de golpe | Cerrar todas las rutas del país desde el primer caso o bloquear carreteras al 0% |
| Estado en memoria + invalidación de Redis y reinicio integral en `POST /pais/reiniciar` | Coherente con la decisión de una sola partida activa a la vez; evita datos obsoletos de partidas anteriores en memoria, Neo4j y Redis | Reiniciar solo Neo4j dejando `cura_pct`, `nivel_alerta` o caché de rutas con basura de la partida previa |
| Llamada directa en Python (`pais.servicio.evaluar_dia`) + endpoint de soporte `POST /pais/evaluar` | Respeta la separación de capas en ejecución real y permite probar el módulo completo desde Swagger (`/docs`) sin bloquearse por rol 1 ni rol 4 | Acoplar el motor por HTTP interno (latencia innecesaria) o no tener forma de probar el día completo de forma aislada |

---

## 6. Partidas y PostgreSQL — Responsable: rol 4 — ACORDADO

Todas las tablas se crean con un script SQL plano (`CREATE TABLE IF NOT EXISTS`), así que se puede correr varias veces. Los nombres de ciudades conservan las tildes exactas de `:Ciudad.nombre` (ver la convención de la sección 5).

### Reglas generales de la partida

- **Una sola partida `activa` o `pausada` a la vez** (consistente con la sección 1). Antes de crear una partida, el servicio revisa con un `SELECT` que no haya otra; si la hay, responde error.
- **Id de la enfermedad en Neo4j = `str(partida_id)`.** Ejemplo: la partida `7` tiene el nodo `(:Enfermedad {id: "7"})`. Así hay un solo id que recordar.
- **Reanudar solo funciona mientras uvicorn siga corriendo**, porque el estado de las ciudades vive en memoria (`motor.estado`) y el del país en `pais.servicio._estado`. Si el servidor se reinicia, al arrancar se pasan a `"perdida"` todas las partidas `activa` o `pausada` y se borra `partida:activa` de Redis. Es una decisión consciente para la demo.
- **Ranking:** solo partidas `"ganada"`, ordenadas por menos días (`dia_actual ASC`) y, en caso de empate, por la que terminó primero (`terminada_en ASC`). Se hace con un `JOIN` de `partidas`, `jugadores` y `enfermedades`.

### Fin de la partida (definido por el enunciado)

- **Victoria (`"ganada"`):** la suma de `sanos` de todas las ciudades queda en el 5 % o menos de la población inicial del país (`UMBRAL_VICTORIA = 0.05` en `contagio/motor.py`; unas 1.135.524 personas con el mapa actual). No se pide `0` porque el modelo es SIS: los recuperados vuelven a ser sanos, y llegar a `0` exigía matar a toda la población (unos 330 días), mucho después de que la cura llega al 100 %.
- **Derrota (`"perdida"`):** `cura_pct` llega a `100`.
- **Quién lo detecta:** el motor, al cerrar cada día, y llama a `partidas.servicio.terminar(partida_id, resultado)`.
- El endpoint `POST /partidas/{id}/terminar` con `{"resultado"}` se usa para pruebas desde `/docs` y para el botón **"abandonar"** del frontend, que siempre manda `"perdida"`.

### Tabla `jugadores`

| Columna | Tipo | Notas |
|---|---|---|
| `id` | `SERIAL` | PK |
| `nombre` | `TEXT` | `UNIQUE NOT NULL` |
| `creado_en` | `TIMESTAMP` | `DEFAULT now()` |

| Decisión | Por qué | Qué descartamos y por qué |
|---|---|---|
| El jugador se identifica solo por `nombre` | Es una demo local; basta con escribir un nombre al crear la partida (si ya existe, se reutiliza) | Usuarios con contraseña: no aporta nada a la materia y agrega complejidad |
| `nombre` es `UNIQUE` | El ranking agrupa por jugador sin confundir dos personas con el mismo nombre | Permitir repetidos: el ranking quedaría ambiguo |

### Tabla `partidas`

| Columna | Tipo | Notas |
|---|---|---|
| `id` | `SERIAL` | PK |
| `jugador_id` | `INT NOT NULL` | FK → `jugadores(id)` |
| `estado` | `TEXT NOT NULL` | `"activa"`, `"pausada"`, `"ganada"`, `"perdida"` (con `CHECK`) |
| `dia_actual` | `INT NOT NULL` | `DEFAULT 0`; lo actualiza `guardar_dia` |
| `ciudad_inicial` | `TEXT NOT NULL` | Nombre con tildes, igual que en Neo4j |
| `creado_en` | `TIMESTAMP` | `DEFAULT now()` |
| `terminada_en` | `TIMESTAMP NULL` | Se llena al pasar a `"ganada"` o `"perdida"` |

Transiciones de `estado`: `activa → pausada → activa`, y `activa | pausada → ganada | perdida`. Una partida `ganada` o `perdida` ya no cambia.

| Decisión | Por qué | Qué descartamos y por qué |
|---|---|---|
| `estado` como texto con `CHECK` | Se lee directo en Adminer y se valida en la base | Tipo `ENUM` de PostgreSQL: más difícil de modificar; números (0, 1, 2…): no se entienden al leer la tabla |
| `dia_actual` en la partida | El ranking ordena por días sin recorrer el historial | Calcular `MAX(dia)` del historial en cada consulta: más lento y más difícil de explicar |
| `terminada_en` nulo mientras se juega | Sirve para desempatar el ranking y para saber si la partida terminó | Columna booleana `terminada`: repite lo que ya dice `estado` |
| La regla de "una sola partida activa o pausada" se valida en el servicio | Es un `SELECT` fácil de leer y de explicar | Índice único parcial en PostgreSQL: correcto, pero más difícil de explicar en la presentación |

### Tabla `enfermedades`

| Columna | Tipo | Notas |
|---|---|---|
| `id` | `SERIAL` | PK |
| `partida_id` | `INT NOT NULL UNIQUE` | FK → `partidas(id)`; una enfermedad por partida |
| `nombre` | `TEXT NOT NULL` | El nombre que escribe el jugador |
| `agente` | `TEXT NOT NULL` | `"virus"`, `"bacteria"`, `"hongo"`, `"parasito"` (con `CHECK`) |

| Decisión | Por qué | Qué descartamos y por qué |
|---|---|---|
| Una fila por partida (`partida_id UNIQUE`) | Cada partida tiene exactamente una enfermedad | Reutilizar una enfermedad en varias partidas: no lo pide el juego |
| Atributos y mutaciones **no** se guardan aquí | Viven en Neo4j (secciones 2 y 3); no se duplican | Copiar los 11 atributos en columnas: dos fuentes de verdad que se desincronizan |
| El nodo en Neo4j usa `id = str(partida_id)` | Un solo id para PostgreSQL y Neo4j | Usar `enfermedades.id` como id en Neo4j: obliga a manejar dos ids distintos |
| `agente` vive solo aquí, no en `partidas` | El tipo de agente es propiedad de la enfermedad, no de la partida; es igual que en Neo4j `(:Enfermedad)-[:ES_DE_TIPO]->(:TipoAgente)`. Para el ranking o para listar partidas se hace un `JOIN` `partidas`–`enfermedades` | Guardarlo también en `partidas`: el mismo dato en dos tablas que se pueden desincronizar |

### Tabla `historial_ciudad_dia`

| Columna | Tipo | Notas |
|---|---|---|
| `partida_id` | `INT NOT NULL` | FK → `partidas(id)` |
| `dia` | `INT NOT NULL` | — |
| `ciudad` | `TEXT NOT NULL` | Nombre con tildes, igual que en Neo4j |
| `sanos` | `INT NOT NULL` | — |
| `infectados` | `INT NOT NULL` | — |
| `muertos` | `INT NOT NULL` | Acumulados |
| PK | | `(partida_id, dia, ciudad)` |

| Decisión | Por qué | Qué descartamos y por qué |
|---|---|---|
| Una fila por ciudad y día (22 filas por día) | Permite graficar la evolución de cualquier ciudad con un `SELECT` simple | Guardar un JSON con todas las ciudades por día: no se puede consultar con SQL normal |
| PK compuesta `(partida_id, dia, ciudad)` | Impide guardar dos veces el mismo día; se inserta con `ON CONFLICT ... DO UPDATE` para poder repetir pruebas | Columna `id SERIAL`: permitiría filas duplicadas |
| `ciudad` como texto, sin FK | Las ciudades viven en Neo4j, no en PostgreSQL | Copiar las ciudades a una tabla de PostgreSQL solo para la FK: duplica el mapa |
| `INT` para personas | La ciudad más grande (Bogotá) cabe de sobra en un `INT` | `BIGINT`: innecesario |

### Tabla `historial_partida_dia`

| Columna | Tipo | Notas |
|---|---|---|
| `partida_id` | `INT NOT NULL` | FK → `partidas(id)` |
| `dia` | `INT NOT NULL` | — |
| `puntos_ganados` | `INT NOT NULL` | Puntos ganados ese día (muertes + bonos, sección 4) |
| `puntos_disponibles` | `INT NOT NULL` | Saldo al cerrar el día, después de compras |
| `cura_pct` | `NUMERIC(5,2) NOT NULL` | 0.00 a 100.00 (sección 5.6) |
| PK | | `(partida_id, dia)` |

| Decisión | Por qué | Qué descartamos y por qué |
|---|---|---|
| Tabla aparte para los datos de la partida por día | Puntos y cura son de toda la partida, no de una ciudad | Repetirlos en las 22 filas de `historial_ciudad_dia` |
| Se guardan `puntos_ganados` y `puntos_disponibles` | Con los dos se ve cuánto ganó y cuánto gastó cada día | Solo el saldo: no se distingue ganancia de gasto |
| `cura_pct` aquí además de en `historial_pais_dia` | Este historial lo escribe partidas y sirve para la pantalla de fin de partida sin depender del módulo país | Leer siempre de `historial_pais_dia`: acopla partidas al país |

### Funciones públicas de `partidas.servicio` (para otros módulos)

| Función | Quién la llama | Qué hace |
|---|---|---|
| `guardar_dia(partida_id, dia, ciudades, puntos_ganados, puntos_disponibles, cura_pct)` | Motor, al cerrar cada día | Guarda `historial_ciudad_dia` y `historial_partida_dia` y actualiza `dia_actual`. `ciudades` es una lista de `{nombre, sanos, infectados, muertos}`; `nombre` se guarda en la columna `ciudad` |
| `terminar(partida_id, resultado)` | Motor, al detectar el fin; también el endpoint `/terminar` | Pasa la partida a `"ganada"` o `"perdida"` y borra `ranking:top10` y `partida:activa` de Redis |
| `esta_activa(partida_id) -> bool` | Motor, en `/contagio/avanzar-dia` | `True` solo si la partida existe y está `"activa"`; `False` si no existe, está pausada o terminó. No lanza excepciones |

### Acordado con el equipo

Integrado en `main`: `crear_partida` llama a `mutaciones.servicio.crear_enfermedad(str(partida_id), nombre, agente)` (Diana) antes de reiniciar el país; el motor (Thomas) llama a `guardar_dia`, `terminar` y `esta_activa`; y las tablas `decisiones_pais` e `historial_pais_dia` (Santiago) se crean en `scripts/crear_tablas.sql`, después de `partidas`.

---

## 7. Estado de la partida que recibe el frontend — ACORDADO

`POST /contagio/avanzar-dia` y `GET /contagio/estado` devuelven `EstadoPartida` (`app/contagio/esquemas.py`). Ejemplo real del día 4 de una partida con virus desde Bogotá; `ciudades` trae las 22 ciudades y aquí se muestran 2:

```json
{
  "dia": 4,
  "agente": "virus",
  "atributos": {
    "rapidez_sintomas": 80,
    "transmision_agua": 10,
    "resistencia_ambiental": 20,
    "transmision_vector": 20,
    "velocidad_mutacion": 90,
    "infectividad": 60,
    "visibilidad": 40,
    "transmision_aire": 70,
    "transmision_contacto": 50,
    "letalidad": 20,
    "resistencia_cura": 10
  },
  "ciudades": [
    {
      "nombre": "Bogotá",
      "poblacion": 7937898,
      "sanos": 7937839,
      "infectados": 56,
      "muertos": 3,
      "aniquilada": false
    },
    {
      "nombre": "Medellín",
      "poblacion": 2634570,
      "sanos": 2634570,
      "infectados": 0,
      "muertos": 0,
      "aniquilada": false
    }
  ],
  "resultado": null,
  "eventos_dia": {
    "primera_muerte": false,
    "ciudades_infectadas_nuevas": 0,
    "tipos_ruta_nuevos": 0,
    "ciudades_aniquiladas": 0,
    "capital_aniquilada": false
  },
  "pais": {
    "detectada": false,
    "nivel_alerta": "desapercibido",
    "cura_pct": 0.0,
    "tasa_cura_diaria": 0.0,
    "presion_social": 0.0,
    "medidas_activas": [],
    "modificadores_contagio": {
      "global": {
        "infectividad_mult": 1.0,
        "transmision_aire_mult": 1.0,
        "transmision_agua_mult": 1.0,
        "transmision_vector_mult": 1.0,
        "transmision_contacto_mult": 1.0,
        "resistencia_ambiental_mult": 1.0,
        "letalidad_mult": 1.0
      },
      "por_ciudad": {}
    },
    "rutas_actualizadas": 0,
    "decisiones_dia": []
  }
}
```

- `resultado`: `null` mientras se juega; `"ganada"` o `"perdida"` cuando el motor detecta el fin (sección 6). Abandonar no lo cambia: el frontend lo sabe por la respuesta de `POST /partidas/{id}/terminar`.
- `atributos`: los 11 atributos de la sección 2, con las mutaciones compradas ya aplicadas.
- `eventos_dia`: los eventos del día que dan bonos de puntos (sección 4).
- `pais`: la salida del país del día (sección 5); `null` en el día 0, antes de que el país evalúe el primer día.

---

## 8. Endpoints

| Método | Ruta | Responsable | Recibe | Devuelve | Estado |
|---|---|---|---|---|---|
| GET | `/health` | Thomas | — | `{"neo4j": "ok", "postgres": "ok", "redis": "ok"}` | ACORDADO |
| GET | `/contagio/ciudades/total` | Thomas | — | `{"total": int}` | ACORDADO (ejemplo) |
| GET | `/contagio/mapa` | Thomas | — | `{"ciudades": [...], "rutas": [...]}` (22 ciudades, 138 rutas con `origen` y `destino`) | ACORDADO |
| GET | `/pais/estado` | Santiago | — | `detectada`, `nivel_alerta`, `cura_pct`, `tasa_cura_diaria`, `presion_social`, `medidas_activas` | ACORDADO |
| GET | `/pais/decisiones/{partida_id}` | Santiago | `partida_id`, `limit` (opt, default `50`) | `list[DecisionPais]` (ordenadas por `dia DESC, id DESC`) | ACORDADO |
| GET | `/pais/cura/{partida_id}` | Santiago | `partida_id` | `list[{dia, cura_pct, nivel_alerta, presion_social}]` | ACORDADO |
| POST | `/pais/reiniciar` | Santiago | — | `{"ok": true, "rutas_restauradas": int}` — restaura las 138 rutas en Neo4j (`abierta`, `flujo_actual = flujo_base`), reinicia el estado en memoria del país e invalida las claves de rutas en Redis | ACORDADO |
| POST | `/pais/evaluar` | Santiago | `PaisInput` | `PaisOutput` — endpoint de soporte para pruebas aisladas desde Swagger (`/docs`); en partida real el motor llama directo en Python a `app.pais.servicio.evaluar_dia(...)` | ACORDADO |
| POST | `/partidas` | rol 4 | `{"jugador": "Ana", "nombre_enfermedad": "Gripe X", "agente": "virus", "ciudad_inicial": "Bogotá"}` | `201` con `Partida`: `{"id": 7, "jugador": "Ana", "nombre_enfermedad": "Gripe X", "agente": "virus", "ciudad_inicial": "Bogotá", "estado": "activa", "dia_actual": 0, "creado_en": "2026-12-08T15:00:00", "terminada_en": null}`. El id de la enfermedad en Neo4j es `str(id)`. Error `409` si ya hay una partida activa o pausada, si la ciudad no existe o si el árbol de mutaciones no está cargado en Neo4j (correr antes `POST /mutaciones/arbol/cargar`); en esos casos no queda ninguna fila nueva en PostgreSQL. `422` si `agente` no es válido o si `jugador` o `nombre_enfermedad` vienen vacíos o solo con espacios | ACORDADO |
| POST | `/partidas/{id}/pausar` | rol 4 | `id` | `Partida` (igual que arriba) con `"estado": "pausada"` — error `409` si no está `activa`; `404` si no existe | ACORDADO |
| POST | `/partidas/{id}/reanudar` | rol 4 | `id` | `Partida` con `"estado": "activa"` — error `409` si no está `pausada`; `404` si no existe | ACORDADO |
| POST | `/partidas/{id}/terminar` | rol 4 | `id` + `{"resultado": "ganada"}` o `{"resultado": "perdida"}` | `Partida` con `"estado": "ganada"` y `"terminada_en": "2026-12-08T15:30:00"` — error `409` si ya terminó; `404` si no existe; `422` si `resultado` no es válido. Para pruebas desde `/docs` y el botón "abandonar" (`"perdida"`); en partida real lo llama el motor (sección 6) | ACORDADO |
| GET | `/partidas/ranking` | rol 4 | — | `[{"posicion": 1, "jugador": "Ana", "nombre_enfermedad": "Gripe X", "agente": "virus", "dias": 42, "fecha": "2026-12-08T15:30:00"}]` (máximo 10; `fecha` = `terminada_en` en ISO) | ACORDADO |
| GET | `/partidas/en-curso` | rol 4 | — | `Partida` en estado `activa` o `pausada` — error `404` si no hay ninguna. Busca el id en Redis (`partida:activa`) y, si no está, en PostgreSQL | ACORDADO |
| GET | `/partidas/{id}` | rol 4 | `id` | `Partida` — error `404` si no existe. Se usa en la pantalla de Fin de partida | ACORDADO |

Cada módulo agrega aquí sus endpoints con el prefijo de su router: `/contagio`, `/mutaciones`, `/pais`, `/partidas`.

---

## 9. Claves de Redis — ACORDADO

| Clave | Qué guarda | Expira | Se invalida cuando | Responsable |
|---|---|---|---|---|
| `mapa:rutas:activas` | Lista de rutas `:RUTA` con `estado` y `flujo_actual` leídas por el motor cada día | `300s` | Rol 3 cierra o reabre rutas en Neo4j, o se ejecuta `POST /pais/reiniciar` (`redis.delete`) | Rol 1 (lee/escribe) y Rol 3 (invalida) |
| `mapa:completo` | JSON completo de ciudades y rutas del mapa (`GET /contagio/mapa`) | `300s` | Rol 3 cierra o reabre rutas en Neo4j, o se ejecuta `POST /pais/reiniciar` (`redis.delete`) | Rol 1 (lee/escribe) y Rol 3 (invalida) |
| `ranking:top10` | JSON del top 10 de `GET /partidas/ranking` | `60s` | Termina cualquier partida: se borra dentro de `partidas.servicio.terminar()` (`redis.delete`), que lo llaman tanto el endpoint como el motor | Rol 4 |
| `partida:activa` | `id` de la partida `activa` o `pausada` (texto, ej. `"7"`) | No expira | La partida termina: se borra dentro de `partidas.servicio.terminar()`; o arranca el servidor y se marcan como `"perdida"` las partidas sin terminar (`redis.delete`) | Rol 4 |
| `mutaciones:disponibles:{id}` | JSON de las mutaciones que la enfermedad `{id}` puede comprar (`GET /mutaciones/enfermedades/{id}/disponibles`) | `300s` (`setex`) | Se compra una mutación o se crea la enfermedad (`redis.delete` de su clave); se recarga el árbol con `POST /mutaciones/arbol/cargar` (borra todas con `scan_iter("mutaciones:disponibles:*")`) | Rol 2 (Diana) |

Por qué se cachean:

- `ranking:top10`: la pantalla de ranking se abre muchas veces y el resultado cambia solo cuando termina una partida, así que no vale la pena repetir el `JOIN` con `ORDER BY` cada vez.
- `partida:activa`: casi todas las acciones del juego necesitan saber cuál es la partida en curso; leer una clave de Redis evita un `SELECT` a PostgreSQL en cada día y en cada endpoint. Se lee en `GET /partidas/en-curso` con cache-aside: primero Redis; si la clave no está, se busca en PostgreSQL y se vuelve a guardar. Si la clave apunta a una partida que ya terminó (dato viejo), se borra y se responde 404.