# Bitácora de Desarrollo
## Dashboard Meteorológico — Proyecto ANN Métodos Numéricos
### Estaciones 7GT-EEP (San Luis Talpa) y 7GT-UES (Universidad de El Salvador)

---

## ¿Qué es una bitácora en este contexto?

Una **bitácora de desarrollo** es el registro cronológico de todas las decisiones importantes, cambios, problemas encontrados y soluciones aplicadas durante el desarrollo de un proyecto de software. Es el equivalente al cuaderno de laboratorio de un científico.

**En nuestro proyecto cumple tres funciones:**

1. **Trazabilidad:** Si algo deja de funcionar, podemos ver exactamente qué cambió y cuándo, y revertir si es necesario.

2. **Justificación académica:** Documenta el *por qué* de cada decisión de diseño. En el informe de ingeniería, la bitácora respalda las decisiones tomadas.

3. **Continuidad:** Si otro estudiante o el profesor necesita entender el proyecto, la bitácora le explica la evolución sin tener que leer todo el código.

**¿Cómo se actualiza?**
Cada vez que se toma una decisión importante, se agrega una entrada con: fecha, qué se hizo, por qué se decidió así, y si hubo algún problema. No es necesario registrar cada línea de código, solo las decisiones relevantes.

---

## Registro de Entradas

---

### [2026-06-05] — FASE 0: Planificación y arquitectura

**Responsable:** Equipo ANN

**Decisiones tomadas:**

- Se define el objetivo: replicar el dashboard de Microsoft Weather (MSN) para las estaciones 7GT-EEP y 7GT-UES usando datos históricos CSV de WeatherLink.
- Se revisa el PDF de la tarea y se redefinen las restricciones: se permite usar `pandas`, `scipy`, `plotly` y librerías especializadas (`astral`, `pvlib`, `ephem`).
- Se inspeccionan los 4 archivos CSV. Se descubre que EEP tiene intervalo de 5 minutos y UES de 15 minutos. EEP tiene columnas de UV (Index, High UV, UV Dose) que UES no tiene.
- Se decide mantener cada estación en su intervalo nativo: EEP a 5 min, UES a 15 min.
- Se decide NO aplicar filtro de fecha fijo (el PDF pedía desde 01/02/2025). En cambio, se cargan todos los datos disponibles desde el inicio de cada CSV.

**Referencia a proyectos similares en GitHub:**
- `WSWUP/agweather-qaqc`: QA/QC de estaciones meteorológicas con ASCE ET
- `GrupoHalley/visualizer_weatherlinkv2`: Misma estación Davis, usa Streamlit + Plotly

---

### [2026-06-05] — FASE 0: Definición de interpolación por variable

**Problema identificado:** El `NaNKillerSoft()` de `Clase_Matriz_PV.py` rechaza valores negativos para todas las variables, pero la temperatura puede ser negativa. Además, solo tiene interpolación para irradiancia solar, no para variables meteorológicas en general.

**Solución adoptada:** Crear `Clase_Meteo_WeatherLink.py` con:
- Limpieza con rangos físicos individuales por variable (temperatura: -10°C a 60°C; humedad: 0-100%; etc.)
- 6 estrategias de interpolación según el comportamiento físico de la variable

**Estrategias de interpolación definidas:**

| Estrategia | Variables | Razón |
|-----------|-----------|-------|
| Spline o lineal | Temperatura, Humedad | Variación continua y suave |
| Lineal siempre | Presión, Viento velocidad | Evitar negativos con spline |
| Lluvia inteligente | Rain, ET | Vecinos=0 → 0; vecinos>0 → lineal |
| Irradiancia horaria | Solar Rad, UV | Noche→0, pico→spline |
| Lineal circular | Wind Dir grados | Wrap 0°/360° |
| Forward-fill | Wind Dir texto | Variable categórica |

---

### [2026-06-05] — FASE 0: Selección de librerías astronómicas

**Problema:** Las estaciones Davis no miden amanecer/atardecer, fase lunar ni nubosidad, pero MSN Weather los muestra.

**Decisión sobre `astral` vs `pvlib` para amanecer:**
Se usa `astral` para amanecer/atardecer (algoritmo USNO, error < 1 min) y `pvlib` para posición solar y GHI teórico (algoritmo NREL SPA, error < 0.0003°). Ambas se complementan: `astral` es más simple para eventos del día, `pvlib` es más completa para cálculos de irradiancia.

**Decisión sobre `ephem` para la luna:**
`astral 3.x` tiene soporte limitado para moonrise/moonset en algunas zonas horarias. `ephem` implementa el algoritmo de Jean Meeus ("Astronomical Algorithms"), referencia académica estándar.

**Verificación realizada (06/06/2026):**
- EEP: Amanecer 05:28 AM, Atardecer 06:21 PM ✅
- Luna Menguante 74%, próxima luna llena Jun 29 ✅
- GHI teórico a mediodía: ~962 W/m² ✅

---

### [2026-06-05] — FASE 0: Decisión sobre el Current Weather

**Decisión:** En lugar de construir una tarjeta de condiciones actuales desde cero, se usa el embed de WeatherLink vía `<iframe>`.

**URLs de embed:**
- EEP: `https://www.weatherlink.com/embeddablePage/show/0aec8c86c9534efeb95a015dd103913a/basic`
- UES: `https://www.weatherlink.com/embeddablePage/show/5741c31055d94f47a7ca66a6c662bdc5/wide`

**Ventaja:** Datos en tiempo real, siempre actualizados, sin mantenimiento de nuestra parte.
**Limitación:** Requiere conexión a internet. Si el dashboard se abre offline, la pestaña "Current" queda en blanco.

---

### [2026-06-05] — FASE 0: Arquitectura del dashboard HTML

**Decisiones de tecnología:**
- Gráficos: **Plotly** (genera HTML autónomo con `fig.write_html()`)
- Interactividad básica (tabs, lazy loading): JavaScript nativo (~20 líneas)
- Lazy loading: Intersection Observer API del navegador
- CSS/Layout: plantilla HTML personalizada estilo MSN (fondo azul oscuro, cards)

**Pestañas definidas del dashboard:**
1. Current → iframe WeatherLink (tiempo real)
2. Hourly → gráfico Plotly temperatura horaria
3. Trends → gráfico dual high/low histórico + tabla Climate Information
4. Monthly → calendario con iconos estimados y weather overview donut
5. Details → cards: temperatura, humedad, presión, viento, UV, sol, luna, fase lunar
6. Correlación → EEP vs UES por variable (Pearson)

**Pendiente:** UV Index para UES — consultar al profesor si estimamos con pvlib o solo mostramos en EEP.

---

### [2026-06-05] — FASE 0: Mareas

**Decisión:** No se implementa por ahora. Se dejó pendiente para consultar al profesor.

**Contexto:** EEP está a ~10 km de la costa del Pacífico (cerca de La Libertad). Las mareas son calculables astronómicamente con `pytides` o la API IOC de La Libertad, sin necesidad de sensor.

**Opciones evaluadas:**
- `pytides`: cálculo armónico con constantes de La Libertad
- API IOC Sea Level Monitoring: datos en tiempo real de La Libertad
- Mostrar solo en EEP, no en UES (UES está en San Salvador, sin relevancia costera)

---

### [2026-06-06] — FASE 0: Creación de archivos principales

**Archivos creados:**

| Archivo | Líneas | Estado |
|---------|--------|--------|
| `Clase_Meteo_WeatherLink.py` | 1,575 | ✅ Sintaxis verificada |
| `Clase_Solar_Astronomica.py` | ~500 | ✅ Ejecutado y probado |
| `DOCUMENTACION.md` | — | ✅ Completa |
| `BITACORA.md` | — | ✅ En curso |

**Prueba de `Clase_Solar_Astronomica.py`:**
```
EEP — 06/06/2026:
  Amanecer    : 05:28 AM
  Atardecer   : 06:21 PM
  Duración luz: 12h 53min
  Luna        : Menguante (74%)
  Próx. llena : Jun 29
  Moonrise    : 11:22 PM
  Moonset     : 10:35 AM
```

---

## Plantilla para futuras entradas

Copiar y completar cuando se haga un cambio importante:

```
### [AAAA-MM-DD] — FASE X: Título descriptivo

**Responsable:** Nombre

**Qué se hizo:**
- ...

**Por qué se decidió así:**
- ...

**Problema encontrado (si aplica):**
- ...

**Solución aplicada:**
- ...

**Archivos modificados:**
- `nombre_archivo.py` — descripción del cambio
```

---

## Consultas al Profesor

| # | Consulta | Estado |
|---|----------|--------|
| 1 | **UV Index** — El sensor UV no reportó datos en todo el dataset (100% `--` en EEP y UES). Se decidió estimar UV con la fórmula Nivel 2: `UV = (Solar_Rad / 28.5) × cos(θz)^0.5` usando `pvlib`. ¿Es aceptable para el informe? | Pendiente confirmar |
| 2 | **Mareas** — EEP está a ~10 km de la costa del Pacífico. ¿Implementamos datos de mareas básicos usando la API IOC de La Libertad o `pytides`? | Pendiente respuesta |

---

## Pendientes

| # | Descripción | Prioridad |
|---|-------------|-----------|
| 1 | ~~Consultar al profesor: UV Index~~ → Estimación Nivel 2 implementada, pendiente confirmación | ⏳ |
| 2 | Consultar al profesor: mareas para EEP | Media |
| 3 | ~~Fase I completa: carga, limpieza, interpolación, CSVs generados~~ | ✅ |
| 4 | Implementar `estimar_uv()` en `Clase_Solar_Astronomica.py` | Alta |
| 5 | **Fase II: motor estadístico por mes y global** | 🔄 En curso |
| 6 | Diseño plantilla HTML base del dashboard | Media |
| 7 | Fase III: gráficos Plotly (histograma, boxplot, rosa de vientos) | Media |
| 8 | Fase IV: correlación Pearson EEP vs UES | Media |

---

### [2026-06-06] — FASE I: Hallazgos en carga real de CSV

**Qué se encontró:**
- EEP: 127,584 filas cargadas (87,753 de 2025 + 39,831 de 2026), 54 columnas ✅
- UES: 126,094 filas cargadas (88,254 de 2025 + 37,840 de 2026), 51 columnas ✅
- Temperatura exterior EEP: 125,829 valores válidos, rango 18°C – 39°C ✅

**Problemas encontrados y soluciones:**

1. `Clase_Matriz_4_0.py` tenía import circular (`from Clase_Matriz_PV import MatrizPV`) y la clase `Matriz` había sido sobreescrita accidentalmente. Se reconstruyó la clase base completa.

2. `Avg Wind Dir` clasificada erróneamente como variable de grados (VARS_ANGULO). El CSV la exporta como texto cardinal (SSW, N, etc.), no como grados decimales a pesar de lo que indica el PDF. Se movió a VARS_FORWARD_FILL.

3. **UV Index = `--` en el 100% del dataset**, en ambas estaciones y ambos años. El sensor UV nunca reportó datos.

**Decisión sobre UV:**
Se calculará el UV Index estimado a partir de la irradiancia solar medida usando la fórmula de Nivel 2 (corrección por ángulo cenital solar con `pvlib`):

$$UV_{Index} = \frac{Solar\ Rad\ (W/m^2)}{28.5} \times \cos(\theta_z)^{0.5}$$

Donde $\theta_z$ es el ángulo cenital calculado por `pvlib`. Se aplica para ambas estaciones (EEP y UES). El valor se marca como **estimado** en el dashboard, no medido. El divisor 28.5 W/m² es el factor de conversión estándar NOAA. Esta estimación se implementará en `Clase_Solar_Astronomica.py`.

**Archivos modificados:**
- `Clase_Matriz_4_0.py` — reconstruida la clase `Matriz` base
- `Clase_Meteo_WeatherLink.py` — `Avg Wind Dir` movida a VARS_FORWARD_FILL

**Hallazgo — Discrepancia PDF vs CSV real (columna 29):**
El PDF de la tarea (página 2, ítem 29) describe `Avg Wind Dir` como *"Dirección promedio del viento expresada en grados azimutales"*. Sin embargo, el CSV real exportado por WeatherLink la contiene como texto cardinal (SSW, N, S, etc.), igual que `Prevailing Wind Dir`. La especificación del PDF no coincide con el formato de exportación real. Se decidió tratar ambas columnas como texto categórico con forward-fill, basándose en los datos reales y no en la descripción del PDF.

---

---

### [2026-06-07] — FASE II: Bugs detectados al correr motor con 47 variables

Al ejecutar `Motor_Estadistico` con datos reales de ambas estaciones se detectaron 3 bugs:

**Bug 1 — `Avg Wind Speed` EEP: mínimo -16.2 km/h (físicamente imposible)**
- Causa: el CSV `_interpolado` fue generado durante las corridas con el bug `x0==x1`. El interpolador retornaba valores erróneos y el fallback no aplicaba `max(0, v)`. Al cargar con `cargar_csv_procesado()` no se pasa por `limpiar_datos()`, por lo que el valor negativo llegó al motor.
- Fix pendiente: regenerar CSV interpolado EEP + agregar `max(0, v)` en `_interpolar_lineal_columna()` para variables de viento.

**Bug 2 — `Solar Rad` EEP: máximo 4,355 W/m² (supera el límite físico de 1,600)**
- Causa: el spline cúbico en horas pico puede generar *overshooting* — valores que superan los puntos de control cuando la curvatura es pronunciada. El bug `x0==x1` también contribuyó. El CSV interpolado no fue revalidado contra los rangos físicos.
- Fix pendiente: regenerar CSV interpolado EEP + agregar `min(1600, max(0, v))` al final de `_interpolar_irradiancia()`.

**Bug 3 — UES CSV interpolado truncado: 47,666 filas en lugar de 126,094**
- Causa: el `7GT-UES_interpolado.csv` pesa 16.9 MB cuando debería ser ~47 MB. La interpolación de UES se ejecutó con el bug `x0==x1` activo, generando 21 errores. El archivo quedó truncado o incompleto.
- Fix pendiente: regenerar completamente el CSV interpolado de UES con el código corregido.

**Estado:** todos los bugs tienen causa identificada y son consecuencia del bug `x0==x1` ya corregido en el código. La solución es regenerar ambos CSVs interpolados.

---

---

### [2026-06-07 → 2026-06-08] — FASE III: Graficos_Plotly.py — Visualizaciones interactivas

**Qué se hizo:**

Se creó `Graficos_Plotly.py` con la clase `GraficosMeteoro`. Implementa todos los gráficos interactivos del dashboard usando Plotly con fondo oscuro estilo MSN Weather.

**Constantes de color definidas:**
- `COLOR_EEP="#00a8e0"` (azul cian), `COLOR_UES="#ff7f0e"` (naranja)
- `COLOR_FONDO="#0d1b2a"`, `COLOR_PANEL="#1a2f4a"`, `COLOR_CUADRICULA="#243b55"`
- `COLOR_TEXTO="#e8f0fe"`, `COLOR_TEXTO_DIM="#7a9cbd"`
- `COLOR_MEDIA="#ffd700"` (línea media), `COLOR_MEDIANA="#00ff88"` (línea mediana)

**Métodos implementados:**

| Método | Descripción |
|--------|-------------|
| `histograma(variable, estacion, color, mostrar_estadisticos)` | Histograma simple con líneas media/mediana |
| `boxplot_simple(variable, estacion, color)` | Boxplot por estación |
| `histograma_comparado(variable)` | Overlay EEP+UES en mismo histograma |
| `boxplot_comparado(variable)` | Boxplot EEP y UES lado a lado |
| `panel_variable(variable, estacion, modo)` | Subplot 1×2 sin selector de mes |
| `panel_variable_mensual(variable, modo, estacion)` | **Principal**: subplot 1×2 con dropdown mes |
| `_datos_viento_por_mes(estacion)` | Agrupa dirección viento por mes |
| `rosa_vientos_mensual(modo)` | Rosa de vientos `go.Barpolar` con selector de mes |
| `panel_astronomico_mensual(estacion)` | Sol (amanecer/atardecer) y Luna (iluminación+fase) con selector de mes |
| `panel_todas(variables, modo, carpeta, prefijo)` | Genera los 11 paneles de variables |
| `guardar_html(fig, ruta, incluir_plotly_js)` | Guarda como HTML autónomo |

**Decisiones técnicas:**

1. **Bins fijos para histogramas mensuales**: se calcula `xbins` con Sturges sobre el dataset anual completo y se aplica igual a todos los meses → el eje X no salta al cambiar mes.

2. **Visibilidad client-side**: todos los trazos se pre-computan y se incluyen en el HTML. Los dropdowns solo cambian `visible: [True/False]` → sin servidor necesario, funciona offline.

3. **Helper `_hex_rgba(hex_color, alpha)`**: Plotly no acepta colores hexadecimales de 8 dígitos (p.ej. `#00a8e040`). Se convierte manualmente a `rgba(r,g,b,alpha)`.

4. **Dirección del viento**: WeatherLink exporta `Prevailing Wind Dir` como texto cardinal (N, SSW, etc.), NO como grados decimales a pesar de lo que indica el PDF. `_datos_viento_por_mes()` maneja los 16 rumbos de `_RUMBOS_16`.

5. **Panel astronómico**: pre-computa datos de `SolarAstronomica` (astral+pvlib+ephem). "Año completo" = un punto por mes (promedios). Mes individual = un punto por día. Cache por `date` para evitar recálculos. 51 trazos en total.

**Bugs encontrados y corregidos:**
- `FileNotFoundError` en `guardar_html` → añadir `os.makedirs(os.path.dirname(ruta), exist_ok=True)`
- `ValueError: Invalid value '#00a8e040'` → crear `_hex_rgba()` y reemplazar todos los colores alpha

**Archivos generados en `graficos/`:**

```
panel_Temp.html        panel_High_Temp.html   panel_Low_Temp.html
panel_Hum.html         panel_Dew_Point.html   panel_Heat_Index.html
panel_Barometer.html   panel_Avg_Wind_Speed.html
panel_Rain.html        panel_Solar_Rad.html   panel_ET.html
rosa_vientos.html      panel_sol_luna.html
```

Todos interactivos con selector de mes (Ene–Dic + Año completo).

**Archivos modificados:**
- `Graficos_Plotly.py` — creado desde cero (~900 líneas)

---

### [2026-06-09] — Dashboard HTML: `dashboard.html`

**Qué se hizo:**

Se creó el archivo `dashboard.html` (único, en la carpeta raíz del proyecto). Es el dashboard interactivo final que integra todos los componentes de las fases anteriores.

**Arquitectura del dashboard:**

```
Barra superior (liquid glass nav):
  [🏖 San Luis Talpa] [🏫 Univ. El Salvador] [📈 Correlación] | [☀️/🌙]

Por cada estación:
  Header: emoji, nombre, coordenadas, punto de color (azul EEP / naranja UES)
  Sub-nav: [⚡ Actual] [🌡 Estadísticas] [🌹 Vientos] [☀️ Sol & Luna]

  ⚡ Actual      → iframe WeatherLink embed (en vivo)
  🌡 Estadísticas → selector variable + iframe panel_*.html (Plotly)
  🌹 Vientos     → iframe rosa_vientos.html
  ☀️ Sol & Luna   → iframe panel_sol_luna.html

Correlación:
  Placeholder con descripción de Fase IV + 4 mini-cards de vista previa
```

**Tecnología y decisiones:**

| Característica | Implementación |
|----------------|----------------|
| Estilo | Glassmorphism: `backdrop-filter:blur(55px) saturate(190%)`, bordes translúcidos |
| Fondo | 3 blobs animados con `filter:blur(110px)`, animación 24s |
| Nav principal | Liquid Glass pill slider (idéntico al `glassy-style-nav` de referencia) |
| Sub-nav | Mismo patrón pero más pequeño (34px pill, 13px fuente) |
| Modo día/noche | `data-theme="dark"/"light"` en `<html>`, CSS variables, toggle animado sol↔luna |
| Lazy loading | Iframes con `data-src`, se asigna `src` real sólo al activar la pestaña |
| Selector variable | `<select>` glassmorphism; al cambiar → actualiza `iframe.src` directamente |
| JavaScript | ~120 líneas, sin frameworks ni dependencias externas |
| Responsive | `@media (max-width: 820px)` para pantallas pequeñas |

**URLs de embed WeatherLink:**
- EEP: `https://www.weatherlink.com/embeddablePage/show/0aec8c86c9534efeb95a015dd103913a/basic`
- UES: `https://www.weatherlink.com/embeddablePage/show/5741c31055d94f47a7ca66a6c662bdc5/wide`

**Pendiente en el dashboard:**
- `panel_sol_luna.html` fue generado para EEP. El panel de Sol & Luna para UES requiere ejecutar `panel_astronomico_mensual(estacion_ues)` y guardar como `graficos/panel_sol_luna_UES.html`. Añadir la referencia en el `data-src` correspondiente.
- La pestaña Correlación es un placeholder hasta completar la Fase IV.

**Verificación realizada:**
- ✅ EEP ⚡ Actual: WeatherLink mostrando 29°C, 82% humedad, 1,010.3 mb en tiempo real
- ✅ EEP 🌡 Estadísticas: panel_Temp.html embebido (253,678 datos, μ=26.11°C, σ=3.84)
- ✅ UES ⚡ Actual: WeatherLink mostrando 28°C, 72% humedad, viento 9 km/h S
- ✅ Correlación: placeholder con vista previa de Fase IV
- ✅ Modo claro y oscuro funcionando con transición suave
- ✅ Pill slider animado (spring cubic-bezier) en ambas navs
- ✅ Lazy loading: iframes no cargan hasta que se activa la pestaña

**Archivos creados:**
- `dashboard.html` — dashboard principal (único archivo HTML del proyecto)
- `.claude/launch.json` — configuración servidor preview (solo para desarrollo)

---

### [2026-06-21] — Mejoras visuales dashboard.html (sesión de refinamiento)

**Qué se hizo:**

**1. Embed "Actual" simplificado a solo summary:**
- Se eliminaron los embed básicos (`/basic` EEP y `/wide` UES) del panel ⚡ Actual.
- Ahora cada estación muestra un único embed `/summary` a ancho completo (`embed-card-full`).
- Motivo: el embed básico resultaba redundante y ocupaba espacio innecesario junto al summary.
- URLs de summary activas:
  - EEP: `https://www.weatherlink.com/embeddablePage/show/188a2e24563546e48266bdb55f698efe/summary`
  - UES: `https://www.weatherlink.com/embeddablePage/show/ac0d1085c1c442a5be6ae42115815e67/summary`

**2. Corrección de scrollbars en embed summary:**
- Problema detectado: el summary de WeatherLink tiene contenido más ancho que el card (≈760px vs 724px disponibles) → aparecía scrollbar horizontal.
- Solución implementada: `zoom: 0.9` + `width: 111%` en el iframe → el contenido se renderiza a mayor ancho sin scrollbar interno, el `overflow: hidden` del glass-card recorta el sobrante.
- Altura establecida en `height="1500"` para mostrar todas las filas (Temperature → ET → footer Davis) sin scrollbar vertical.

**3. Comportamiento sidebar al abrir ⚡ Actual:**
- Cuando el sub-panel activo es "Actual", el sidebar colapsa y muestra solo el botón ⚡ Actual (usando clase `sidebar-actual` + CSS `max-height: 0`).
- Clicking ⚡ Actual mientras ya está activo → toggle: expande/colapsa el sidebar.
- Navegando a otro sub-panel → sidebar restaura todos los botones.

**4. Paleta de colores dark mode → estilo MSN Weather:**
- Fondo: `#070b16` → `#0c1528` (navy profundo, como MSN Weather)
- Blobs: púrpura/azul/rojo → índigo/azul profundo (`#2e3f9e`, `#1a5cbf`, `#1a3d70`)
- Opacidad blobs: 0.38 → 0.55
- Glass cards: `rgba(8,16,34,0.68)` → `rgba(255,255,255,0.06)` (más sutil, como MSN)
- Bordes: `rgba(255,255,255,0.08)` → `rgba(255,255,255,0.13)`
- Pill nav: tono azul-índigo (`rgba(50,80,150,0.88)`)
- Acentos: EEP `#38b2ff`, UES `#ffaa44`

**5. Análisis de huecos en datos EEP:**
- Se detectó gap de 3.8 días (filas 63,327–64,410) en EEP 2025 correspondiente a Oct 2–8, 2025.
- Total: 22 gaps, los 3 mayores son adyacentes (toda la primera semana de octubre).
- La interpolación en Fase I (spline cúbico sin límite de tamaño) rellenó ese gap con curva artificial.
- Decisión para Fase IV: usar `_limpio.csv` con `dropna` al alinear timestamps → análisis de correlación honesto.
- Discusión con profesor sobre clase `ControlCalidadMeteorologico` sugerida por Gemini (ISO 19157 / WMO-No. 8), umbral de 24 filas (2 horas) para interpolación.

**6. SVG de íconos MSN Weather descargados:**
- El usuario descargó `universidad de el salvador Weather Forecast _ MSN Weather.html` con todos los archivos.
- Íconos SVG disponibles: `MostlySunnyDay.svg`, `CloudyV3.svg`, `D240TstormsV2.svg`, `MostlyClearNight.svg`, etc.
- Pendiente: crear panel "Hoy por horas" estilo MSN usando esos SVGs + datos de la estación.

**Archivos modificados:**
- `dashboard.html` — embed simplificado, paleta navy MSN, correcciones sidebar y scrollbars

---

## Pendientes actualizados

| # | Descripción | Prioridad |
|---|-------------|-----------|
| 1 | Generar `panel_sol_luna_UES.html` para pestaña Sol & Luna de UES | Alta |
| 2 | **Fase IV: correlación Pearson EEP vs UES** — `Estadistica_v2.py` + `Correlacion_Pearson.py` + paneles HTML | Alta |
| 3 | Panel "Hoy por horas" estilo MSN (SVGs descargados, lógica día/noche desde Solar Rad) | Media |
| 4 | Mejoras visuales continuas en dashboard.html (tipografía, header estaciones) | Media |
| 5 | Consultar al profesor: UV Index + mareas + umbral interpolación (clase ControlCalidad) | Media |
| 6 | Opcional: regenerar paneles Plotly en modo claro para consistencia con light mode | Baja |

---

### [2026-06-23] — FASE III: Optimización de rendimiento — Paneles con panning

**Problema identificado:**
Los 4 paneles de navegación por día (viento, humedad, lluvia, nubosidad) generaban archivos HTML de **~15 MB** cada uno. Al navegar entre días con los botones ◀ ▶ o al hacer clic en una tarjeta, Plotly ejecutaba `relayout()` sobre un dataset de 250,000+ puntos completos, causando lag notable.

**Causa raíz:**
La arquitectura original almacenaba **series temporales completas** (`[(timestamp_iso, valor), ...]`) para todo el año. Plotly recibía todos los datos en memoria y solo cambiaba el rango visible del eje X — renderizando 250k puntos aunque solo fueran visibles ~288.

**Solución implementada — arquitectura día-indexada:**

1. **Helper `_dias_indexados(est, col_map, decimales)`** (nuevo método en `GraficosMeteoro`):
   - Retorna `(all_por_dia, orden, intervalo)` donde `all_por_dia = {iso: {alias: [float,...]}}`
   - Detecta el intervalo real de grabación con **muestreo distribuido** (`step = max(1, n//100)`) sobre el dataset completo, tomando la moda. Esto resuelve el caso de UES que tiene los primeros 4 días a 15 min y el resto a 5 min — muestreo inicial sesgaba el resultado.
   - Elimina timestamps del JSON: solo se almacenan valores numéricos. JS reconstruye timestamps como `t0 + i × interval_ms`.

2. **`Plotly.react()` en lugar de `relayout()`**: cada selección de día ejecuta `Plotly.react(GD, traces288pts, layout)` con solo los ~288 puntos del día — operación instantánea.

3. **`traceCache`**: las trazas de los días ±2 adyacentes se pre-construyen en background con `setTimeout(..., 0)` para que el siguiente `pan()` sea instantáneo.

4. **`pan(dir)`**: navega por índice en `DIAS_ORD` en lugar de desplazar el viewport de la ventana.

**Resultados:**

| Panel | Tamaño anterior | Tamaño nuevo | Reducción |
|-------|----------------|--------------|-----------|
| Viento | ~15 MB | 2.6 MB | **5.8×** |
| Humedad | ~15 MB | 3.0 MB | **5.0×** |
| Lluvia | ~15 MB | 1.3 MB | **11.5×** |
| Nubosidad | ~15 MB | 2.9 MB | **5.2×** |

**Casos especiales por panel:**
- **Lluvia**: el acumulado diario (línea secundaria, eje Y2) se calculaba en Python; ahora se computa en JS con `acc += max(0,v)` por iteración, reseteando al inicio de cada día.
- **Nubosidad**: el índice de nubosidad (`max(0, 1 - rad/ref_P95) × 100`) se pre-computa en Python y se almacena con `null` para horas nocturnas. `connectgaps: false` en Plotly muestra correctamente los gaps.
- **Humedad**: doble eje Y (humedad % a la izquierda, rocío °C a la derecha). El toggle "Punto de rocío" vacía `traceCache` y llama `Plotly.react()`.

**Archivos modificados:**
- `Graficos_Plotly_v2.py` — `_dias_indexados()` nuevo; refactorizados `panel_humedad_panning`, `panel_lluvia_panning`, `panel_nubosidad_panning`, `panel_viento_panning`

---

### [2026-06-23] — FASE III: Navegación rápida por mes y fecha en paneles de panning

**Qué se hizo:**

Se añadió una barra de salto rápido (`div.jump-bar`) a los 4 paneles de navegación por día, ubicada entre la tira de tarjetas y la cabecera del gráfico. Permite:

1. **Selector de mes** (`<select id="month-select">`): muestra todos los meses disponibles en el dataset (ej. "Feb 2025", "Mar 2025", …). Al seleccionar uno, salta al **último día disponible de ese mes**.

2. **Input de fecha** (`<input type="date" id="date-pick">`): permite escribir o usar el selector nativo del navegador. Si el día exacto existe en los datos, salta directamente. Si no existe (día sin datos), busca el día más cercano posterior.

**Comportamiento sincronizado:**
- Al navegar con ◀ ▶, hacer clic en tarjeta, o saltar por mes/fecha → el selector de mes y el input de fecha se actualizan automáticamente para reflejar el día activo.
- Los atributos `min` y `max` del input de fecha se establecen con el primer y último día del dataset → el selector nativo del navegador grisa las fechas fuera del rango.

**Implementación JS (`initJumpBar()`):**
```javascript
// Salto a mes → último día del mes en DIAS_ORD
const c = DIAS_ORD.filter(d => d.startsWith(ym));
if (c.length) selectDay(c[c.length - 1]);

// Salto a fecha → día exacto o más cercano posterior
const idx = DIAS_ORD.findIndex(d => d >= iso);
selectDay(idx >= 0 ? DIAS_ORD[idx] : DIAS_ORD[DIAS_ORD.length - 1]);
```

**Archivos modificados:**
- `Graficos_Plotly_v2.py` — CSS `.jump-bar`, HTML del selector, JS `initJumpBar()` + sync en `selectDay()` — aplicado a los 4 paneles: humedad, viento, lluvia, nubosidad.

---

### [2026-06-23] — FASE IV: Panel de Estadística Descriptiva

**Qué se hizo:**

Se creó el método `panel_estadisticas_descriptivas()` en `Graficos_Plotly_v2.py` y se integró como nueva pestaña "📋 Estadísticas" en el dashboard principal. El panel es HTML puro (sin Plotly), de 37 KB, y se carga como iframe con lazy-loading.

**Contenido del panel — 3 tabs:**

1. **7GT-EEP** y **7GT-UES** (tabs por estación): Para cada grupo de variables (Temperatura, Humedad, Viento, Lluvia, Radiación Solar, Presión Barométrica) se muestran dos tablas:
   - *Estadísticos básicos*: n, Media, Mediana, Moda, σ, σ², Mín, Máx, Rango, CV%, IQR
   - *Percentiles & Octiles*: P1, P5, P10, O1(P12.5), Q1(P25), O3(P37.5), Q2/Mediana(P50), O5(P62.5), Q3(P75), O7(P87.5), P90, P95, P99

2. **Comparación EEP vs UES** (Fase IV): Tabla con Δ = EEP − UES y correlación de Pearson r para cada par de variables comunes. Escala visual de fuerza: ★★★ fuerte (r ≥ 0.8), ★★ moderada (r ≥ 0.5), ★ débil.

**Decisiones de diseño:**

- **Solo tablas, sin gráficas**: prioridad a la densidad de información para el informe académico. Plotly no se usa en este panel → carga instantánea.
- **Estadística pura-Python**: se usa la clase `Estadistica` con MergeSort interno. `percentil(k)` acepta k en [0, 100] con interpolación lineal. Octiles = percentiles en k = 12.5, 37.5, 62.5, 87.5.
- **Corrección `minimo_maximo()`**: el método retorna tupla `(min, max)`, no diccionario. Se desempaca como `vmin, vmax = e.minimo_maximo()`.
- **Pearson alineado por timestamp**: la correlación se calcula solo sobre la intersección temporal EEP ∩ UES (timestamps comunes en ambos datasets).

**Tiempo de generación:** ~14.6 s para calcular todas las estadísticas de todas las variables de ambas estaciones (127 k + 126 k filas, MergeSort por variable). Aceptable: ocurre una sola vez en generación, no en tiempo de navegación.

**Bins de Sturges:** El campo `Bins_Sturges` se almacena en los CSVs de estadísticas históricas (`EEP_estadisticas_historicas.csv`, `UES_estadisticas_historicas.csv`). La fórmula usada: k = ⌈1 + log₂(n)⌉. Para n ≈ 126 000 → k = 18. Este valor orienta la elección del número de clases en histogramas.

**Archivos creados/modificados:**
- `Graficos_Plotly_v2.py` — nuevo método `panel_estadisticas_descriptivas()`; llamada en bloque `__main__` como paso 5f
- `graficos/panel_estadisticas.html` — archivo generado, 37 KB
- `dashboard.html` — botón nav `data-panel="panel-stats"` y sección `<section id="panel-stats">` con iframe lazy

---

### [2026-06-23] — FASE III: Rosa de vientos refactorizada (un polar por estación)

**Qué se hizo:**

Se refactorizó `rosa_vientos_mensual()` para mostrar **un gráfico polar independiente por estación** (EEP a la izquierda, UES a la derecha) usando `make_subplots` con `specs=[[{"type":"polar"},{"type":"polar"}]]`. Antes, ambas estaciones se superponían en un único polar compartido.

**Por qué:** Con las rosas superpuestas era imposible distinguir el comportamiento de cada estación al seleccionar un mes específico. Separadas se puede comparar visualmente dirección e intensidad dominante.

**Implementación clave:**
```python
from plotly.subplots import make_subplots
fig = make_subplots(rows=1, cols=2,
    specs=[[{"type":"polar"},{"type":"polar"}]],
    subplot_titles=nombres_est, horizontal_spacing=0.08)
polar_ids = ["polar", "polar2"]   # Plotly asigna estos IDs automáticamente
# Cada traza: fig.add_trace(..., row=1, col=j+1)
# Layout polar: fig.layout["polar"] = fig.layout["polar2"] = polar_cfg
```

**Resultado:** 34 trazas (17 meses × 2 estaciones), 38 KB.

**Archivos modificados:**
- `Graficos_Plotly_v2.py` — método `rosa_vientos_mensual()` reescrito
- `graficos/rosa_vientos.html` — regenerado

---

---

### [2026-06-24] — FASE IV: Paneles 5h, 5i, 5j — Histogramas, Comparación y Estadísticas Mensuales

**Qué se hizo:**

Se implementaron tres nuevos métodos en `Graficos_Plotly_v2.py` y se integraron como pestañas en `dashboard.html`:

| Método | Paso | Archivo generado | Tamaño |
|--------|------|-----------------|--------|
| `panel_histogramas_boxplots()` | 5h | `panel_histogramas_boxplots.html` | 155 KB |
| `panel_comparacion_estaciones()` | 5i | `panel_comparacion.html` | 13 KB |
| `panel_estadisticas_mensuales()` | 5j | `panel_estadisticas_mensuales.html` | 24 KB |

**5h — Histogramas + Boxplots (Sturges + KDE Silverman / Tukey 1.5×IQR):**
- Histograma de frecuencias absolutas para 6 variables × 2 estaciones. Número de clases k con Regla de Sturges: `k = ⌈1 + 3.322 × log₁₀(n)⌉`, mínimo 5, tope 50.
- Curva KDE superpuesta. Ancho de banda Silverman: `bw = 1.06 × σ × n^(−0.2)`. Kernel gaussiano evaluado en 200 puntos; escalado a frecuencia absoluta: `kde_freq = kde_density × n × h`.
- Boxplots mensuales (16 meses) con cercas Tukey 1.5×IQR. Para ahorrar tamaño de HTML los bigotes se pre-computan en Python (q1, mediana, q3, lowerfence, upperfence, media) y se pasan como escalares a `go.Box` en lugar de enviar el vector de datos completo.
- Tabla resumen por variable con n, media, mediana, moda y σ.

**5i — Comparación inter-estacional (MAE, MSE, RMSE, MAPE, Covarianza, Pearson r, R²):**
- Alinea las series mensuales de ambas estaciones por `(año, mes)`. Solo se computan los pares con datos en ambas.
- Todas las métricas se implementan manualmente (sin scipy ni numpy para estadística):
  - MAE = Σ|eep−ues| / n
  - MSE = Σ(eep−ues)² / n
  - RMSE = √MSE via Método Babilónico (enlace académico al panel 5g)
  - MAPE = Σ|eep−ues|/|eep| / n × 100
  - Covarianza muestral: Σ(eep−μeep)(ues−μues) / (n−1)
  - Pearson r = Cov / (σeep × σues)
  - R² = r²
- Dispersograma EEP vs UES con línea de identidad (45°) y línea de regresión manual (MCO).

**5j — Estadísticas mensuales (media ±1σ, P10/P90, max/min):**
- Agrupa datos por mes calendario (enero–diciembre) sobre todos los años del dataset. Para cada mes: calcula μ, σ, min, max, P10 y P90.
- Visualización: barras con `error_y=±1σ`, líneas punteadas max/min, área de relleno P10–P90 (`fill="toself"`).

**Archivos modificados:**
- `Graficos_Plotly_v2.py` — métodos `panel_histogramas_boxplots`, `panel_comparacion_estaciones`, `panel_estadisticas_mensuales` (nuevos); bloque `__main__` con pasos 5h–5j
- `dashboard.html` — botones nav `📊 Hist/Box`, `📐 Comparación`, `📅 Mensual` y sus secciones `<section>` con iframes lazy

---

### [2026-06-24] — Corrección física: Lluvia en histograma y boxplot (panel_Rain.html)

**Problema identificado:**
El histograma de lluvia en `panel_variable_mes()` mostraba una barra degenerada en febrero (mes seco): el 99% de lecturas de 15 minutos son `0.0 mm`. El boxplot tenía eje Y negativo.

**Por qué el comportamiento anterior era incorrecto:**
La lluvia se registra como **tasa en el intervalo de 15 minutos**. La mayoría de los intervalos del año son 0.0 mm porque no llueve de forma continua. Incluir todos los ceros en el histograma aplasta la distribución: k barras con la primera dominando completamente. Más grave, el boxplot calculaba cuartiles sobre un vector casi-todo-ceros y podía retornar Q1 < 0 por interpolación, produciendo un eje Y negativo que carece de sentido físico (la lluvia no puede ser negativa).

**Solución aplicada:**
- Para el histograma: se filtra `datos_hist = [v for v in datos_sel if v > 0]` → solo se grafican los eventos de lluvia (valores estrictamente positivos). La leyenda indica cuántos eventos y cuántos intervalos secos hay.
- Para el boxplot: se aplica el mismo filtro `datos_box = [v for v in datos_sel if v > 0]` y se agrega `rangemode="nonnegative"` en el eje Y2.
- Los subtítulos de la sección indican `"(solo eventos >0 mm)"`.

**Archivos modificados:**
- `Graficos_Plotly_v2.py` — método `panel_variable_mes()` (~línea 641): filtros para lluvia en histograma y boxplot

---

### [2026-06-24] — Corrección física: Irradiancia solar → Energía Diaria (kWh/m²/día)

**Problema identificado:**
Los paneles de histograma y comparación mostraban la irradiancia solar en W/m² (promedio de lecturas instantáneas de 15 o 5 minutos). Esto es físicamente incorrecto.

**Por qué W/m² instantáneo no es promediable de forma directa:**
La irradiancia solar sigue una curva de campana a lo largo del día: es 0 W/m² en las horas nocturnas y alcanza el máximo al mediodía (~800–1100 W/m²). Si se calcula la media aritmética de las ~96–288 lecturas del día (incluyendo las lecturas nocturnas de 0 W/m²), el resultado es un valor menor que el pico real y mayor que los ceros. **Físicamente esto no representa ninguna magnitud útil**. No se puede comparar la media diaria de W/m² entre dos estaciones que tienen diferente intervalo de muestreo (por ejemplo, una a 5 min y otra a 15 min daría medias distintas aunque la irradiancia real fuera idéntica).

La magnitud física correcta para comparar y promediar es la **energía solar diaria integrada** (kWh/m²/día), que representa cuánta energía acumuló 1 m² de superficie horizontal durante todo el día. Esta sí es invariante respecto al intervalo de muestreo y sí es promediable aritméticamente entre días y estaciones.

**Fórmula implementada:**
```
E_día = Σ(Rad_i × Δt_h) / 1000   [kWh/m²/día]
```
donde `Δt_h = intervalo_minutos / 60` (horas por lectura) y la suma recorre todas las lecturas del día. La división entre 1000 convierte de Wh a kWh.

**Helpers implementados:**
```python
def _energia_solar_diaria(est):      # {date: kWh/m²/día}
def _energia_solar_por_mes(est):     # {(yr, mo): [kWh/m²/día per day]}
def _e_solar_por_mes(est):           # {(yr, mo): mean kWh/m²/día}  ← para comparación
```

**Cambio de etiqueta:** "Presión Barométrica" → "Presión Atmosférica" en todos los paneles afectados (el término correcto para presión medida a nivel de la estación es *atmosférica*, no *barométrica*).

**Archivos modificados:**
- `Graficos_Plotly_v2.py` — paneles `panel_histogramas_boxplots` y `panel_comparacion_estaciones`: VARS_CFG actualizado a `"Energía Solar Diaria"`, `"kWh/m²/día"`, `"Presión Atmosférica"`

---

### [2026-06-25] — Corrección crítica: Intervalo de muestreo UES 15 min → 5 min

**Problema detectado:**
El panel de histogramas mostraba `UES Solar Rad media = 13.12 kWh/m²/día`, un valor físicamente imposible. Para El Salvador (latitud 13°N), la energía solar diaria máxima teórica en el solsticio de verano es ≈ 10–11 kWh/m²/día. EEP mostraba 5.24 kWh/m²/día (valor razonable para la región).

**Diagnóstico:**
Se inspeccionaron los CSV de ambas estaciones contando lecturas por día:

```
EEP 2025: promedio 283.1 lecturas/día → intervalo inferido: 5.1 min ✅
EEP 2026: promedio 286.6 lecturas/día → intervalo inferido: 5.0 min ✅
UES 2025: promedio 280.2 lecturas/día → intervalo inferido: 5.1 min
UES 2026: promedio 272.2 lecturas/día → intervalo inferido: 5.3 min
```

**24 h × 12 lecturas/h = 288 lecturas/día corresponde a intervalo de 5 minutos.** Ambas estaciones graban a 5 minutos.

**Causa raíz:**
En el bloque `__main__` de `Graficos_Plotly_v2.py`, UES estaba instanciada con `intervalo_minutos=15`:
```python
# ANTES (incorrecto):
ues = MeteoWeatherLink("7GT-UES", 13.7179, -89.2018, 15)
```

Esto multiplicaba `dt_h = 15/60 = 0.25 h` en la fórmula de energía cuando el valor correcto es `dt_h = 5/60 = 0.0833 h`. El resultado era una energía inflada por un factor de **3×** (`0.25 / 0.0833 = 3.0`), lo que explica exactamente que 4.37 × 3 ≈ 13.12.

**Solución:**
```python
# AHORA (correcto):
ues = MeteoWeatherLink("7GT-UES", 13.7179, -89.2018, 5)
```

**Verificación post-corrección:**

| Variable | Antes | Después | Estado |
|----------|-------|---------|--------|
| EEP media energía solar | 5.24 kWh/m²/día | 5.24 kWh/m²/día | ✅ Sin cambio (ya era correcto) |
| UES media energía solar | 13.12 kWh/m²/día | **4.37 kWh/m²/día** | ✅ Físicamente plausible |
| Solar Rad MAE (comparación) | 7.76 kWh/m²/día | **0.90 kWh/m²/día** | ✅ Diferencia real entre estaciones |

El rango UES pasó de 0–19 kWh/m²/día (imposible) a 0.07–6.45 kWh/m²/día (plausible). La correlación r = 0.59 no cambió (es invariante a escala), pero ahora el error absoluto MAE es interpretable.

**Nota de diseño:** La detección automática de intervalo en `_dias_indexados()` usa muestreo distribuido sobre el dataset completo. Sin embargo, este valor se usa solo para detectar gaps en la navegación diaria, no para el cálculo de energía. El cálculo de energía usa directamente `est.intervalo_minutos`, que proviene del parámetro pasado al constructor — por eso el error pasó desapercibido.

**Archivos modificados:**
- `Graficos_Plotly_v2.py` — línea 5614: `MeteoWeatherLink("7GT-UES", ..., 15)` → `MeteoWeatherLink("7GT-UES", ..., 5)`

---

### [2026-06-26] — Rosa de vientos: bins de velocidad según Escala de Beaufort (OMM/WMO)

**Responsable:** Equipo ANN

**Qué se hizo:**  
Se rediseñó la rosa de vientos (`rosa_vientos_mensual()`) para mostrar **5 capas apiladas** de frecuencia, una por cada clase de velocidad del viento según la Escala de Beaufort agrupada. Anteriormente se mostraba un único trazo monocolor por estación sin información de intensidad del viento.

**Por qué se decidió así:**

*Problema previo:* Los 4 bins originales (`< 5 / 5–15 / 15–25 / > 25 km/h`) cortaban dentro de las clases B1 (1–5 km/h) y B2 (6–11 km/h), que son la misma categoría meteorológica (Brisa leve). Esto hacía que los dos primeros bins se vieran visualmente casi idénticos, sin diferencia física real entre ellos.

*Por qué Beaufort y no Sturges:* La Regla de Sturges determina el número óptimo de bins en un histograma de distribución estadística. No es aplicable a la rosa de vientos porque aquí los límites de los bins no son estadísticos sino **físicos y normativos** — responden a fenómenos observables (superficie del mar, árboles, estructuras). La Organización Meteorológica Mundial (OMM) exige el uso de la Escala de Beaufort como estándar internacional para clasificar velocidades del viento en publicaciones climatológicas.

**Clasificación Beaufort aplicada:**

| Clase en gráfico | Beaufort | Rango (km/h) | Descripción OMM |
|-----------------|----------|--------------|-----------------|
| Calma (B0) | 0 | 0–1 | Mar en calma, humo sube verticalmente |
| Brisa leve (B1–2) | 1–2 | 1–11 | Ventolina; rizos en el agua |
| Moderada (B3–4) | 3–4 | 12–28 | Brisa débil/moderada; hojas en movimiento |
| Fresca (B5–6) | 5–6 | 29–49 | Brisa fresca/fuerte; ramas delgadas en movimiento |
| Fuerte+ (B7+) | 7–12 | ≥ 50 | Viento fuerte a huracán |

**Paleta de colores:**

| Bin | EEP (azules) | UES (naranjas) |
|-----|-------------|----------------|
| Calma | `#e8f4ff` | `#fff3e0` |
| Brisa leve | `#a8d8f5` | `#ffcc7a` |
| Moderada | `#4db8f0` | `#f5a535` |
| Fresca | `#0072c6` | `#d45f00` |
| Fuerte+ | `#002f6c` | `#7a2b00` |

El gradiente claro → oscuro permite asociar visualmente mayor intensidad con colores más saturados, siguiendo convenciones de cartografía meteorológica.

**Hallazgos físicos tras el cambio:**  
- EEP (San Luis Talpa): Los vientos del N dominan ampliamente. La mayoría cae en **Calma (B0)** y **Brisa leve (B1–2)**, consistente con la ubicación costera plana y vientos alisios suaves.  
- UES (Ciudad Universitaria): Distribución más variada en direcciones y velocidades. Vientos del N, NNW y SW son más frecuentes; porcentaje significativo en clase **Moderada (B3–4)** posiblemente por efecto de canalización urbana.

**Referencia bibliográfica:**

> World Meteorological Organization (WMO). (2018). *Guide to Meteorological Instruments and Methods of Observation* (WMO-No. 8, 2018 ed.). Annex 4.B: Beaufort Wind Scale. Geneva: WMO. Recuperado de https://library.wmo.int/index.php?lvl=notice_display&id=12407

> Beaufort, F. (1805). *Escala de viento de Beaufort*. Hydrographic Office, Almirantazgo Británico. [Clasificación adoptada por la OMM como estándar internacional en 1946.]

**Archivos modificados:**
- `Graficos_Plotly_v2.py`
  - Constante `_WIND_BINS`: reemplazados los 4 bins arbitrarios por las 5 clases Beaufort (OMM)
  - Constante `_COLORES_BINS`: actualizada a 5 tonos por estación
  - Función `_datos_viento_por_mes()`: ahora clasifica por bin Beaufort cruzando `Prevailing Wind Dir` × `Avg Wind Speed`
  - Función `rosa_vientos_mensual()`: completamente reescrita — genera 5 trazas `Barpolar` apiladas por bin de velocidad, con leyenda horizontal descriptiva

---

### [2026-06-26] — Rosa de vientos: contraste hover + rangos km/h en leyenda

**Responsable:** Equipo ANN

**Qué se hizo:**
Dos mejoras visuales a la rosa de vientos, derivadas de revisión de accesibilidad:

1. **Rangos km/h en etiquetas de leyenda** — Los labels de los 5 bins de Beaufort ahora incluyen el rango de velocidad explícito, por ejemplo: `"Calma (B0) · <1 km/h"`, `"Brisa leve (B1–2) · 1–11 km/h"`. Esto evita que el usuario tenga que conocer la escala Beaufort de memoria para interpretar la leyenda.

2. **Contraste de hoverlabel** — El tooltip hover de cada barra usaba el color del bin (que puede ser muy claro, como `#e8f4ff`) como fondo con texto blanco, resultando en contraste ilegible. Se reemplazó por el color principal fijo de la estación: `#00a8e0` (EEP) / `#ff7f0e` (UES) para todas las trazas, independientemente del bin.

**Corrección en `_aplicar_hover_colors()`:**  
Este método estático recorre todas las trazas y sobreescribe `hoverlabel` usando `trace.marker.color`. Para trazas `barpolar`, ese color es el del bin (potencialmente muy claro). Se agregó una guarda al inicio del loop:

```python
if getattr(trace, 'type', None) == 'barpolar':
    continue  # hoverlabel ya configurado con color de estación
```

**Constante agregada:**
```python
_HOVER_COLOR_EST = {"eep": COLOR_EEP, "ues": COLOR_UES}
```

**Archivos modificados:**
- `Graficos_Plotly_v2.py`
  - `_WIND_BINS`: labels actualizados con rangos km/h
  - `_HOVER_COLOR_EST`: nueva constante
  - `rosa_vientos_mensual()`: cada `go.Barpolar` incluye `hoverlabel` explícito con color de estación
  - `_aplicar_hover_colors()`: guarda para saltar trazas `barpolar`
- `graficos/rosa_vientos_EEP.html`, `rosa_vientos_UES.html`, `rosa_vientos.html`: regenerados

---

### [2026-06-26] — Paneles separados por estación (arquitectura `_EEP` / `_UES`)

**Responsable:** Equipo ANN

**Problema identificado:**  
El selector EEP/UES en el header del dashboard cambiaba el encabezado pero los iframes de ambas secciones cargaban los mismos archivos comparativos. El usuario no podía ver los datos de una sola estación de forma aislada.

**Solución adoptada — Paneles separados:**  
Se generan dos versiones de cada panel de análisis: una con `solo_estacion="eep"` y otra con `solo_estacion="ues"`. El dashboard carga la versión correspondiente según la sección activa.

**Parámetro `solo_estacion` agregado a:**
- `panel_humedad_panning()`
- `panel_viento_panning()`
- `panel_lluvia_panning()`
- `panel_nubosidad_panning()`
- `panel_trends_msn()`
- `panel_serie_temporal_panning()`
- `rosa_vientos_mensual()`
- `panel_todas()` (vía parámetro `estacion`)

**Convención de nombres de archivo:**
- `panel_EEP_<Variable>.html` / `panel_UES_<Variable>.html` — variables mensuales
- `panel_humedad_msn_EEP.html` / `panel_humedad_msn_UES.html` — panning MSN style
- `rosa_vientos_EEP.html` / `rosa_vientos_UES.html`
- `serie_<var>_EEP.html` / `serie_<var>_UES.html`

**Bloque `__main__` reescrito:** loop `for est_clave, est_obj, est_sufijo in [("eep", eep, "EEP"), ("ues", ues, "UES")]` genera todos los paneles por estación antes de los paneles compartidos.

**Archivos modificados:**
- `Graficos_Plotly_v2.py` (múltiples funciones + `__main__`)
- `dashboard.html` (todos los iframes de secciones EEP y UES actualizados)

---

### [2026-06-26] — Nueva pestaña: Energía Solar

**Responsable:** Equipo ANN

**Motivación:**  
El profesor solicitó mostrar el comportamiento de la irradiancia solar y la energía acumulada (integral) con análisis estadístico. La energía diaria es la integral de G(t) sobre el día, disponible en la columna `Solar Energy` (Wh/m²) pre-calculada por la consola Davis.

**Nuevo método: `panel_energia_solar(guardar_en, solo_estacion)`**

Genera un HTML autónomo con 3 pestañas internas:

| Pestaña | Contenido | Metodología |
|---------|-----------|-------------|
| ☀ Curva Diaria Prom. | Irradiancia W/m² promedio por hora del día, por mes | G_prom(h) = (1/D)·Σ G(h, día) — muestra la campana solar y variación estacional |
| ⚡ Energía Diaria | Serie temporal Wh/m²/día + media móvil 7 días | E_día = Σ Solar_Energyᵢ (288 intervalos de 5 min) |
| 📊 Distribución Mensual | Boxplot por mes con media ±σ | Distribución estadística de E_día para análisis del profesor |

**Justificación metodológica:**
- `Solar Energy` acumula energía con regla del trapecio internamente en la consola Davis — equivale a integración numérica con error O(Δt²)
- La suma diaria de los 288 intervalos es la integral definida ∫G(t)dt ≈ Σ Eᵢ
- El boxplot mensual responde directamente al análisis estadístico solicitado

**Archivos generados:**
- `graficos/panel_energia_solar_EEP.html`
- `graficos/panel_energia_solar_UES.html`
- `graficos/panel_energia_solar.html` (comparativo ambas estaciones)

**Dashboard actualizado:**
- Nueva pestaña nav `☀️ Energía Solar` → `panel_energia_solar.html`
- Subpanel `eep-energia` en sección EEP → `panel_energia_solar_EEP.html`
- Subpanel `ues-energia` en sección UES → `panel_energia_solar_UES.html`
- Corregido `-->` suelto visible en pantalla (residuo del bloque `panel-corr` comentado)

---

### [2026-06-26] — Reporte técnico: metodología de integrales y rosa de vientos

**Responsable:** Equipo ANN

**Qué se hizo:**  
Se actualizó `REPORTE_TECNICO_ANN115_TAREA1.docx` para documentar explícitamente las metodologías matemáticas usadas en los tres análisis principales:

**Subsecciones agregadas en Sección 4 (Algoritmos Implementados):**

- **4.6 Lluvia Acumulada — Integral de Riemann (Regla del Rectángulo)**  
  `P_acum = ∫r(t)dt ≈ Σ rᵢ·Δt`, donde Δt = 5 min. Error de truncamiento O(Δt).

- **4.7 Energía Solar Diaria — Integral de Irradiancia**  
  `E_diaria = ∫G(t)dt ≈ Σ Eᵢ [Wh/m²]`. Davis pre-computa por trapecio; suma diaria = integración numérica O(Δt²).

- **4.8 Rosa de Vientos — Distribución de Frecuencias por Escala de Beaufort (OMM)**  
  `f(rumbo, clase) = n(rumbo, clase) / N_total × 100%`. Justificación explícita de por qué NO aplica Sturges.

**Sección 10 (Referencias) — completada por primera vez con 8 entradas APA:**

| # | Referencia |
|---|-----------|
| [1] | WMO-No. 8 (2018) — Beaufort + metodología viento |
| [2] | Acosta Pleitez & Membreño Vela (2020) — Tesis UES (Rediseño lab FV EIE) |
| [3] | Sturges (1926) — Regla de histogramas |
| [4] | Manwell, McGowan & Rogers (2010) — *Wind Energy Explained* (rosa de vientos) |
| [5] | Davis Instruments (2020) — Manual Vantage Pro2 |
| [6] | Plotly Technologies (2015) |
| [7] | Holmgren et al. (2018) — pvlib |
| [8] | Beaufort (1805) — Escala histórica |

La tesis UES fue identificada por el equipo: `https://repositorio.ues.edu.sv/items/3d261712-069e-4d10-81a0-0972dc514e4d`

---

### [2026-06-26] — Landing page `index.html`

**Responsable:** Equipo ANN

**Qué se hizo:**  
Se creó `index.html` como página de entrada del proyecto. Funciona como hub de navegación hacia los dashboards disponibles y futuros.

**Estructura:**
- Header con nombre del proyecto y toggle día/noche
- Hero con título, descripción y píldoras animadas de las dos estaciones (puntos pulsantes EEP azul / UES naranja)
- Grid de tarjetas por dashboard:
  - 🌦️ **Dashboard Meteorológico** (activo) → `dashboard.html`
  - 📐 **Comparación Interactiva** (próximamente · Fase IV)
  - 🔗 **Correlación Pearson** (próximamente · Fase IV)
- Footer con datos institucionales

**Diseño:** glassmorphism consistente con `dashboard.html` — blobs animados, `backdrop-filter: blur`, bordes semitransparentes, modo día/noche con CSS variables.

**Lógica para agregar dashboards futuros:** cambiar clase `coming-soon` por `href` en la tarjeta correspondiente y apuntar al nuevo archivo HTML.

---

---

### [2026-06-27] — Dashboard Planta Fotovoltaica (`dashboard_fv.html`)

**Responsable:** Claude Code + equipo ANN

**Cambio realizado:**

Creación de `dashboard_fv.html`: adaptación visual del dashboard original `TAREA IRRADIANCIA/Dashboard_EIE_UES_v2.html` al tema glassmorphism del proyecto.

**Qué incluye el nuevo dashboard:**

- **Tema:** mismo fondo `#060d1f`, blobs animados, cards con `backdrop-filter: blur(12px)`, paleta verde `#4ade80` como color acento FV.
- **Topbar:** botón "← Inicio" → `index.html`, título con coordenadas y specs de la planta, badge IEC 61724-1:2021, toggle oscuro/claro.
- **Navegación:** pill nav horizontal (KPIs · E_AC & PR · Inversores · Métricas · Tabla · Serie Temporal · H_poa).
- **Toggle datos:** Datos Reales / Datos Interpolados (intercambia todos los datasets de los 4 gráficos y la tabla simultáneamente).
- **4 KPI cards:** H_poa media, E_AC total, Ahorro USD, PR_activo.
- **Gráfico E_AC:** barras mensuales Chart.js con filtro por año (Todos / 2023 / 2024 / 2025).
- **Gráfico PR:** líneas PR_activo + PR_sistema + línea de referencia IEC 70%, filtro por año.
- **3 cards inversores:** estado visual (verde=activo, rojo=averiado) para SMA SB 700U S/N 2000801893/894/917.
- **4 métricas globales:** días procesados, PR_activo medio, PR_sistema IEC, ahorro/día.
- **Tabla mensual:** E_AC, H_poa, PR_activo%, PR_sistema%, Ahorro USD con totales — filtrable por año.
- **Serie temporal con panning:** H_poa + E_AC + PR en 3 ejes Y, ventana deslizante de 12 meses con botones ◀ ▶.
- **Gráfico H_poa:** líneas por año con filtro, serie completa o individual.

**Por qué se hizo así:**

El dashboard original usaba Bootstrap 5.3 + sidebar lateral + tema oscuro propio (`--dk-darker-bg: #2a2b3d`). Se reemplazó el layout sidebar por topbar + nav pills (consistente con `dashboard.html`) y se unificó la paleta de colores. Se conservó Chart.js 2.9.4 porque toda la lógica de gráficos y datos ya estaba implementada; migrar a Plotly.js habría requerido reescribir ~300 líneas de JS sin beneficio académico.

**Activación en `index.html`:**

La tarjeta "Dashboard Planta Fotovoltaica" cambió de `<div class="card coming-soon">` a `<a class="card" href="dashboard_fv.html">` con badge "● Disponible" en verde. La tarjeta "Correlación" sigue como `coming-soon`.

---

*Bitácora iniciada: 06/06/2026 — Proyecto ANN Métodos Numéricos*
