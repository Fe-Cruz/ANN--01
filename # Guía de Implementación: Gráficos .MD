# Guía de Implementación: Gráficos con Desplazamiento Temporal (Time-Window Panning)

## 📌 Objetivo
Implementar un sistema de navegación temporal fluida (hacia adelante y hacia atrás) en gráficos generados con Plotly, simulando la interfaz de Microsoft Weather. 

**Restricción principal:** Todo debe funcionar de manera local (exportado a HTML) sin requerir llamadas de vuelta (callbacks) al servidor Python. Esto se logra modificando dinámicamente el `layout` del gráfico usando la API de JavaScript de Plotly (`Plotly.relayout`).

---

## 🏗️ Arquitectura de la Solución

Para replicar esto en múltiples gráficos, la arquitectura se divide en 3 pasos:

1. **Python (Backend generador):** Crea el gráfico limitando la ventana de tiempo inicial y exporta solo el `<div>` (sin inyectar la librería JS completa en cada gráfico para no saturar el peso del archivo).
2. **HTML/CSS (Estructura visual):** Contenedor relativo que envuelve el gráfico e incluye botones flotantes (flechas) con posición absoluta (`absolute`).
3. **JavaScript (Motor lógico):** Captura el clic, calcula las nuevas fechas en milisegundos y actualiza el eje X.

---

## 💻 Paso 1: Generación del Gráfico en Python

Al momento de configurar el gráfico (`fig.update_layout`), es crucial definir un rango inicial para el eje X. De lo contrario, Plotly mostrará todos los datos comprimidos.

```python
import plotly.graph_objects as go

# 1. Crear figura
fig = go.Figure()
# ... (Aquí agregas tus trazas fig.add_trace(...) para Temp, Presión, etc)

# 2. Restringir la ventana de tiempo (ej. mostrar solo las primeras 6 a 12 horas)
fig.update_layout(
    xaxis=dict(
        type="date",
        range=[fechas_array[0], fechas_array[12]] # <-- CRÍTICO: Limita la vista
    )
)

# 3. Exportar a HTML puro indicando un ID ÚNICO para este gráfico
# include_plotlyjs=False evita que el HTML pese megabytes, cargaremos Plotly por CDN.
div_grafico_1 = fig.to_html(include_plotlyjs=False, full_html=False, div_id="grafico_temperatura")

🎨 Paso 2: Plantilla HTML y Tailwind CSS
Esta estructura se puede usar como un "componente" para variableS (Temperatura, Presión. Nota cómo los botones llaman a la función JS pasando el ID del gráfico.
<script src="[https://cdn.plot.ly/plotly-latest.min.js](https://cdn.plot.ly/plotly-latest.min.js)"></script>

<div class="relative w-full bg-white rounded-xl p-2 border border-slate-100">
    
    <button onclick="desplazarGrafico('grafico_temperatura', -1)" 
            class="absolute left-2 top-1/2 -translate-y-1/2 z-10 bg-white/80 p-3 rounded-full shadow-lg">
        ◀ </button>
    
    <div class="w-full h-[400px]">
        {{ div_grafico_1 }}
    </div>
    
    <button onclick="desplazarGrafico('grafico_temperatura', 1)" 
            class="absolute right-2 top-1/2 -translate-y-1/2 z-10 bg-white/80 p-3 rounded-full shadow-lg">
        ▶ </button>
</div>


⚙️ Paso 3: Lógica Universal en JavaScript
Esta función de JavaScript debe incluirse al final del HTML. Está diseñada para ser reutilizable: recibe el ID del gráfico que se quiere mover, por lo que sirve para todos los gráficos de la página.

<script>
/**
 * Desplaza el eje X de un gráfico de Plotly de forma dinámica.
 * @param {string} idGrafico - El div_id asignado en Python.
 * @param {number} direccion -  -1 para retroceder, 1 para avanzar.
 */
function desplazarGrafico(idGrafico, direccion) {
    var gd = document.getElementById(idGrafico);
    
    // 1. Obtener la ventana de tiempo visible actual
    var rangoActual = gd.layout.xaxis.range;
    var inicioActual = new Date(rangoActual[0]);
    var finActual = new Date(rangoActual[1]);
    
    // 2. Calcular el ancho de la ventana actual en milisegundos
    var amplitudVentana = finActual.getTime() - inicioActual.getTime();
    
    // 3. Desplazar el 75% de la ventana visible para mantener contexto (suavidad)
    var delta = amplitudVentana * 0.75 * direccion; 
    
    var nuevoInicio = new Date(inicioActual.getTime() + delta);
    var nuevoFin = new Date(finActual.getTime() + delta);
    
    // 4. Actualizar Plotly (solo actualiza el eje X, sin recargar toda la data)
    var update = {
        'xaxis.range': [
            nuevoInicio.toISOString().replace('T', ' ').substring(0, 19), 
            nuevoFin.toISOString().replace('T', ' ').substring(0, 19)
        ]
    };
    
    Plotly.relayout(gd, update);
}
</script>

Límites (Hard limits): Si el gráfico muestra comportamiento indeseado al navegar más allá de los datos existentes, se deben agregar variables globales o atributos data-min / data-max en el HTML para limitar las variables nuevoInicio y nuevoFin en el JavaScript.

Componentización: Agrupa este código HTML en una función de Python para que pueda recibir el div del gráfico y el título como parámetros y generar las tarjetas automáticamente en un bucle (ej. una para Talpa y otra para UES).