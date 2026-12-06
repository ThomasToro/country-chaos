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
| `rapidez_sintomas` | Letalidad | Qué tan rápido enferma y mata |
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
  - +1 por cada ciudad infectada por primera vez (la ciudad del paciente cero no cuenta). Bogotá también da +1 aquí.
  - +2 por cada tipo de ruta usado por primera vez.
  - +2 cuando una ciudad queda **sin ningún sano** (aniquilada). Si es la capital (Bogotá), +4 (2 por la ciudad + 2 por ser capital).
- **Interfaz con el motor (Thomas):** el motor entrega cada día las muertes acumuladas y los eventos ("primera infección en X", "primer uso de una ruta de tipo Y", "X quedó sin sanos"); el módulo de puntos hace la cuenta.

---

## 5. Respuesta del país — Responsable: rol 3 — PENDIENTE

- Niveles de alerta y qué los activa:
- **Entrada del módulo** (qué datos del estado del día recibe):
- **Salida del módulo** (formato de una decisión: tipo de medida, ruta o ciudad afectada, día, motivo, texto de la noticia):

---

## 6. Partidas y PostgreSQL — Responsable: rol 4 — PENDIENTE

Tablas y columnas:

- `jugadores`:
- `partidas`:
- `enfermedades`:
- `historial_ciudad_dia` (sanos, infectados, muertos por ciudad y día):
- Otras (decisiones del país, puntos, cura…):

---

## 7. Estado de la partida que recibe el frontend — PENDIENTE

Ejemplo completo del JSON que el backend manda en cada día. Este ejemplo es el que se usa como mock en el frontend.

```json
{
  "PENDIENTE": "armar cuando estén las secciones 1 a 6"
}
```

---

## 8. Endpoints

| Método | Ruta | Responsable | Recibe | Devuelve | Estado |
|---|---|---|---|---|---|
| GET | `/health` | Thomas | — | `{"neo4j": "ok", "postgres": "ok", "redis": "ok"}` | ACORDADO |
| GET | `/contagio/ciudades/total` | Thomas | — | `{"total": int}` | ACORDADO (ejemplo) |

Cada módulo agrega aquí sus endpoints con el prefijo de su router: `/contagio`, `/mutaciones`, `/pais`, `/partidas`.

---

## 9. Claves de Redis — PENDIENTE

| Clave | Qué guarda | Expira | Se invalida cuando | Responsable |
|---|---|---|---|---|
| | | | | |