#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Graficos_Plotly.py
==================
Fase III — Visualización interactiva del dashboard meteorológico.

Genera histogramas y boxplots en Plotly con estilo visual inspirado en
MSN Weather: fondo azul oscuro, tipografía clara, colores diferenciados
por estación.

Diseño:
  - Lee datos de los CSVs _interpolado (ya procesados en Fase I).
  - Usa Estadistica.sturges_bins() para calcular los bins del histograma.
  - Genera cada figura como HTML autónomo (fig.write_html) o como objeto
    Plotly para embeber en el dashboard principal.

Estaciones:
  - 7GT-EEP : San Luis Talpa       — color azul  (#00a8e0)
  - 7GT-UES : Univ. El Salvador    — color naranja (#ff7f0e)

Autor  : Proyecto ANN — Métodos Numéricos
Versión: 1.0 (Fase III)
"""

import os
import math
from datetime import date, timedelta

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from Clase_Meteo_WeatherLink import MeteoWeatherLink
from Estadistica import Estadistica

try:
    from Clase_Solar_Astronomica import SolarAstronomica
    _TIENE_SOLAR = True
except ImportError:
    _TIENE_SOLAR = False

# =============================================================================
# CONFIGURACIÓN VISUAL — ESTILO MSN WEATHER
# =============================================================================

COLOR_EEP        = "#00a8e0"   # Azul claro — EEP (costa)
COLOR_UES        = "#ff7f0e"   # Naranja    — UES (ciudad)
COLOR_FONDO      = "#0d1b2a"   # Azul noche  (fondo del dashboard)
COLOR_PANEL      = "#1a2f4a"   # Azul oscuro (fondo de gráfico)
COLOR_CUADRICULA = "#243b55"   # Líneas de cuadrícula
COLOR_TEXTO      = "#e8f0fe"   # Texto principal (blanco-azulado)
COLOR_TEXTO_DIM  = "#7a9cbd"   # Texto secundario (gris azul)
COLOR_MEDIA      = "#ffd700"   # Línea de media (dorado)
COLOR_MEDIANA    = "#00ff88"   # Línea de mediana (verde menta)

FUENTE           = "Segoe UI, Arial, sans-serif"

MESES_CORTOS = {
    1: "Ene", 2: "Feb", 3: "Mar",  4: "Abr",
    5: "May", 6: "Jun", 7: "Jul",  8: "Ago",
    9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic",
}


def _hex_rgba(hex_color: str, alpha: float = 0.25) -> str:
    """Convierte '#rrggbb' a 'rgba(r, g, b, alpha)' para Plotly."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"

# Variables meteorológicas principales con sus unidades y etiquetas
VARIABLES_INFO = {
    "Temp"           : {"unidad": "°C",    "etiqueta": "Temperatura Exterior"},
    "High Temp"      : {"unidad": "°C",    "etiqueta": "Temperatura Máxima"},
    "Low Temp"       : {"unidad": "°C",    "etiqueta": "Temperatura Mínima"},
    "Hum"            : {"unidad": "%",     "etiqueta": "Humedad Relativa"},
    "Dew Point"      : {"unidad": "°C",    "etiqueta": "Punto de Rocío"},
    "Heat Index"     : {"unidad": "°C",    "etiqueta": "Índice de Calor"},
    "Barometer"      : {"unidad": "hPa",   "etiqueta": "Presión Barométrica"},
    "Avg Wind Speed" : {"unidad": "km/h",  "etiqueta": "Velocidad del Viento"},
    "High Wind Speed": {"unidad": "km/h",  "etiqueta": "Vel. Viento Máxima"},
    "Rain"           : {"unidad": "mm",    "etiqueta": "Precipitación"},
    "Solar Rad"      : {"unidad": "W/m²",  "etiqueta": "Radiación Solar"},
    "ET"             : {"unidad": "mm",    "etiqueta": "Evapotranspiración"},
    "Wet Bulb"       : {"unidad": "°C",    "etiqueta": "Temperatura de Bulbo Húmedo"},
    "Wind Chill"     : {"unidad": "°C",    "etiqueta": "Sensación Térmica"},
    "Inside Temp"    : {"unidad": "°C",    "etiqueta": "Temperatura Interior"},
    "Inside Hum"     : {"unidad": "%",     "etiqueta": "Humedad Interior"},
}

# Conjunto de variables a graficar en el bloque principal del dashboard
VARIABLES_DASHBOARD = [
    "Temp", "High Temp", "Low Temp",
    "Hum",
    "Dew Point",
    "Heat Index",
    "Barometer",
    "Avg Wind Speed",
    "Rain",
    "Solar Rad",
    "ET",
]


# =============================================================================
# CLASE PRINCIPAL
# =============================================================================

class GraficosMeteoro:
    """
    Generador de gráficos Plotly para el dashboard meteorológico.

    Recibe instancias ya cargadas de MeteoWeatherLink y genera:
      - histograma()           : Histograma de una variable para una estación
      - boxplot_simple()       : Boxplot de una variable para una estación
      - histograma_comparado() : Histograma lado a lado EEP vs UES
      - boxplot_comparado()    : Boxplot EEP vs UES en el mismo gráfico
      - panel_variable()       : Histograma + boxplot en un panel 1×2
      - panel_todas()          : Panel completo de todas las variables del dashboard
      - guardar_html()         : Guarda cualquier figura como archivo HTML autónomo
    """

    def __init__(self, eep: MeteoWeatherLink = None, ues: MeteoWeatherLink = None):
        """
        Inicializa el generador con las instancias de estación.

        Args:
            eep : Instancia cargada de MeteoWeatherLink para 7GT-EEP (opcional)
            ues : Instancia cargada de MeteoWeatherLink para 7GT-UES (opcional)
        """
        self.eep = eep
        self.ues = ues
        print("✅ GraficosMeteoro inicializado.")
        if eep:
            print(f"   EEP: '{eep.nombre_estacion}' ({eep.filas:,} filas)")
        if ues:
            print(f"   UES: '{ues.nombre_estacion}' ({ues.filas:,} filas)")

    # =========================================================
    # TEMA BASE DE PLOTLY — MSN WEATHER
    # =========================================================
    def _layout_base(self, titulo: str, eje_x: str = "", eje_y: str = "") -> dict:
        """
        Retorna el diccionario de layout con el tema MSN Weather.

        Args:
            titulo : Título principal del gráfico.
            eje_x  : Etiqueta del eje X.
            eje_y  : Etiqueta del eje Y.

        Returns:
            dict de layout para pasar a fig.update_layout().
        """
        return dict(
            title=dict(
                text=titulo,
                font=dict(family=FUENTE, size=16, color=COLOR_TEXTO),
                x=0.05,
            ),
            paper_bgcolor=COLOR_FONDO,
            plot_bgcolor =COLOR_PANEL,
            font=dict(family=FUENTE, color=COLOR_TEXTO),
            xaxis=dict(
                title=dict(text=eje_x, font=dict(color=COLOR_TEXTO_DIM, size=12)),
                tickfont=dict(color=COLOR_TEXTO_DIM),
                gridcolor=COLOR_CUADRICULA,
                zerolinecolor=COLOR_CUADRICULA,
            ),
            yaxis=dict(
                title=dict(text=eje_y, font=dict(color=COLOR_TEXTO_DIM, size=12)),
                tickfont=dict(color=COLOR_TEXTO_DIM),
                gridcolor=COLOR_CUADRICULA,
                zerolinecolor=COLOR_CUADRICULA,
            ),
            legend=dict(
                bgcolor="rgba(0,0,0,0)",
                bordercolor=COLOR_CUADRICULA,
                font=dict(color=COLOR_TEXTO),
            ),
            margin=dict(l=55, r=20, t=55, b=50),
        )

    # =========================================================
    # HISTOGRAMA — UNA ESTACIÓN
    # =========================================================
    def histograma(self, variable: str, estacion: MeteoWeatherLink,
                   color: str = COLOR_EEP,
                   mostrar_estadisticos: bool = True) -> go.Figure:
        """
        Genera un histograma de una variable para una estación.

        Usa la regla de Sturges (calculada por Estadistica.sturges_bins)
        para determinar el número óptimo de bins.

        Args:
            variable             : Nombre de la variable (ej. "Temp").
            estacion             : Instancia de MeteoWeatherLink.
            color                : Color de las barras del histograma.
            mostrar_estadisticos : Si True, agrega líneas de media y mediana.

        Returns:
            go.Figure con el histograma.
        """
        datos = estacion.obtener_columna(variable)
        if not datos:
            print(f"⚠️ Sin datos para '{variable}' en {estacion.nombre_estacion}")
            return go.Figure()

        info   = VARIABLES_INFO.get(variable, {"unidad": "", "etiqueta": variable})
        unidad = info["unidad"]
        nombre = info["etiqueta"]

        # Calcular estadísticos con la clase Estadistica
        est  = Estadistica(datos)
        n    = len(datos)
        bins = Estadistica.sturges_bins(n)
        media_val   = est.media()
        est.ordenar(verbose=False)
        mediana_val = est.mediana()
        min_val, max_val = est.minimo_maximo()
        desv_val = est.desviacion_estandar_optimizada()

        titulo = (f"{estacion.nombre_estacion} — {nombre} "
                  f"| n={n:,} | μ={media_val:.2f} {unidad} | σ={desv_val:.2f}")

        fig = go.Figure()

        # Barras del histograma
        fig.add_trace(go.Histogram(
            x          = datos,
            nbinsx     = bins,
            name       = f"{estacion.nombre_estacion}",
            marker=dict(
                color  = color,
                opacity= 0.80,
                line=dict(color=COLOR_FONDO, width=0.5),
            ),
            hovertemplate=(
                f"<b>{nombre}</b><br>"
                f"Rango: %{{x}}<br>"
                f"Frecuencia: %{{y}}<br>"
                f"<extra></extra>"
            ),
        ))

        # Líneas de media y mediana
        if mostrar_estadisticos:
            fig.add_vline(
                x=media_val,
                line=dict(color=COLOR_MEDIA, width=2, dash="dash"),
                annotation=dict(
                    text=f"μ={media_val:.2f}",
                    font=dict(color=COLOR_MEDIA, size=11),
                    bgcolor="rgba(0,0,0,0.5)",
                ),
            )
            fig.add_vline(
                x=mediana_val,
                line=dict(color=COLOR_MEDIANA, width=2, dash="dot"),
                annotation=dict(
                    text=f"Md={mediana_val:.2f}",
                    font=dict(color=COLOR_MEDIANA, size=11),
                    bgcolor="rgba(0,0,0,0.5)",
                    yshift=-20,
                ),
            )

        layout = self._layout_base(
            titulo  = titulo,
            eje_x   = f"{nombre} ({unidad})" if unidad else nombre,
            eje_y   = "Frecuencia",
        )
        # Nota de bins bajo el título
        layout["annotations"] = layout.get("annotations", []) + [dict(
            text=f"Bins Sturges: {bins} | Rango: [{min_val:.1f}, {max_val:.1f}] {unidad}",
            xref="paper", yref="paper",
            x=0.05, y=1.0,
            showarrow=False,
            font=dict(color=COLOR_TEXTO_DIM, size=10),
            yanchor="bottom",
        )]
        fig.update_layout(**layout)
        return fig

    # =========================================================
    # BOXPLOT — UNA ESTACIÓN
    # =========================================================
    def boxplot_simple(self, variable: str, estacion: MeteoWeatherLink,
                       color: str = COLOR_EEP) -> go.Figure:
        """
        Genera un boxplot de una variable para una estación.

        Muestra: Q1, mediana, Q3, bigotes (IQR × 1.5), outliers como puntos.

        Args:
            variable : Nombre de la variable.
            estacion : Instancia de MeteoWeatherLink.
            color    : Color de la caja.

        Returns:
            go.Figure con el boxplot.
        """
        datos = estacion.obtener_columna(variable)
        if not datos:
            print(f"⚠️ Sin datos para '{variable}' en {estacion.nombre_estacion}")
            return go.Figure()

        info   = VARIABLES_INFO.get(variable, {"unidad": "", "etiqueta": variable})
        unidad = info["unidad"]
        nombre = info["etiqueta"]

        est = Estadistica(datos)
        est.ordenar(verbose=False)
        q   = est.cuartiles()
        iqr = est.rango_intercuartil()
        min_val, max_val = est.minimo_maximo()

        titulo = (f"{estacion.nombre_estacion} — {nombre} "
                  f"| Q1={q['Q1']:.2f} | Md={q['Q2']:.2f} | Q3={q['Q3']:.2f} | IQR={iqr:.2f}")

        fig = go.Figure()

        fig.add_trace(go.Box(
            y            = datos,
            name         = estacion.nombre_estacion,
            marker_color = color,
            line_color   = color,
            fillcolor    = _hex_rgba(color, 0.25),
            boxmean      = True,  # Agrega línea de media al boxplot
            boxpoints    = "outliers",
            jitter       = 0.3,
            pointpos     = -1.8,
            marker=dict(
                color  = color,
                opacity= 0.4,
                size   = 3,
            ),
            hovertemplate=(
                f"<b>{nombre}</b><br>"
                f"Valor: %{{y:.2f}} {unidad}<br>"
                f"<extra>{estacion.nombre_estacion}</extra>"
            ),
        ))

        layout = self._layout_base(
            titulo  = titulo,
            eje_x   = "",
            eje_y   = f"{nombre} ({unidad})" if unidad else nombre,
        )
        # Anotaciones de cuartiles
        layout["annotations"] = [
            dict(text=f"Min: {min_val:.1f}  Max: {max_val:.1f}",
                 xref="paper", yref="paper",
                 x=0.05, y=1.0, showarrow=False,
                 font=dict(color=COLOR_TEXTO_DIM, size=10),
                 yanchor="bottom"),
        ]
        fig.update_layout(**layout)
        return fig

    # =========================================================
    # HISTOGRAMA — COMPARADO EEP vs UES
    # =========================================================
    def histograma_comparado(self, variable: str,
                              opacidad: float = 0.70) -> go.Figure:
        """
        Genera un histograma con ambas estaciones superpuestas (overlay).

        Útil para comparar la distribución de una variable entre la costa
        (EEP) y la ciudad (UES) en el mismo eje.

        Args:
            variable : Nombre de la variable a comparar.
            opacidad : Transparencia de las barras (0–1). Default 0.70.

        Returns:
            go.Figure con histograma doble.
        """
        info   = VARIABLES_INFO.get(variable, {"unidad": "", "etiqueta": variable})
        unidad = info["unidad"]
        nombre = info["etiqueta"]

        fig = go.Figure()

        datos_eep = self.eep.obtener_columna(variable) if self.eep else []
        datos_ues = self.ues.obtener_columna(variable) if self.ues else []

        if not datos_eep and not datos_ues:
            print(f"⚠️ Sin datos para '{variable}' en ninguna estación.")
            return fig

        # Calcular bins usando el mayor n de las dos estaciones
        n_max = max(len(datos_eep), len(datos_ues))
        bins  = Estadistica.sturges_bins(n_max)

        for datos, nombre_est, color in [
            (datos_eep, "7GT-EEP (San Luis Talpa)", COLOR_EEP),
            (datos_ues, "7GT-UES (UES)",             COLOR_UES),
        ]:
            if not datos:
                continue
            est_obj    = Estadistica(datos)
            media_v    = est_obj.media()
            est_obj.ordenar(verbose=False)
            mediana_v  = est_obj.mediana()

            fig.add_trace(go.Histogram(
                x          = datos,
                nbinsx     = bins,
                name       = f"{nombre_est} (μ={media_v:.1f})",
                opacity    = opacidad,
                marker=dict(
                    color  = color,
                    line=dict(color=COLOR_FONDO, width=0.5),
                ),
                hovertemplate=(
                    f"<b>{nombre_est}</b><br>"
                    f"Rango: %{{x}}<br>"
                    f"Frecuencia: %{{y}}<br>"
                    f"<extra></extra>"
                ),
            ))

        fig.update_layout(barmode="overlay")
        titulo = f"EEP vs UES — {nombre} | Bins Sturges: {bins}"
        fig.update_layout(**self._layout_base(
            titulo  = titulo,
            eje_x   = f"{nombre} ({unidad})" if unidad else nombre,
            eje_y   = "Frecuencia",
        ))
        return fig

    # =========================================================
    # BOXPLOT — COMPARADO EEP vs UES
    # =========================================================
    def boxplot_comparado(self, variable: str) -> go.Figure:
        """
        Genera un boxplot con ambas estaciones en el mismo gráfico.

        Permite comparar visualmente la distribución de una variable entre
        EEP (costa) y UES (ciudad) de forma directa.

        Args:
            variable : Nombre de la variable a comparar.

        Returns:
            go.Figure con boxplot doble.
        """
        info   = VARIABLES_INFO.get(variable, {"unidad": "", "etiqueta": variable})
        unidad = info["unidad"]
        nombre = info["etiqueta"]

        fig = go.Figure()

        for estacion, color in [(self.eep, COLOR_EEP), (self.ues, COLOR_UES)]:
            if estacion is None:
                continue
            datos = estacion.obtener_columna(variable)
            if not datos:
                continue

            est_obj = Estadistica(datos)
            est_obj.ordenar(verbose=False)
            q   = est_obj.cuartiles()
            iqr = est_obj.rango_intercuartil()

            fig.add_trace(go.Box(
                y            = datos,
                name         = estacion.nombre_estacion,
                marker_color = color,
                line_color   = color,
                fillcolor    = _hex_rgba(color, 0.20),
                boxmean      = True,
                boxpoints    = "outliers",
                jitter       = 0.3,
                pointpos     = -1.8,
                marker=dict(color=color, opacity=0.3, size=2),
                hovertemplate=(
                    f"<b>{estacion.nombre_estacion}</b><br>"
                    f"Valor: %{{y:.2f}} {unidad}<br>"
                    f"<extra></extra>"
                ),
            ))

        titulo = f"EEP vs UES — {nombre}"
        fig.update_layout(**self._layout_base(
            titulo  = titulo,
            eje_x   = "",
            eje_y   = f"{nombre} ({unidad})" if unidad else nombre,
        ))
        return fig

    # =========================================================
    # PANEL: HISTOGRAMA + BOXPLOT DE UNA VARIABLE
    # =========================================================
    def panel_variable(self, variable: str,
                       estacion: MeteoWeatherLink = None,
                       modo: str = "individual") -> go.Figure:
        """
        Panel de 1 fila × 2 columnas con histograma (izq) y boxplot (der)
        para una variable.

        Args:
            variable : Nombre de la variable.
            estacion : Estación a usar en modo 'individual'.
                       Si es None y modo='individual', usa EEP.
            modo     : 'individual' (una estación) o 'comparado' (EEP vs UES).

        Returns:
            go.Figure con subplot 1×2.
        """
        if estacion is None:
            estacion = self.eep

        info   = VARIABLES_INFO.get(variable, {"unidad": "", "etiqueta": variable})
        unidad = info["unidad"]
        nombre = info["etiqueta"]

        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=[
                f"Histograma — {nombre}",
                f"Boxplot — {nombre}",
            ],
            horizontal_spacing=0.08,
        )

        if modo == "individual":
            datos = estacion.obtener_columna(variable)
            if not datos:
                return fig
            color  = COLOR_EEP if "EEP" in estacion.nombre_estacion else COLOR_UES
            est_ob = Estadistica(datos)
            bins   = Estadistica.sturges_bins(len(datos))
            media_v = est_ob.media()
            est_ob.ordenar(verbose=False)
            mediana_v = est_ob.mediana()

            # Histograma
            fig.add_trace(go.Histogram(
                x=datos, nbinsx=bins,
                name=estacion.nombre_estacion,
                marker=dict(color=color, opacity=0.80,
                            line=dict(color=COLOR_FONDO, width=0.5)),
            ), row=1, col=1)

            # Líneas estadísticas en histograma
            fig.add_vline(x=media_v, line=dict(color=COLOR_MEDIA, width=2, dash="dash"),
                          row=1, col=1)
            fig.add_vline(x=mediana_v, line=dict(color=COLOR_MEDIANA, width=2, dash="dot"),
                          row=1, col=1)

            # Boxplot
            fig.add_trace(go.Box(
                y=datos, name=estacion.nombre_estacion,
                marker_color=color, line_color=color, fillcolor=_hex_rgba(color, 0.20),
                boxmean=True, boxpoints="outliers",
                jitter=0.3, pointpos=-1.8,
                marker=dict(color=color, opacity=0.3, size=2),
            ), row=1, col=2)

        else:  # modo comparado
            for est, color in [(self.eep, COLOR_EEP), (self.ues, COLOR_UES)]:
                if est is None:
                    continue
                datos = est.obtener_columna(variable)
                if not datos:
                    continue
                bins = Estadistica.sturges_bins(len(datos))

                fig.add_trace(go.Histogram(
                    x=datos, nbinsx=bins, name=est.nombre_estacion,
                    opacity=0.70,
                    marker=dict(color=color, line=dict(color=COLOR_FONDO, width=0.5)),
                ), row=1, col=1)

                fig.add_trace(go.Box(
                    y=datos, name=est.nombre_estacion,
                    marker_color=color, line_color=color, fillcolor=_hex_rgba(color, 0.20),
                    boxmean=True, boxpoints="outliers",
                    jitter=0.3, pointpos=-1.8,
                    marker=dict(color=color, opacity=0.3, size=2),
                ), row=1, col=2)

            fig.update_layout(barmode="overlay")

        # Aplicar estilo MSN a los ejes de ambos subplots
        fig.update_xaxes(
            gridcolor=COLOR_CUADRICULA, zerolinecolor=COLOR_CUADRICULA,
            tickfont=dict(color=COLOR_TEXTO_DIM),
        )
        fig.update_yaxes(
            gridcolor=COLOR_CUADRICULA, zerolinecolor=COLOR_CUADRICULA,
            tickfont=dict(color=COLOR_TEXTO_DIM),
        )
        # Etiqueta eje x del histograma
        fig.update_xaxes(
            title=dict(text=f"{nombre} ({unidad})" if unidad else nombre,
                       font=dict(color=COLOR_TEXTO_DIM, size=11)),
            row=1, col=1
        )
        fig.update_yaxes(
            title=dict(text="Frecuencia",
                       font=dict(color=COLOR_TEXTO_DIM, size=11)),
            row=1, col=1
        )
        fig.update_yaxes(
            title=dict(text=f"{unidad}" if unidad else "",
                       font=dict(color=COLOR_TEXTO_DIM, size=11)),
            row=1, col=2
        )

        estacion_str = estacion.nombre_estacion if modo == "individual" else "EEP vs UES"
        fig.update_layout(
            title=dict(
                text=f"{estacion_str} — {nombre}",
                font=dict(family=FUENTE, size=15, color=COLOR_TEXTO),
                x=0.05,
            ),
            paper_bgcolor=COLOR_FONDO,
            plot_bgcolor =COLOR_PANEL,
            font=dict(family=FUENTE, color=COLOR_TEXTO),
            legend=dict(
                bgcolor="rgba(0,0,0,0)",
                font=dict(color=COLOR_TEXTO),
            ),
            height=400,
            margin=dict(l=55, r=20, t=65, b=45),
        )
        # Estilo de los títulos de subplots generados por make_subplots
        for ann in fig.layout.annotations:
            ann.font.color  = COLOR_TEXTO_DIM
            ann.font.size   = 12
            ann.font.family = FUENTE

        return fig

    # =========================================================
    # PANEL CON SELECTOR DE MES (DROPDOWN)
    # =========================================================
    def panel_variable_mensual(self, variable: str,
                                modo: str = "comparado",
                                estacion: MeteoWeatherLink = None) -> go.Figure:
        """
        Panel histograma + boxplot con un dropdown que filtra por mes.

        El usuario elige "Año completo" o cualquier mes disponible en los datos.
        Todas las trazas están precalculadas en el HTML — no requiere servidor.

        Para mode='comparado' muestra EEP (azul) y UES (naranja) superpuestos.
        Para modo='individual' muestra solo la estación indicada (default: EEP).

        Estrategia de bins: se calculan con Sturges sobre el total del año
        y se fija el mismo ancho de bin (xbins.size) en todos los meses,
        así la escala del eje X no cambia al cambiar de mes.

        Args:
            variable : Nombre de la variable (ej. "Temp").
            modo     : 'comparado' (EEP+UES) o 'individual' (una estación).
            estacion : Estación para modo 'individual' (default: EEP).

        Returns:
            go.Figure con dropdown de meses y subplots histograma+boxplot.
        """
        if modo == "individual" and estacion is None:
            estacion = self.eep

        info   = VARIABLES_INFO.get(variable, {"unidad": "", "etiqueta": variable})
        unidad = info["unidad"]
        nombre = info["etiqueta"]

        # ── Definir las estaciones a usar según el modo ──────
        if modo == "comparado":
            estaciones = [(self.eep, COLOR_EEP), (self.ues, COLOR_UES)]
            estaciones = [(e, c) for e, c in estaciones if e is not None]
        else:
            color = COLOR_EEP if "EEP" in (estacion.nombre_estacion if estacion else "") else COLOR_UES
            estaciones = [(estacion, color)]

        n_por_sel = len(estaciones) * 2   # hist + box por estación por selección

        # ── Recopilar meses disponibles (unión de ambas estaciones) ──
        claves_mes_set = set()
        for est, _ in estaciones:
            datos_mes = est.obtener_columna_por_mes(variable)
            claves_mes_set.update(datos_mes.keys())
        claves_mes = sorted(claves_mes_set)   # [(año, mes), ...]

        if not claves_mes:
            print(f"⚠️ Sin datos mensuales para '{variable}'.")
            return go.Figure()

        # ── Calcular rango global para fijar xbins consistentes ──
        datos_todos = []
        for est, _ in estaciones:
            datos_todos.extend(est.obtener_columna(variable))

        if not datos_todos:
            return go.Figure()

        est_global = Estadistica(datos_todos)
        n_all      = len(datos_todos)
        bins_all   = Estadistica.sturges_bins(n_all)
        global_min, global_max = est_global.minimo_maximo()
        bin_size   = (global_max - global_min) / bins_all if bins_all > 0 else 1.0
        xbins_cfg  = dict(start=global_min, end=global_max + bin_size, size=bin_size)

        # ── Crear figura con subplots 1×2 ────────────────────
        subtitulos = [
            f"Histograma — {nombre}",
            f"Boxplot — {nombre}",
        ]
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=subtitulos,
            horizontal_spacing=0.08,
        )

        # ── Construir trazas: primero "Año completo", luego mes a mes ──
        # Orden fijo: para cada selección k → n_por_sel trazas consecutivas
        # [hist_est0, hist_est1, box_est0, box_est1]  (si comparado)
        # [hist_est0, box_est0]                        (si individual)

        selecciones = [None] + claves_mes   # None = año completo
        n_total_trazas = len(selecciones) * n_por_sel

        for k, sel in enumerate(selecciones):
            visible_ahora = (k == 0)   # solo "Año completo" visible al inicio

            for est, color in estaciones:
                if sel is None:
                    datos_sel = est.obtener_columna(variable)
                else:
                    datos_mes_dict = est.obtener_columna_por_mes(variable)
                    datos_sel = datos_mes_dict.get(sel, [])

                n_sel = len(datos_sel)

                # ── Traza histograma (col=1) ──────────────────
                if n_sel > 0:
                    est_sel   = Estadistica(datos_sel)
                    media_sel = est_sel.media()
                    est_sel.ordenar(verbose=False)
                    mediana_sel = est_sel.mediana()
                    legend_label = (
                        f"{est.nombre_estacion}"
                        + (f" — {MESES_CORTOS[sel[1]]} {sel[0]}" if sel else " — Año completo")
                        + f" (n={n_sel:,})"
                    )
                    fig.add_trace(go.Histogram(
                        x          = datos_sel,
                        xbins      = xbins_cfg,
                        name       = legend_label,
                        visible    = visible_ahora,
                        opacity    = 0.80 if len(estaciones) == 1 else 0.70,
                        showlegend = True,
                        legendgroup= est.nombre_estacion,
                        marker=dict(
                            color=color,
                            line=dict(color=COLOR_FONDO, width=0.5),
                        ),
                        hovertemplate=(
                            f"<b>{est.nombre_estacion}</b><br>"
                            f"Rango: %{{x}}<br>"
                            f"Frecuencia: %{{y}}<br>"
                            f"<extra></extra>"
                        ),
                    ), row=1, col=1)
                else:
                    # Traza vacía para mantener índice consistente
                    fig.add_trace(go.Histogram(
                        x=[], visible=visible_ahora, showlegend=False,
                        name=f"{est.nombre_estacion}_empty_{k}",
                        marker=dict(color=color),
                    ), row=1, col=1)

                # ── Traza boxplot (col=2) ─────────────────────
                if n_sel > 0:
                    fig.add_trace(go.Box(
                        y            = datos_sel,
                        name         = est.nombre_estacion,
                        visible      = visible_ahora,
                        showlegend   = False,
                        legendgroup  = est.nombre_estacion,
                        marker_color = color,
                        line_color   = color,
                        fillcolor    = _hex_rgba(color, 0.20),
                        boxmean      = True,
                        boxpoints    = "outliers",
                        jitter       = 0.3,
                        pointpos     = -1.8,
                        marker=dict(color=color, opacity=0.3, size=2),
                        hovertemplate=(
                            f"<b>{est.nombre_estacion}</b><br>"
                            f"%{{y:.2f}} {unidad}<br>"
                            f"<extra></extra>"
                        ),
                    ), row=1, col=2)
                else:
                    fig.add_trace(go.Box(
                        y=[], visible=visible_ahora, showlegend=False,
                        name=f"{est.nombre_estacion}_box_empty_{k}",
                        marker_color=color,
                    ), row=1, col=2)

        # ── Construir botones del dropdown ───────────────────
        # Cada botón activa exactamente las n_por_sel trazas de su selección
        # y apaga todas las demás.
        botones = []
        for k, sel in enumerate(selecciones):
            # Array de visibilidad: True solo para las trazas de este mes
            vis = [False] * n_total_trazas
            inicio = k * n_por_sel
            for j in range(n_por_sel):
                vis[inicio + j] = True

            # Etiqueta del botón
            if sel is None:
                etiqueta = "📅 Año completo"
            else:
                etiqueta = f"{MESES_CORTOS[sel[1]]} {sel[0]}"

            # Calcular estadísticos para el título dinámico
            datos_btn = []
            for est, _ in estaciones:
                if sel is None:
                    datos_btn.extend(est.obtener_columna(variable))
                else:
                    datos_btn.extend(
                        est.obtener_columna_por_mes(variable).get(sel, [])
                    )

            if datos_btn:
                est_btn = Estadistica(datos_btn)
                media_btn = est_btn.media()
                est_btn.ordenar(verbose=False)
                desv_btn = est_btn.desviacion_estandar_optimizada()
                titulo_btn = (
                    f"{nombre} — {etiqueta.replace('📅 ', '')} "
                    f"| n={len(datos_btn):,} | μ={media_btn:.2f} {unidad} | σ={desv_btn:.2f}"
                )
            else:
                titulo_btn = f"{nombre} — {etiqueta} | Sin datos"

            botones.append(dict(
                label  = etiqueta,
                method = "update",
                args   = [
                    {"visible": vis},
                    {"title.text": titulo_btn},
                ],
            ))

        # ── Aplicar dropdown al layout ────────────────────────
        fig.update_layout(
            updatemenus=[dict(
                type       = "dropdown",
                direction  = "down",
                showactive = True,
                x          = 0.01,
                xanchor    = "left",
                y          = 1.18,
                yanchor    = "top",
                buttons    = botones,
                bgcolor    = COLOR_PANEL,
                bordercolor= COLOR_CUADRICULA,
                font       = dict(color=COLOR_TEXTO, family=FUENTE, size=12),
                active     = 0,
            )],
        )

        # ── Overlay para histogramas superpuestos ─────────────
        if modo == "comparado":
            fig.update_layout(barmode="overlay")

        # ── Estilo de ejes y layout general ──────────────────
        fig.update_xaxes(
            gridcolor=COLOR_CUADRICULA, zerolinecolor=COLOR_CUADRICULA,
            tickfont=dict(color=COLOR_TEXTO_DIM),
        )
        fig.update_yaxes(
            gridcolor=COLOR_CUADRICULA, zerolinecolor=COLOR_CUADRICULA,
            tickfont=dict(color=COLOR_TEXTO_DIM),
        )
        fig.update_xaxes(
            title=dict(
                text=f"{nombre} ({unidad})" if unidad else nombre,
                font=dict(color=COLOR_TEXTO_DIM, size=11),
            ),
            row=1, col=1,
        )
        fig.update_yaxes(
            title=dict(text="Frecuencia", font=dict(color=COLOR_TEXTO_DIM, size=11)),
            row=1, col=1,
        )
        fig.update_yaxes(
            title=dict(
                text=unidad if unidad else "",
                font=dict(color=COLOR_TEXTO_DIM, size=11),
            ),
            row=1, col=2,
        )

        # Título inicial (año completo)
        datos_ini = []
        for est, _ in estaciones:
            datos_ini.extend(est.obtener_columna(variable))
        est_ini  = Estadistica(datos_ini)
        med_ini  = est_ini.media()
        est_ini.ordenar(verbose=False)
        desv_ini = est_ini.desviacion_estandar_optimizada()
        modo_str = "EEP vs UES" if modo == "comparado" else estaciones[0][0].nombre_estacion
        titulo_ini = (
            f"{modo_str} — {nombre} — Año completo "
            f"| n={len(datos_ini):,} | μ={med_ini:.2f} {unidad} | σ={desv_ini:.2f}"
        )

        fig.update_layout(
            title=dict(
                text=titulo_ini,
                font=dict(family=FUENTE, size=14, color=COLOR_TEXTO),
                x=0.05,
            ),
            paper_bgcolor=COLOR_FONDO,
            plot_bgcolor =COLOR_PANEL,
            font=dict(family=FUENTE, color=COLOR_TEXTO),
            legend=dict(
                bgcolor="rgba(0,0,0,0)",
                font=dict(color=COLOR_TEXTO),
                orientation="h",
                y=-0.12,
            ),
            height=440,
            margin=dict(l=55, r=20, t=90, b=60),
        )
        for ann in fig.layout.annotations:
            ann.font.color  = COLOR_TEXTO_DIM
            ann.font.size   = 12
            ann.font.family = FUENTE

        return fig

    # =========================================================
    # ROSA DE VIENTOS — HELPERS
    # =========================================================
    _RUMBOS_16 = ['N','NNE','NE','ENE','E','ESE','SE','SSE',
                  'S','SSW','SW','WSW','W','WNW','NW','NNW']

    def _datos_viento_por_mes(self, estacion: MeteoWeatherLink):
        """
        Agrupa lecturas de 'Prevailing Wind Dir' por (año, mes).

        Returns:
            por_mes : dict {(año, mes): {rumbo: count}}
            total   : dict {rumbo: count}  (año completo)
        """
        total   = {r: 0 for r in self._RUMBOS_16}
        por_mes = {}

        col_idx = estacion._buscar_columna("Prevailing Wind Dir")
        if col_idx is None:
            return {}, total

        for i, fila in enumerate(estacion.datos):
            if col_idx >= len(fila):
                continue
            val = fila[col_idx]
            if not isinstance(val, str):
                continue
            rumbo = val.strip().upper()
            if rumbo not in total:
                continue
            ts = estacion.timestamps[i] if i < len(estacion.timestamps) else None
            if ts is None:
                continue
            clave = (ts.year, ts.month)
            if clave not in por_mes:
                por_mes[clave] = {r: 0 for r in self._RUMBOS_16}
            por_mes[clave][rumbo] += 1
            total[rumbo] += 1

        return por_mes, total

    # =========================================================
    # ROSA DE VIENTOS CON SELECTOR DE MES
    # =========================================================
    def rosa_vientos_mensual(self, modo: str = "comparado") -> go.Figure:
        """
        Rosa de vientos (Barpolar) con selector de mes.

        Muestra la frecuencia relativa (%) de cada dirección del viento
        en los 16 rumbos cardinales. El dropdown permite ver el año
        completo o cualquier mes disponible en los datos.

        Modo 'comparado': EEP (azul) y UES (naranja) superpuestos.
        Modo 'individual': solo EEP.

        Returns:
            go.Figure con rosa de vientos interactiva.
        """
        if modo == "comparado":
            estaciones = [(e, c) for e, c in
                          [(self.eep, COLOR_EEP), (self.ues, COLOR_UES)] if e]
        else:
            estaciones = [(self.eep, COLOR_EEP)] if self.eep else []

        if not estaciones:
            return go.Figure()

        # ── Recopilar datos por mes para cada estación ───────
        datos_todos = {}
        for est, _ in estaciones:
            pm, total = self._datos_viento_por_mes(est)
            datos_todos[est.nombre_estacion] = {"por_mes": pm, "total": total}

        claves_mes = sorted(
            set().union(*[set(v["por_mes"].keys()) for v in datos_todos.values()])
        )
        selecciones  = [None] + claves_mes
        n_por_sel    = len(estaciones)
        n_total_trazas = len(selecciones) * n_por_sel

        fig = go.Figure()

        for k, sel in enumerate(selecciones):
            visible_ahora = (k == 0)

            for est, color in estaciones:
                d = datos_todos[est.nombre_estacion]
                freq = d["total"] if sel is None else d["por_mes"].get(
                    sel, {r: 0 for r in self._RUMBOS_16}
                )
                total_cnt = sum(freq.values())
                r_pct = [freq[r] / total_cnt * 100 if total_cnt > 0 else 0
                         for r in self._RUMBOS_16]

                etiq = ("Año completo" if sel is None
                        else f"{MESES_CORTOS[sel[1]]} {sel[0]}")

                fig.add_trace(go.Barpolar(
                    r         = r_pct,
                    theta     = self._RUMBOS_16,
                    name      = f"{est.nombre_estacion} — {etiq}",
                    visible   = visible_ahora,
                    opacity   = 0.75,
                    marker    = dict(
                        color = color,
                        line  = dict(color=COLOR_FONDO, width=0.6),
                    ),
                    hovertemplate=(
                        "<b>%{theta}</b><br>"
                        "Frecuencia: %{r:.1f}%<br>"
                        f"<extra>{est.nombre_estacion}</extra>"
                    ),
                ))

        # ── Dropdown ─────────────────────────────────────────
        botones = []
        for k, sel in enumerate(selecciones):
            vis = [False] * n_total_trazas
            for j in range(n_por_sel):
                vis[k * n_por_sel + j] = True
            etiq = ("📅 Año completo" if sel is None
                    else f"{MESES_CORTOS[sel[1]]} {sel[0]}")
            botones.append(dict(
                label  = etiq,
                method = "update",
                args   = [
                    {"visible": vis},
                    {"title.text": f"Rosa de Vientos — {etiq.replace('📅 ','')}"},
                ],
            ))

        # ── Layout polar ─────────────────────────────────────
        fig.update_layout(
            title=dict(
                text="Rosa de Vientos — Año completo",
                font=dict(family=FUENTE, size=15, color=COLOR_TEXTO),
                x=0.05,
            ),
            polar=dict(
                bgcolor     = COLOR_PANEL,
                angularaxis = dict(
                    direction = "clockwise",
                    tickfont  = dict(color=COLOR_TEXTO_DIM, size=11),
                    gridcolor = COLOR_CUADRICULA,
                    linecolor = COLOR_CUADRICULA,
                ),
                radialaxis  = dict(
                    tickfont    = dict(color=COLOR_TEXTO_DIM, size=9),
                    gridcolor   = COLOR_CUADRICULA,
                    ticksuffix  = "%",
                    angle       = 45,
                ),
            ),
            paper_bgcolor = COLOR_FONDO,
            font          = dict(family=FUENTE, color=COLOR_TEXTO),
            legend        = dict(
                bgcolor    = "rgba(0,0,0,0)",
                font       = dict(color=COLOR_TEXTO),
                orientation= "h",
                y          = -0.08,
            ),
            updatemenus=[dict(
                type="dropdown", direction="down", showactive=True,
                x=0.01, xanchor="left", y=1.12, yanchor="top",
                buttons=botones,
                bgcolor=COLOR_PANEL, bordercolor=COLOR_CUADRICULA,
                font=dict(color=COLOR_TEXTO, family=FUENTE, size=12),
                active=0,
            )],
            height  = 540,
            margin  = dict(l=20, r=20, t=90, b=50),
        )
        return fig

    # =========================================================
    # PANEL ASTRONÓMICO — SOL Y LUNA CON SELECTOR DE MES
    # =========================================================
    def panel_astronomico_mensual(self, estacion: MeteoWeatherLink = None) -> go.Figure:
        """
        Panel con amanecer/atardecer y fases lunares con selector de mes.

        Subplots:
          Izquierda : Horas de amanecer (dorado) y atardecer (naranja) por día.
                      Área sombreada = horas de luz solar.
          Derecha   : Porcentaje de iluminación lunar por día +
                      horas de moonrise/moonset en el hover.

        Selector dropdown: "Año completo" (promedio mensual) o mes específico.

        Requiere Clase_Solar_Astronomica.py con astral + pvlib + ephem.

        Args:
            estacion : Estación para calcular la posición geográfica.
                       Default: EEP. (Ambas estaciones están tan cerca
                       que el resultado astronómico es prácticamente igual.)

        Returns:
            go.Figure con panel astronómico interactivo.
        """
        if not _TIENE_SOLAR:
            print("⚠️ SolarAstronomica no disponible (falta astral/pvlib/ephem).")
            return go.Figure()

        if estacion is None:
            estacion = self.eep
        if estacion is None:
            return go.Figure()

        # Altitudes conocidas de las estaciones
        altitudes = {"7GT-EEP": 30.0, "7GT-UES": 700.0}
        alt = altitudes.get(estacion.nombre_estacion, 0.0)
        sol = SolarAstronomica(estacion.nombre_estacion, estacion.lat, estacion.lon, alt)

        # ── Determinar fechas disponibles en los datos ────────
        fechas_set = set()
        for ts in estacion.timestamps:
            if ts:
                fechas_set.add(ts.date())

        if not fechas_set:
            return go.Figure()

        claves_mes = sorted({(d.year, d.month) for d in fechas_set})

        # ── Pre-calcular datos astronómicos (una vez) ─────────
        print(f"\n⏳ Calculando datos astronómicos ({len(claves_mes)} meses)...")

        # Estructura: {fecha: {amanecer_h, atardecer_h, dur_h,
        #                       luna_pct, nombre_fase,
        #                       moonrise_h, moonset_h, ...strings}}
        cache_diario = {}
        promedios_mes = {}  # {(año,mes): promedios para "año completo"}

        for clave in claves_mes:
            año, mes = clave
            fechas_mes = sorted(d for d in fechas_set if d.year == año and d.month == mes)
            datos_mes_loc = {}

            for fecha in fechas_mes:
                if fecha in cache_diario:
                    datos_mes_loc[fecha] = cache_diario[fecha]
                    continue
                try:
                    ev  = sol.eventos_solares(fecha)
                    lun = sol.fase_lunar(fecha)
                    lev = sol.eventos_lunares(fecha)

                    def _hh(dt):
                        return dt.hour + dt.minute / 60.0 if dt else None

                    entrada = {
                        "amanecer_h"  : _hh(ev.get("amanecer")),
                        "atardecer_h" : _hh(ev.get("atardecer")),
                        "dur_h"       : ev.get("duracion_horas"),
                        "luna_pct"    : lun.get("iluminacion_pct"),
                        "nombre_fase" : lun.get("nombre_fase", ""),
                        "emoji_luna"  : lun.get("emoji", "🌙"),
                        "moonrise_h"  : _hh(lev.get("moonrise")),
                        "moonset_h"   : _hh(lev.get("moonset")),
                        "amanecer_str": ev.get("amanecer_str", ""),
                        "atardecer_str": ev.get("atardecer_str", ""),
                        "moonrise_str": lev.get("moonrise_str", "N/D"),
                        "moonset_str" : lev.get("moonset_str", "N/D"),
                    }
                    cache_diario[fecha]   = entrada
                    datos_mes_loc[fecha]  = entrada
                except Exception:
                    pass

            # Promedios mensuales para la vista "Año completo"
            def _avg(key):
                vals = [v[key] for v in datos_mes_loc.values() if v.get(key) is not None]
                return sum(vals) / len(vals) if vals else None

            promedios_mes[clave] = {
                "amanecer_avg"  : _avg("amanecer_h"),
                "atardecer_avg" : _avg("atardecer_h"),
                "dur_avg"       : _avg("dur_h"),
                "luna_avg"      : _avg("luna_pct"),
                "moonrise_avg"  : _avg("moonrise_h"),
                "moonset_avg"   : _avg("moonset_h"),
                "n_dias"        : len(datos_mes_loc),
            }

        print("✅ Datos astronómicos listos.")

        # ── Crear figura ──────────────────────────────────────
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=["☀️  Amanecer & Atardecer", "🌙  Fase Lunar & Luna"],
            horizontal_spacing=0.10,
        )

        # n_por_sel = 3 trazas por selección:
        #   [0] amanecer  (col=1)
        #   [1] atardecer (col=1)
        #   [2] luna %    (col=2)
        n_por_sel = 3
        selecciones    = [None] + claves_mes
        n_total_trazas = len(selecciones) * n_por_sel

        for k, sel in enumerate(selecciones):
            visible_ahora = (k == 0)

            if sel is None:
                # ── Año completo: un punto por mes ──────────
                x_lbl      = [f"{MESES_CORTOS[m]} {a}" for a, m in claves_mes]
                aman_vals  = [promedios_mes[c]["amanecer_avg"]  for c in claves_mes]
                atat_vals  = [promedios_mes[c]["atardecer_avg"] for c in claves_mes]
                luna_vals  = [promedios_mes[c]["luna_avg"]      for c in claves_mes]
                mr_str     = [f"{promedios_mes[c]['moonrise_avg']:.2f}h"
                              if promedios_mes[c]['moonrise_avg'] else "N/D"
                              for c in claves_mes]
                ms_str     = [f"{promedios_mes[c]['moonset_avg']:.2f}h"
                              if promedios_mes[c]['moonset_avg'] else "N/D"
                              for c in claves_mes]
                dur_vals   = [promedios_mes[c]["dur_avg"]       for c in claves_mes]
                hover_sol  = [
                    f"Promedio mensual<br>☀ {a or 'N/D':.2f}h   sunset: {s or 'N/D':.2f}h<br>"
                    f"Duración luz: {d or 0:.1f}h"
                    for a, s, d in zip(aman_vals, atat_vals, dur_vals)
                ]
            else:
                # ── Mes específico: un punto por día ─────────
                año, mes   = sel
                fechas_ord = sorted(d for d in fechas_set
                                    if d.year == año and d.month == mes
                                    and d in cache_diario)
                x_lbl      = [str(f.day) for f in fechas_ord]
                aman_vals  = [cache_diario[f]["amanecer_h"]  for f in fechas_ord]
                atat_vals  = [cache_diario[f]["atardecer_h"] for f in fechas_ord]
                luna_vals  = [cache_diario[f]["luna_pct"]    for f in fechas_ord]
                mr_str     = [cache_diario[f]["moonrise_str"] for f in fechas_ord]
                ms_str     = [cache_diario[f]["moonset_str"]  for f in fechas_ord]
                fases      = [cache_diario[f]["nombre_fase"]  for f in fechas_ord]
                emojis     = [cache_diario[f]["emoji_luna"]   for f in fechas_ord]
                hover_sol  = [
                    f"Día {x}<br>🌅 {a:.2f}h  🌇 {s:.2f}h"
                    for x, a, s in zip(x_lbl, aman_vals, atat_vals)
                ]

            # ── Traza 1: Amanecer ─────────────────────────────
            fig.add_trace(go.Scatter(
                x            = x_lbl,
                y            = aman_vals,
                name         = "Amanecer" if k == 0 else f"_am_{k}",
                visible      = visible_ahora,
                showlegend   = (k == 0),
                mode         = "lines+markers",
                line         = dict(color="#FFD700", width=2),
                marker       = dict(color="#FFD700", size=5, symbol="circle"),
                hovertemplate= (
                    "<b>🌅 Amanecer</b><br>%{x}: %{y:.2f}h<br>"
                    "<extra>Amanecer</extra>"
                ),
            ), row=1, col=1)

            # ── Traza 2: Atardecer (rellena hacia amanecer) ──
            fig.add_trace(go.Scatter(
                x            = x_lbl,
                y            = atat_vals,
                name         = "Atardecer" if k == 0 else f"_at_{k}",
                visible      = visible_ahora,
                showlegend   = (k == 0),
                mode         = "lines+markers",
                fill         = "tonexty",
                fillcolor    = "rgba(255,200,50,0.12)",
                line         = dict(color="#FF8C00", width=2),
                marker       = dict(color="#FF8C00", size=5, symbol="circle"),
                hovertemplate= (
                    "<b>🌇 Atardecer</b><br>%{x}: %{y:.2f}h<br>"
                    "<extra>Atardecer</extra>"
                ),
            ), row=1, col=1)

            # ── Traza 3: Fase Lunar % ─────────────────────────
            # Hover con moonrise/moonset incluido
            if sel is None:
                hover_luna = [
                    f"Luna promedio: {l:.1f}%<br>🌙 Salida: {r}  Puesta: {s}"
                    for l, r, s in zip(luna_vals, mr_str, ms_str)
                ]
            else:
                hover_luna = [
                    f"Día {x}: {l:.1f}%<br>{em} {f}<br>🌙 Salida: {r}  Puesta: {s}"
                    for x, l, f, em, r, s in zip(
                        x_lbl, luna_vals, fases, emojis, mr_str, ms_str)
                ]

            # Color de cada punto según porcentaje lunar
            luna_colores = []
            for lv in luna_vals:
                if lv is None:
                    luna_colores.append("#444")
                elif lv < 10:
                    luna_colores.append("#334")        # Luna nueva (casi negro)
                elif lv < 50:
                    luna_colores.append("#8899bb")     # Creciente
                elif lv < 90:
                    luna_colores.append("#aabbdd")     # Menguante
                else:
                    luna_colores.append("#e8f0fe")     # Luna llena (casi blanco)

            fig.add_trace(go.Scatter(
                x            = x_lbl,
                y            = luna_vals,
                name         = "Fase Lunar %" if k == 0 else f"_luna_{k}",
                visible      = visible_ahora,
                showlegend   = (k == 0),
                mode         = "lines+markers",
                line         = dict(color="#C0C8E0", width=2, dash="dot"),
                marker       = dict(color=luna_colores, size=7,
                                    line=dict(color="#aabbdd", width=1)),
                hovertemplate= "%{customdata}<extra></extra>",
                customdata   = hover_luna,
            ), row=1, col=2)

        # ── Dropdown ─────────────────────────────────────────
        botones = []
        for k, sel in enumerate(selecciones):
            vis = [False] * n_total_trazas
            for j in range(n_por_sel):
                vis[k * n_por_sel + j] = True

            if sel is None:
                etiq   = "📅 Año completo"
                titulo = "Sol & Luna — Promedio mensual (Año completo)"
            else:
                etiq   = f"{MESES_CORTOS[sel[1]]} {sel[0]}"
                titulo = f"Sol & Luna — {etiq} (por día)"

            botones.append(dict(
                label  = etiq,
                method = "update",
                args   = [{"visible": vis}, {"title.text": titulo}],
            ))

        # ── Layout ───────────────────────────────────────────
        fig.update_xaxes(
            gridcolor  = COLOR_CUADRICULA,
            zerolinecolor = COLOR_CUADRICULA,
            tickfont   = dict(color=COLOR_TEXTO_DIM, size=10),
        )
        fig.update_yaxes(
            gridcolor  = COLOR_CUADRICULA,
            zerolinecolor = COLOR_CUADRICULA,
            tickfont   = dict(color=COLOR_TEXTO_DIM, size=10),
        )
        fig.update_yaxes(
            title=dict(text="Hora del día (h)", font=dict(color=COLOR_TEXTO_DIM, size=11)),
            range=[4.5, 20.5], row=1, col=1,
        )
        fig.update_yaxes(
            title=dict(text="Iluminación (%)", font=dict(color=COLOR_TEXTO_DIM, size=11)),
            range=[-2, 105], row=1, col=2,
        )
        fig.update_xaxes(
            title=dict(text="Día del mes", font=dict(color=COLOR_TEXTO_DIM, size=11)),
            row=1, col=1,
        )
        fig.update_xaxes(
            title=dict(text="Día del mes", font=dict(color=COLOR_TEXTO_DIM, size=11)),
            row=1, col=2,
        )

        fig.update_layout(
            title=dict(
                text="Sol & Luna — Año completo (promedio mensual)",
                font=dict(family=FUENTE, size=14, color=COLOR_TEXTO),
                x=0.05,
            ),
            paper_bgcolor = COLOR_FONDO,
            plot_bgcolor  = COLOR_PANEL,
            font          = dict(family=FUENTE, color=COLOR_TEXTO),
            legend        = dict(
                bgcolor    = "rgba(0,0,0,0)",
                font       = dict(color=COLOR_TEXTO),
                orientation= "h",
                y          = -0.14,
            ),
            updatemenus=[dict(
                type="dropdown", direction="down", showactive=True,
                x=0.01, xanchor="left", y=1.15, yanchor="top",
                buttons=botones,
                bgcolor=COLOR_PANEL, bordercolor=COLOR_CUADRICULA,
                font=dict(color=COLOR_TEXTO, family=FUENTE, size=12),
                active=0,
            )],
            height  = 450,
            margin  = dict(l=60, r=20, t=95, b=60),
        )
        for ann in fig.layout.annotations:
            ann.font.color  = COLOR_TEXTO_DIM
            ann.font.size   = 12
            ann.font.family = FUENTE

        return fig

    # =========================================================
    # PANEL COMPLETO — TODAS LAS VARIABLES DEL DASHBOARD
    # =========================================================
    def panel_todas(self, variables: list = None, modo: str = "comparado",
                    carpeta_salida: str = ".", prefijo: str = "graf") -> list:
        """
        Genera y guarda el panel (histograma+boxplot) de cada variable en la lista.

        Un archivo HTML por variable, en la carpeta indicada.
        Retorna la lista de rutas generadas.

        Args:
            variables      : Lista de variables a graficar. None = VARIABLES_DASHBOARD.
            modo           : 'comparado' (EEP+UES) o 'individual' (solo EEP).
            carpeta_salida : Carpeta donde se guardan los HTML.
            prefijo        : Prefijo del nombre de archivo (ej. "graf" → "graf_Temp.html").

        Returns:
            Lista de rutas de archivos HTML generados.
        """
        if variables is None:
            variables = VARIABLES_DASHBOARD

        os.makedirs(carpeta_salida, exist_ok=True)
        rutas = []

        print(f"\n{'='*60}")
        print(f"  Fase III — Generando gráficos ({len(variables)} variables)")
        print(f"  Modo: {modo} | Carpeta: {carpeta_salida}")
        print(f"{'='*60}")

        for var in variables:
            print(f"  ⏳ {var}...", end=" ")
            try:
                fig = self.panel_variable_mensual(var, modo=modo)
                nombre_archivo = f"{prefijo}_{var.replace(' ', '_')}.html"
                ruta = os.path.join(carpeta_salida, nombre_archivo)
                self.guardar_html(fig, ruta)
                rutas.append(ruta)
                print(f"✅ {nombre_archivo}")
            except Exception as e:
                print(f"❌ {e}")

        print(f"\n✅ {len(rutas)} gráficos generados en '{carpeta_salida}'.")
        return rutas

    # =========================================================
    # GUARDAR HTML
    # =========================================================
    def guardar_html(self, fig: go.Figure, ruta: str,
                     incluir_plotly_js: str = "cdn") -> str:
        """
        Guarda una figura Plotly como archivo HTML autónomo.

        Args:
            fig             : Figura de Plotly a guardar.
            ruta            : Ruta completa del archivo .html de salida.
            incluir_plotly_js: 'cdn' (archivo pequeño, requiere internet) o
                               'inline' (archivo grande, funciona offline).

        Returns:
            Ruta del archivo guardado.
        """
        os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
        fig.write_html(
            ruta,
            include_plotlyjs=incluir_plotly_js,
            full_html=True,
        )
        print(f"💾 HTML guardado: {os.path.basename(ruta)}")
        return ruta


# =============================================================================
# BLOQUE DE PRUEBA
# =============================================================================
if __name__ == '__main__':
    CARPETA = os.path.dirname(os.path.abspath(__file__))

    CSV_EEP_INTERP = os.path.join(CARPETA, "7GT-EEP_interpolado.csv")
    CSV_UES_INTERP = os.path.join(CARPETA, "7GT-UES_interpolado.csv")

    # ── Cargar estaciones desde CSVs ya procesados ──────────
    print("\n" + "="*60)
    print("  Cargando CSVs interpolados...")
    print("="*60)

    eep = MeteoWeatherLink("7GT-EEP", 13.4739, -89.0960, 5)
    eep.cargar_csv_procesado(CSV_EEP_INTERP)

    ues = MeteoWeatherLink("7GT-UES", 13.7179, -89.2018, 15)
    ues.cargar_csv_procesado(CSV_UES_INTERP)

    # ── Inicializar generador de gráficos ───────────────────
    graf = GraficosMeteoro(eep=eep, ues=ues)

    CARPETA_OUT = os.path.join(CARPETA, "graficos")

    # ── 1. Panel Temperatura con selector de mes ────────────
    print("\n1. Panel mensual Temp — EEP vs UES")
    fig1 = graf.panel_variable_mensual("Temp", modo="comparado")
    graf.guardar_html(fig1, os.path.join(CARPETA_OUT, "panel_Temp.html"))

    # ── 2. Rosa de vientos con selector de mes ───────────────
    print("\n2. Rosa de vientos comparada EEP vs UES")
    fig2 = graf.rosa_vientos_mensual(modo="comparado")
    graf.guardar_html(fig2, os.path.join(CARPETA_OUT, "rosa_vientos.html"))

    # ── 3. Panel Sol & Luna con selector de mes ───────────────
    print("\n3. Panel Sol & Luna (usa EEP para coordenadas)")
    fig3 = graf.panel_astronomico_mensual(estacion=eep)
    graf.guardar_html(fig3, os.path.join(CARPETA_OUT, "panel_sol_luna.html"))

    # ── 4. Todas las variables del dashboard ─────────────────
    print("\n4. Generando todas las variables del dashboard...")
    rutas = graf.panel_todas(
        variables      = VARIABLES_DASHBOARD,
        modo           = "comparado",
        carpeta_salida = CARPETA_OUT,
        prefijo        = "panel",
    )

    print(f"\n✅ Fase III completada.")
    print(f"   Temperatura  : {CARPETA_OUT}/panel_Temp.html")
    print(f"   Rosa vientos : {CARPETA_OUT}/rosa_vientos.html")
    print(f"   Sol & Luna   : {CARPETA_OUT}/panel_sol_luna.html")
