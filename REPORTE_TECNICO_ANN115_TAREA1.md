<div align="center">

# UNIVERSIDAD DE EL SALVADOR

## FACULTAD DE INGENIERÍA Y ARQUITECTURA

### ESCUELA DE INGENIERÍA ELÉCTRICA

---

**ANÁLISIS NUMÉRICO (ANN115)**

**DOCENTE:** Doc. Carlos Osmin Pocasangre

---

## PROYECTO DE PROGRAMACIÓN NUMÉRICA Y ANÁLISIS CLIMÁTICO AVANZADO

### Dashboard Meteorológico — Estaciones 7GT-EEP y 7GT-UES

---

**INTEGRANTES:**

| Nombre | Carné |
| :--- | :--- |
| Dennis Alejandro Umanzor Cortez | UC24001 |
| Edwin Alexander Fernandez Ticas | FT24004 |
| Fernando Josué Reyes Cruz | RC20010 |
| Yicson Ernesto Romero Lazo | RL24019 |
| Anderson Alexander Castro Ramos | CR24042 |

---

**San Salvador, El Salvador — Junio 2026**

</div>

---

# Reporte Técnico: Dashboard Meteorológico MSN y Análisis Numérico Avanzado

## Resumen Ejecutivo

El presente documento detalla el desarrollo y la implementación de un sistema integral de análisis climático y visualización de datos para las estaciones meteorológicas **7GT-EEP** (San Luis Talpa) y **7GT-UES** (Universidad de El Salvador). El proyecto, enmarcado en la asignatura de Métodos Numéricos (ANN115), destaca por la implementación de un motor estadístico y numérico desarrollado desde cero, evitando el uso de funciones predefinidas de librerías como NumPy o Pandas para el cálculo de estadísticos descriptivos. La arquitectura se basa en el paradigma de Programación Orientada a Objetos (POO), integrando técnicas avanzadas de interpolación, validación de rangos físicos y cálculos astronómicos para compensar deficiencias en los datos recolectados, como la ausencia total de mediciones de radiación UV.

El análisis de la estación UES es de particular relevancia dado que la Escuela de Ingeniería Eléctrica (EIE) de la UES cuenta con una planta fotovoltaica de techo cuyo impacto en la calidad de energía de la red de distribución en baja tensión fue documentado por Agreda et al. [8] en el contexto de la misma institución. Dicho trabajo establece que la naturaleza fluctuante de la irradiancia solar — precisamente la variable medida por la estación 7GT-UES — es la causa principal del flicker y las variaciones de tensión observadas en la red, lo que subraya la pertinencia del monitoreo meteorológico continuo.

---

## 1. Introducción

El objetivo primordial del proyecto es la creación de un dashboard meteorológico interactivo que replique la estética y funcionalidad de plataformas profesionales como MSN Weather, utilizando datos históricos provenientes de estaciones Davis Vantage Pro2.

### Descripción de las Estaciones
El sistema procesa información de dos puntos geográficos clave en El Salvador:

| Estación | Ubicación | Coordenadas | Intervalo de Muestreo | Registros (Dataset) |
| :--- | :--- | :--- | :--- | :--- |
| **7GT-EEP** | San Luis Talpa, La Paz | 13.4739°N, 89.0960°W | 5 minutos | ~127,584 filas |
| **7GT-UES** | Universidad de El Salvador | 13.7179°N, 89.2018°W | Mixto (15 y 5 min) | ~126,094 filas |

El periodo de análisis abarca datos desde inicios de 2025 hasta mediados de 2026, permitiendo un estudio comparativo de variables microclimáticas entre la zona costera y la capitalina.

---

## 2. Materiales y Datos

Se utilizaron archivos CSV exportados mediante el software **WeatherLink**, los cuales presentan una estructura multi-nivel compleja de 47 a 54 columnas.

### Hallazgos de Calidad de Datos
Durante la fase de inspección y carga, se identificaron las siguientes anomalías:
*   **Ausencia de Datos UV:** Ambas estaciones reportaron un 100% de valores faltantes (`--`) en las columnas de Índice UV. Se decidió implementar una estimación de Nivel 2 basada en la irradiancia solar medida.
*   **Discrepancia en Wind Dir:** Aunque la documentación técnica sugería valores en grados azimutales, los datos reales se presentan como texto cardinal (ej. NNE, SSW), lo que obligó a una reclasificación de la variable.
*   **Gap Octubre 2025:** Se detectó una brecha de 3.8 días (2 al 8 de octubre) en la estación EEP, la cual fue tratada mediante interpolación para tendencias, pero excluida para análisis de correlación rigurosa.
*   **Falla del Piranómetro FV:** El sensor PYRA0102 (S/N 158511170) de la planta fotovoltaica de la EIE-UES dejó de reportar datos en diciembre de 2025, limitando el cálculo del índice H_poa y del Performance Ratio (PR) para el año 2026. Agreda et al. [8] documentaron previamente que esta misma planta presentó incumplimientos de flicker (índice Plt con tendencia creciente) desde su puesta en marcha, atribuibles a la variabilidad de la irradiancia solar.

---

## 3. Arquitectura de Software

El sistema sigue una jerarquía de herencia basada en el principio de responsabilidad única:

1.  **Clase Matriz:** La base del proyecto. Gestiona la lectura/escritura de CSV y operaciones de limpieza agresiva (`NaNKiller`).
2.  **Clase MatrizPV:** Especializada en datos fotovoltaicos. Introduce el `NaNKillerSoft` para preservar filas mediante el marcado de celdas nulas y lógica de interpolación solar básica.
3.  **Clase MeteoWeatherLink:** Clase principal que adapta la estructura de datos al formato WeatherLink Davis. Incorpora el conocimiento de rangos físicos y coordina las estrategias de interpolación meteorológica avanzada.

---

## 4. Algoritmos Implementados

Para cumplir con las restricciones académicas, se desarrollaron implementaciones puras de los siguientes algoritmos:

### Ordenamiento: MergeSort
Se eligió por su estabilidad y complejidad garantizada de $O(n \log n)$, vital para series temporales de más de 100,000 registros.
```python
# Estructura conceptual del MergeSort implementado
def ordenar(self):
    def merge_sort(lista):
        if len(lista) <= 1: return lista
        medio = len(lista) // 2
        izq = merge_sort(lista[:medio])
        der = merge_sort(lista[medio:])
        return self.merge(izq, der)
    self.datos_ordenados = merge_sort(self.datos)
```

### Estadísticos Descriptivos
*   **Media Aritmética:** $\bar{x} = \frac{1}{n}\sum_{i=1}^{n} x_i$
*   **Varianza Insesgada:** $s^2 = \frac{\sum_{i=1}^{n}(x_i - \bar{x})^2}{n-1}$
*   **Desviación Estándar Optimizada:** Implementada con la fórmula de un solo ciclo del código C del PhD. Pocasangre, que evita calcular la media explícitamente y reduce el uso de memoria:
    $$s = \sqrt{\frac{\sum x_i^2 - \frac{(\sum x_i)^2}{n}}{n-1}}$$
*   **Percentiles NIST:** Se utiliza interpolación lineal para posiciones no enteras.
    $$P = x[\lfloor L \rfloor] + (L - \lfloor L \rfloor) \times (x[\lceil L \rceil] - x[\lfloor L \rfloor])$$
    Donde $L = (k/100) \times (n-1)$.

### Análisis de Frecuencias: Regla de Sturges
Para determinar el número de clases en histogramas:
$$k = \lceil 1 + 3.322 \cdot \log_{10}(n) \rceil$$
Para el dataset actual ($n \approx 126,000$), se determinó un valor de **18 bins**.

### Correlación de Pearson
Calculada en un único ciclo $O(n)$ para comparar la similitud entre estaciones:
$$r = \frac{n\sum x_i y_i - \sum x_i \sum y_i}{\sqrt{[n\sum x_i^2 - (\sum x_i)^2][n\sum y_i^2 - (\sum y_i)^2]}}$$

### Percentil 95 como criterio de calidad
La evaluación de parámetros de calidad de energía requiere el percentil 95 de las mediciones, según lo establece la normativa internacional. Agreda et al. [8] aplicaron este mismo criterio sobre datos de 10–15 minutos de la planta FV de la EIE-UES para clasificar armónicos y flicker. En el presente proyecto se implementó la misma metodología de percentiles sobre los datos meteorológicos de las estaciones EEP y UES, utilizando interpolación lineal para posiciones no enteras (método NIST), con el que se obtiene el P95 de variables como la radiación solar — directamente relacionada con las fluctuaciones de tensión documentadas en [8].

---

## 5. Estrategias de Interpolación

Se definieron 6 métodos basados en el comportamiento físico de cada variable:

| Estrategia | Variables Aplicadas | Justificación Física |
| :--- | :--- | :--- |
| **Spline Cúbico / Lineal** | Temperatura, Humedad | Variación suave; el spline preserva la inercia térmica en huecos grandes. |
| **Lineal Siempre** | Presión, Viento | Evita oscilaciones o valores negativos imposibles generados por splines. |
| **Lluvia Inteligente** | Rain, ET | Si los vecinos son 0, se asume 0; de lo contrario, lineal. |
| **Irradiancia Horaria** | Solar Rad, UV | Noche forzada a 0; pico solar (10-14h) usa spline para la curva de campana. |
| **Lineal Circular** | Dirección Viento (Grados) | Maneja la continuidad del ángulo en el paso de 360° a 0°. |
| **Forward-Fill** | Dirección Viento (Texto) | Para variables categóricas, el último valor es la mejor estimación. |

```python
# Ejemplo de lógica de irradiancia horaria
if hora < sunrise or hora > sunset:
    valor_interpolado = 0
elif HORA_PICO_INICIO <= hora <= HORA_PICO_FIN:
    valor_interpolado = self.trazador_cubico(t_gap)
else:
    valor_interpolado = self.interpolar_lineal(t_gap)
```

---

## 6. Librerías Externas

La selección de librerías se justificó por su precisión científica y cumplimiento de estándares internacionales:

*   **astral 3.x:** Utilizada para calcular amanecer y atardecer mediante el algoritmo del USNO (error < 1 min).
*   **pvlib 0.15+:** Referencia del NREL para la posición solar (algoritmo SPA) e irradiancia de cielo despejado (modelo Ineichen-Perez).
*   **ephem 4.x:** Implementa las ecuaciones de Jean Meeus ("Astronomical Algorithms") para determinar fases lunares con precisión de segundos de arco.
*   **plotly:** Elegida por su capacidad de generar archivos HTML autónomos con interactividad del lado del cliente (zoom, pan, selectores), eliminando la necesidad de un servidor activo.

---

## 7. Resultados

El motor estadístico procesó los datasets en un tiempo promedio de **14.6 segundos**.

### Estadísticos Principales (Históricos)
*   **Temperatura (EEP):** Media de 26.11°C con una desviación estándar de 3.84°C. Rango detectado: 18°C a 39°C.
*   **Radiación Solar:** Se corrigieron valores anómalos de hasta 4,355 W/m² (causados por *overshooting* del spline) limitándolos al máximo físico de 1,600 W/m².
*   **Correlación:** Se observó una correlación de Pearson moderada-fuerte en temperatura entre EEP y UES, con ajustes visuales mediante estrellas de fuerza en el dashboard.

---

## 8. Dashboard

El dashboard fue diseñado con tecnología **Glassmorphism**, utilizando fondos animados y tarjetas translúcidas.
*   **Pestañas Implementadas:** Actual (vía iframe WeatherLink), Horario, Tendencias, Mensual, Detalles y Estadísticas.
*   **Interactividad:** Paneles de Plotly con selectores de mes que no requieren recarga de página (utilizan `Plotly.react()` para eficiencia).
*   **Optimización de Carga:** Implementación de *Lazy Loading* e índices por día para reducir el tamaño de los archivos de 15 MB a ~2 MB.

---

## 9. Conclusiones

*   **Logros:** Se cumplió con la implementación de algoritmos numéricos base sin dependencias externas, logrando una precisión estadística equivalente a herramientas comerciales.
*   **Limitaciones:** La falta de datos reales de UV obligó a una estimación matemática. El gap de datos de octubre 2025 en EEP y la avería del piranómetro FV en la UES restringen la continuidad absoluta de los registros.
*   **Trabajo Futuro:** Se plantea la integración de datos de mareas mediante la API IOC para la estación EEP y la profundización en la Fase IV de correlación de Pearson para todas las variables comunes.

---

## 10. Referencias

1.  **Chapra, S.C. & Canale, R.P.** (2015). *Métodos Numéricos para Ingenieros*, 7ma edición. McGraw-Hill. ISBN 978-1-259-25665-4.
2.  **Pocasangre, PhD.** Implementaciones de referencia en lenguaje C para métodos numéricos. Material de cátedra — ANN115, Universidad de El Salvador, 2026.
3.  **Tirtana, M.A., Priyadi, A. & Lystianingrum, V.** (2024). "Improving Power Quality During Partial Shading on 2MWp Photovoltaic Connected to Electric Power System for Coal Mining Conveyor Using Capacitor Bank." *2024 4th International Conference on Electronic and Electrical Engineering and Intelligent System (ICE3IS)*, Yogyakarta, Indonesia, pp. 155–160. doi: 10.1109/ICE3IS62977.2024.10775968.
4.  **Coutinho, M.D., Brunoro, M. & Pompermayer, D.C.** (2021). "Analysis of the Impact of Photovoltaic Distributed Generation on a Medium Voltage Distribution Grid." *2021 14th IEEE International Conference on Industry Applications (INDUSCON)*, São Paulo, Brazil, pp. 1244–1251. doi: 10.1109/INDUSCON51756.2021.9529782.
5.  **Ineichen, P. & Perez, R.** (2002). "A new airmass independent formulation for the Linke turbidity coefficient." *Solar Energy*, 73(3), 151–157.
6.  **IEC 61724-1:2021.** *Photovoltaic System Performance Monitoring — Part 1: Monitoring*. International Electrotechnical Commission.
7.  **Trabajo de Graduación EIE-FIA-UES.** *Rediseño del laboratorio de generación fotovoltaica de la Escuela de Ingeniería Eléctrica de la Facultad de Ingeniería y Arquitectura de la Universidad de El Salvador*, Plan 2020.
8.  **Agreda, K., Erazo, J. & Ramos, J.** (2018). "Impact of a Distributed Photovoltaic Generation on Power Quality in a Low Voltage Distribution Network at Universidad de El Salvador." *2018 IEEE 38th Central America and Panama Convention (CONCAPAN XXXVIII)*, San Salvador, El Salvador. Keywords: flicker, power quality, harmonic voltage distortion, slow voltage variations, photovoltaic generation.