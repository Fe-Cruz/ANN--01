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

        # Para Rain los ceros dominan: histogram y boxplot solo sobre eventos > 0
        es_lluvia = (variable == "Rain")

        est_global = Estadistica(datos_todos)
        n_all      = len(datos_todos)
        bins_all   = Estadistica.sturges_bins(n_all)
        global_min, global_max = est_global.minimo_maximo()
        bin_size   = (global_max - global_min) / bins_all if bins_all > 0 else 1.0
        xbins_cfg  = dict(start=global_min, end=global_max + bin_size, size=bin_size)

        if es_lluvia:
            datos_pos_global = [v for v in datos_todos if v > 0]
            if datos_pos_global:
                est_pos = Estadistica(datos_pos_global)
                bins_pos = Estadistica.sturges_bins(len(datos_pos_global))
                pos_min, pos_max = est_pos.minimo_maximo()
                bs = (pos_max - pos_min) / bins_pos if bins_pos > 0 else 0.1
                xbins_cfg = dict(start=pos_min, end=pos_max + bs, size=bs)
            else:
                xbins_cfg = dict(start=0, end=1, size=0.1)

        # ── Crear figura con subplots 1×2 ────────────────────
        subtitulos = [
            f"Histograma — {nombre}" + (" (solo eventos >0 mm)" if es_lluvia else ""),
            f"Boxplot — {nombre}" + (" (eventos >0 mm)" if es_lluvia else ""),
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

                    # Para lluvia: solo mostrar eventos de precipitación (>0 mm)
                    if es_lluvia:
                        datos_hist = [v for v in datos_sel if v > 0]
                        n_eventos  = len(datos_hist)
                        n_secos    = n_sel - n_eventos
                        pct_secos  = n_secos / n_sel * 100 if n_sel else 0
                        leyenda_extra = (
                            f" | eventos={n_eventos:,} | secos={n_secos:,} ({pct_secos:.0f}%)"
                        )
                    else:
                        datos_hist   = datos_sel
                        n_eventos    = n_sel
                        leyenda_extra = ""

                    legend_label = (
                        f"{est.nombre_estacion}"
                        + (f" — {MESES_CORTOS[sel[1]]} {sel[0]}" if sel else " — Año completo")
                        + f" (n={n_sel:,}){leyenda_extra}"
                    )
                    fig.add_trace(go.Histogram(
                        x          = datos_hist if datos_hist else [0],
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
                    # Para lluvia: boxplot solo sobre eventos (>0 mm) — evita caja degenerada
                    if es_lluvia:
                        datos_box = [v for v in datos_sel if v > 0]
                        bp_points = "outliers" if len(datos_box) < 500 else False
                    else:
                        datos_box = datos_sel
                        bp_points = "outliers"

                    if datos_box:
                        fig.add_trace(go.Box(
                            y            = datos_box,
                            name         = est.nombre_estacion,
                            visible      = visible_ahora,
                            showlegend   = False,
                            legendgroup  = est.nombre_estacion,
                            marker_color = color,
                            line_color   = color,
                            fillcolor    = _hex_rgba(color, 0.20),
                            boxmean      = True,
                            boxpoints    = bp_points,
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
                        # Mes completamente seco: traza vacía
                        fig.add_trace(go.Box(
                            y=[], visible=visible_ahora, showlegend=False,
                            name=f"{est.nombre_estacion}_dry_{k}",
                            marker_color=color,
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
                if es_lluvia:
                    datos_ev = [v for v in datos_btn if v > 0]
                    n_ev = len(datos_ev)
                    n_sc = len(datos_btn) - n_ev
                    if datos_ev:
                        est_btn   = Estadistica(datos_ev)
                        media_btn = est_btn.media()
                        est_btn.ordenar(verbose=False)
                        desv_btn  = est_btn.desviacion_estandar_optimizada()
                        titulo_btn = (
                            f"{nombre} — {etiqueta.replace('📅 ', '')} "
                            f"| n={len(datos_btn):,} | eventos={n_ev:,} | secos={n_sc:,} "
                            f"| μ_ev={media_btn:.2f} {unidad} | σ_ev={desv_btn:.2f}"
                        )
                    else:
                        titulo_btn = (
                            f"{nombre} — {etiqueta.replace('📅 ', '')} "
                            f"| n={len(datos_btn):,} | Mes completamente seco (100% ceros)"
                        )
                else:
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
        if es_lluvia:
            fig.update_yaxes(rangemode="nonnegative", row=1, col=2)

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

    # Bins de velocidad según Escala de Beaufort (OMM/WMO) en km/h
    # Referencia: WMO-No. 8, Guide to Meteorological Instruments and Methods
    #             of Observation (2018 Ed.), Annex 4.B — Beaufort Wind Scale.
    _WIND_BINS = [
        ("Calma (B0) · <1 km/h",          0,   1),   # Beaufort 0
        ("Brisa leve (B1–2) · 1–11 km/h", 1,  12),   # Beaufort 1–2
        ("Moderada (B3–4) · 12–28 km/h",  12,  29),  # Beaufort 3–4
        ("Fresca (B5–6) · 29–49 km/h",    29,  50),  # Beaufort 5–6
        ("Fuerte+ (B7+) · ≥50 km/h",      50,  float('inf')),  # Beaufort 7+
    ]

    # Color fijo de hover por estación (independiente del tono del bin)
    _HOVER_COLOR_EST = {"eep": COLOR_EEP, "ues": COLOR_UES}

    def _datos_viento_por_mes(self, estacion: MeteoWeatherLink):
        """
        Agrupa lecturas de Prevailing Wind Dir × Avg Wind Speed por (año, mes)
        y por bin de velocidad.

        Returns:
            por_mes : {(año, mes): {bin_label: {rumbo: count}}}
            total   : {bin_label: {rumbo: count}}
        """
        bins       = self._WIND_BINS
        bin_labels = [b[0] for b in bins]
        zero_row   = lambda: {r: 0 for r in self._RUMBOS_16}

        total   = {b: zero_row() for b in bin_labels}
        por_mes = {}

        col_dir = estacion._buscar_columna("Prevailing Wind Dir")
        col_spd = estacion._buscar_columna("Avg Wind Speed")
        if col_dir is None:
            return {}, total

        for i, fila in enumerate(estacion.datos):
            if col_dir >= len(fila):
                continue
            val_dir = fila[col_dir]
            if not isinstance(val_dir, str):
                continue
            rumbo = val_dir.strip().upper()
            if rumbo not in self._RUMBOS_16:
                continue

            # Velocidad del mismo registro (None si no existe columna)
            spd = None
            if col_spd is not None and col_spd < len(fila):
                try:
                    spd = float(fila[col_spd])
                except (TypeError, ValueError):
                    spd = None

            # Clasificar en bin
            bin_label = bin_labels[0]
            if spd is not None:
                for lbl, lo, hi in bins:
                    if lo <= spd < hi:
                        bin_label = lbl
                        break

            ts = estacion.timestamps[i] if i < len(estacion.timestamps) else None
            if ts is None:
                continue
            clave = (ts.year, ts.month)
            if clave not in por_mes:
                por_mes[clave] = {b: zero_row() for b in bin_labels}

            por_mes[clave][bin_label][rumbo] += 1
            total[bin_label][rumbo] += 1

        return por_mes, total

    # =========================================================
    # ROSA DE VIENTOS CON SELECTOR DE MES
    # =========================================================
    # Gradientes de color por estación — 5 tonos (claro → oscuro), uno por clase Beaufort
    _COLORES_BINS = {
        "eep": ["#e8f4ff", "#a8d8f5", "#4db8f0", "#0072c6", "#002f6c"],  # azules
        "ues": ["#fff3e0", "#ffcc7a", "#f5a535", "#d45f00", "#7a2b00"],  # naranjas
    }

    def rosa_vientos_mensual(self, modo: str = "comparado",
                              solo_estacion: str = None) -> go.Figure:
        """
        Rosa de vientos (Barpolar apilado) con 4 bins de velocidad y selector de mes.
        Cada bin usa un tono distinto dentro de la paleta de la estación.

        Args:
            solo_estacion: 'eep' | 'ues' | None (None = ambas, lado a lado).
        """
        from plotly.subplots import make_subplots

        # ── Determinar estaciones activas ────────────────────
        pares_candidatos = [
            ("eep", self.eep),
            ("ues", self.ues),
        ]
        if solo_estacion:
            pares_candidatos = [(k, e) for k, e in pares_candidatos
                                if k == solo_estacion]
        pares = [(k, e) for k, e in pares_candidatos if e is not None]

        if not pares:
            return go.Figure()

        bin_labels = [b[0] for b in self._WIND_BINS]
        n_bins     = len(bin_labels)

        # ── Recopilar datos por estación ─────────────────────
        datos_todos = {}
        for clave_est, est in pares:
            pm, total = self._datos_viento_por_mes(est)
            datos_todos[clave_est] = {
                "est": est, "por_mes": pm, "total": total,
                "colores": self._COLORES_BINS[clave_est],
            }

        claves_mes = sorted(
            set().union(*[set(v["por_mes"].keys()) for v in datos_todos.values()])
        )
        selecciones = [None] + claves_mes   # None = año completo

        n_est          = len(pares)
        # trazas por selección = n_est × n_bins
        n_per_sel      = n_est * n_bins
        n_total_trazas = len(selecciones) * n_per_sel

        # ── Subplots ─────────────────────────────────────────
        nombres_est = [datos_todos[k]["est"].nombre_estacion for k, _ in pares]
        if n_est == 2:
            fig = make_subplots(
                rows=1, cols=2,
                specs=[[{"type": "polar"}, {"type": "polar"}]],
                subplot_titles=nombres_est,
                horizontal_spacing=0.06,
            )
            polar_ids = ["polar", "polar2"]
        else:
            fig = make_subplots(
                rows=1, cols=1,
                specs=[[{"type": "polar"}]],
                subplot_titles=nombres_est,
            )
            polar_ids = ["polar"]

        zero_bin = {r: 0 for r in self._RUMBOS_16}

        # ── Agregar trazas ───────────────────────────────────
        # Orden: sel0-est0-bin0, sel0-est0-bin1, ..., sel0-est1-bin0, ...
        #        sel1-est0-bin0, ...
        for k, sel in enumerate(selecciones):
            etiq          = ("Año completo" if sel is None
                             else f"{MESES_CORTOS[sel[1]]} {sel[0]}")
            visible_ahora = (k == 0)

            for j, (clave_est, _) in enumerate(pares):
                d      = datos_todos[clave_est]
                est    = d["est"]
                colores = d["colores"]

                # Datos del bin para esta selección
                mes_data = (d["total"] if sel is None
                            else d["por_mes"].get(sel, {b: dict(zero_bin) for b in bin_labels}))

                # Total global para normalizar
                total_cnt = sum(
                    cnt
                    for bdata in (mes_data.values() if isinstance(next(iter(mes_data.values()), None), dict)
                                  else [mes_data])
                    for cnt in (bdata.values() if isinstance(bdata, dict) else [bdata])
                )

                for b_idx, bin_lbl in enumerate(bin_labels):
                    if isinstance(next(iter(mes_data.values())), dict):
                        freq_bin = mes_data.get(bin_lbl, zero_bin)
                    else:
                        freq_bin = zero_bin

                    r_pct = [
                        freq_bin.get(r, 0) / total_cnt * 100 if total_cnt > 0 else 0
                        for r in self._RUMBOS_16
                    ]

                    hover_col = self._HOVER_COLOR_EST.get(clave_est, colores[-1])
                    fig.add_trace(
                        go.Barpolar(
                            r         = r_pct,
                            theta     = self._RUMBOS_16,
                            name      = bin_lbl,
                            visible   = visible_ahora,
                            opacity   = 0.90,
                            marker    = dict(
                                color     = colores[b_idx],
                                line      = dict(color=COLOR_FONDO, width=0.5),
                            ),
                            hoverlabel= dict(
                                bgcolor     = hover_col,
                                bordercolor = hover_col,
                                font        = dict(color='#ffffff', size=11),
                            ),
                            hovertemplate=(
                                "<b>%{theta}</b><br>"
                                f"{bin_lbl}: " + "%{r:.1f}%"
                                f"<extra>{est.nombre_estacion}</extra>"
                            ),
                            subplot   = polar_ids[j],
                            showlegend= (k == 0 and j == 0),
                        ),
                        row=1, col=j + 1,
                    )

        # ── Dropdown ─────────────────────────────────────────
        botones = []
        for k, sel in enumerate(selecciones):
            vis  = [False] * n_total_trazas
            base = k * n_per_sel
            for idx in range(n_per_sel):
                vis[base + idx] = True
            etiq = ("📅 Año completo" if sel is None
                    else f"{MESES_CORTOS[sel[1]]} {sel[0]}")
            botones.append(dict(
                label  = etiq,
                method = "update",
                args   = [
                    {"visible": vis},
                    {"title.text": f"Rosa de Vientos — {etiq.replace('📅 ', '')}"},
                ],
            ))

        # ── Config polar ──────────────────────────────────────
        polar_cfg = dict(
            bgcolor     = COLOR_PANEL,
            barmode     = "stack",
            angularaxis = dict(
                direction = "clockwise",
                rotation  = 90,
                tickfont  = dict(color=COLOR_TEXTO_DIM, size=11),
                gridcolor = COLOR_CUADRICULA,
                linecolor = COLOR_CUADRICULA,
            ),
            radialaxis  = dict(
                tickfont   = dict(color=COLOR_TEXTO_DIM, size=9),
                gridcolor  = COLOR_CUADRICULA,
                ticksuffix = "%",
                angle      = 45,
                showticklabels = True,
            ),
        )

        layout_kw = dict(
            title       = dict(
                text="Rosa de Vientos — Año completo",
                font=dict(family=FUENTE, size=15, color=COLOR_TEXTO),
                x=0.01,
            ),
            polar         = polar_cfg,
            paper_bgcolor = COLOR_FONDO,
            font          = dict(family=FUENTE, color=COLOR_TEXTO),
            showlegend    = True,
            legend        = dict(
                orientation = "h",
                x=0.5, xanchor="center",
                y=-0.06, yanchor="top",
                font=dict(color=COLOR_TEXTO, size=11),
                bgcolor="rgba(0,0,0,0)",
            ),
            updatemenus   = [dict(
                type="dropdown", direction="down", showactive=True,
                x=0.01, xanchor="left", y=1.18, yanchor="top",
                buttons=botones,
                bgcolor=COLOR_PANEL, bordercolor=COLOR_CUADRICULA,
                font=dict(color=COLOR_TEXTO, family=FUENTE, size=12),
                active=0,
            )],
            height = 560,
            margin = dict(l=20, r=20, t=110, b=60),
        )
        if n_est == 2:
            layout_kw["polar2"] = polar_cfg

        fig.update_layout(**layout_kw)

        for ann in fig.layout.annotations:
            ann.update(font=dict(color=COLOR_TEXTO, family=FUENTE, size=13))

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

        def _dec_to_hhmm(h):
            """Convierte horas decimales (5.817) a 'HH:MM' ('05:49')."""
            if h is None:
                return "N/D"
            hh = int(h)
            mm = int(round((h - hh) * 60))
            if mm == 60:
                hh += 1; mm = 0
            return f"{hh:02d}:{mm:02d}"

        for k, sel in enumerate(selecciones):
            visible_ahora = (k == 0)

            if sel is None:
                # ── Año completo: un punto por mes ──────────
                x_lbl      = [f"{MESES_CORTOS[m]} {a}" for a, m in claves_mes]
                aman_vals  = [promedios_mes[c]["amanecer_avg"]  for c in claves_mes]
                atat_vals  = [promedios_mes[c]["atardecer_avg"] for c in claves_mes]
                luna_vals  = [promedios_mes[c]["luna_avg"]      for c in claves_mes]
                mr_str     = [_dec_to_hhmm(promedios_mes[c]['moonrise_avg'])
                              for c in claves_mes]
                ms_str     = [_dec_to_hhmm(promedios_mes[c]['moonset_avg'])
                              for c in claves_mes]
                dur_vals   = [promedios_mes[c]["dur_avg"]       for c in claves_mes]
                hover_am   = [
                    f"<b>🌅 Amanecer</b><br>{x}: {_dec_to_hhmm(a)}<br>"
                    f"Duración luz: {_dec_to_hhmm(dur)}"
                    for x, a, dur in zip(x_lbl, aman_vals, dur_vals)
                ]
                hover_at   = [
                    f"<b>🌇 Atardecer</b><br>{x}: {_dec_to_hhmm(s)}<br>"
                    f"Duración luz: {_dec_to_hhmm(dur)}"
                    for x, s, dur in zip(x_lbl, atat_vals, dur_vals)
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
                aman_strs  = [cache_diario[f]["amanecer_str"]  for f in fechas_ord]
                atat_strs  = [cache_diario[f]["atardecer_str"] for f in fechas_ord]
                dur_strs   = [_dec_to_hhmm(cache_diario[f]["dur_h"]) for f in fechas_ord]
                hover_am   = [
                    f"<b>🌅 Amanecer</b><br>Día {x}: {a}<br>Duración luz: {dur}"
                    for x, a, dur in zip(x_lbl, aman_strs, dur_strs)
                ]
                hover_at   = [
                    f"<b>🌇 Atardecer</b><br>Día {x}: {s}<br>Duración luz: {dur}"
                    for x, s, dur in zip(x_lbl, atat_strs, dur_strs)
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
                customdata   = hover_am,
                hovertemplate= "%{customdata}<extra></extra>",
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
                customdata   = hover_at,
                hovertemplate= "%{customdata}<extra></extra>",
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
                    carpeta_salida: str = ".", prefijo: str = "graf",
                    estacion=None) -> list:
        """
        Genera y guarda el panel (histograma+boxplot) de cada variable en la lista.

        Un archivo HTML por variable, en la carpeta indicada.
        Retorna la lista de rutas generadas.

        Args:
            variables      : Lista de variables a graficar. None = VARIABLES_DASHBOARD.
            modo           : 'comparado' (EEP+UES) o 'individual' (una estación).
            carpeta_salida : Carpeta donde se guardan los HTML.
            prefijo        : Prefijo del nombre de archivo (ej. "graf" → "graf_Temp.html").
            estacion       : Objeto MeteoWeatherLink para modo='individual'.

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
                fig = self.panel_variable_mensual(var, modo=modo, estacion=estacion)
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
    # ──────────────────────────────────────────────────────────────────────────
    # HELPER COMÚN: datos por día sin timestamps (para paneles de navegación)
    # ──────────────────────────────────────────────────────────────────────────

    def _dias_indexados(self, est, col_map: dict, decimales: int = 1) -> tuple[dict, list, int]:
        """
        Devuelve datos agrupados por día sin timestamps explícitos + intervalo real.

        Detecta el intervalo real desde los timestamps para cubrir el caso de CSVs
        interpolados (UES original=15min pero guardado a 5min tras interpolación).

        Args:
            est       : objeto MeteoWeatherLink
            col_map   : {alias: nombre_columna}
            decimales : redondeo de valores

        Returns:
            dias     : {iso_date: {alias: [float, ...]}}
            orden    : lista de iso_dates ordenados
            intervalo: minutos reales entre lecturas
        """
        from collections import Counter

        # Detectar intervalo real muestreando inicio, centro y fin del dataset
        primera_col = next(iter(col_map.values()))
        pares_ts = est.obtener_columna_con_fechas(primera_col)
        intervalo = est.intervalo_minutos
        n = len(pares_ts)
        if n >= 4:
            # Muestrear posiciones distribuidas para evitar sesgo del inicio
            step = max(1, n // 100)
            indices = range(0, n - 1, step)
            diffs = []
            for i in indices:
                secs = (pares_ts[i + 1][0] - pares_ts[i][0]).total_seconds()
                if 1 < secs < 3600:
                    diffs.append(int(secs // 60))
            if diffs:
                intervalo = Counter(diffs).most_common(1)[0][0]

        # Agrupar valores por día (sin timestamps)
        all_por_dia: dict = {}
        for alias, col_name in col_map.items():
            por_dia = est.obtener_columna_por_dia(col_name)
            for fecha_obj, vals in por_dia.items():
                iso = fecha_obj.isoformat()
                clean = [round(v, decimales) for v in vals if v is not None]
                if not clean:
                    continue
                all_por_dia.setdefault(iso, {})[alias] = clean
        orden = sorted(all_por_dia)
        return all_por_dia, orden, intervalo

    # ──────────────────────────────────────────────────────────────────────────
    # PANEL HUMEDAD ESTILO MSN WEATHER
    # ──────────────────────────────────────────────────────────────────────────

    def panel_humedad_panning(self, guardar_en: str = None,
                              solo_estacion: str = None) -> str:
        """
        Panel Humedad + Punto de Rocío estilo MSN Weather.
        Arquitectura optimizada: day-indexed JSON + Plotly.react() por día (~288 pts).

        Args:
            solo_estacion: 'eep' | 'ues' | None (None = ambas estaciones).
        """
        import json

        # ── 1. Recolectar datos día-indexados por estación ─────────────────
        stations = {}
        strip    = {}   # {iso: {eep: {max,min}, ues: {max,min}}}

        for clave, est, color_area, color_line in [
            ("eep", self.eep, "#38b2ff", "#93c5fd"),
            ("ues", self.ues, "#ffaa44", "#fcd34d"),
        ]:
            if solo_estacion and clave != solo_estacion:
                continue
            if est is None:
                continue
            dias, orden, intervalo = self._dias_indexados(
                est, {"hum": "Hum", "dew": "Dew Point"}
            )
            if not dias:
                continue
            stations[clave] = {
                "nombre":     est.nombre_estacion,
                "color_area": color_area,
                "color_line": color_line,
                "interval":   intervalo,
                "dias":       dias,
            }
            for iso, d in dias.items():
                if "hum" not in d or not d["hum"]:
                    continue
                strip.setdefault(iso, {})[clave] = {
                    "max": round(max(d["hum"]), 1),
                    "min": round(min(d["hum"]), 1),
                }

        if not stations:
            return ""

        dias_ord = sorted(set().union(*[set(s["dias"].keys()) for s in stations.values()]))

        data_json     = json.dumps(stations, ensure_ascii=False)
        strip_json    = json.dumps(strip,    ensure_ascii=False)
        dias_ord_json = json.dumps(dias_ord, ensure_ascii=False)

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Humedad & Punto de Rocío</title>
  <script src="https://cdn.plot.ly/plotly-3.6.0.min.js"
          integrity="sha256-QaOVwtVY0T02VaHrr6pnoHLCwayMJp4O5n4YyaE3rJk="
          crossorigin="anonymous"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #0c1528;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      color: #e8f2ff;
      display: flex;
      flex-direction: column;
      height: 100vh;
      overflow: hidden;
    }}

    /* ── Tira de tarjetas diarias ─────────────────────────────────── */
    .day-strip {{
      display: flex;
      gap: 8px;
      padding: 10px 48px;
      overflow-x: auto;
      scrollbar-width: none;
      flex-shrink: 0;
    }}
    .day-strip::-webkit-scrollbar {{ display: none; }}

    .day-card {{
      flex: 0 0 auto;
      min-width: 72px;
      background: rgba(255,255,255,0.05);
      border: 1px solid rgba(255,255,255,0.10);
      border-radius: 14px;
      padding: 10px 8px;
      text-align: center;
      cursor: pointer;
      transition: background 0.18s, border-color 0.18s;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
    }}
    .day-card:hover  {{ background: rgba(255,255,255,0.09); }}
    .day-card.active {{
      background: rgba(56,178,255,0.15);
      border-color: rgba(56,178,255,0.45);
    }}
    .day-card.active .day-pill-fill {{ background: #38b2ff; }}

    .day-num   {{ font-size: 1.25rem; font-weight: 700; line-height: 1; }}
    .day-lbl   {{ font-size: 0.68rem; color: #8aabcc; text-transform: uppercase; letter-spacing: .04em; }}
    .day-max   {{ font-size: 1rem; font-weight: 600; }}
    .day-max span {{ font-size: 0.7rem; font-weight: 400; color: #8aabcc; }}
    .day-min   {{ font-size: 0.75rem; color: #8aabcc; }}
    .day-min span {{ font-size: 0.65rem; }}

    .day-pill {{
      width: 18px;
      height: 52px;
      background: rgba(255,255,255,0.08);
      border-radius: 9px;
      position: relative;
      overflow: hidden;
      margin: 2px 0;
    }}
    .day-pill-fill {{
      position: absolute;
      bottom: 0; left: 0; right: 0;
      background: rgba(56,178,255,0.45);
      border-radius: 9px;
      transition: height 0.3s ease;
    }}

    /* ── Toggle + cabecera del gráfico ───────────────────────────── */
    .chart-header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 4px 52px;
      flex-shrink: 0;
    }}
    .chart-title {{ font-size: 1rem; font-weight: 600; }}
    .toggle-wrap {{
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 0.82rem;
      color: #8aabcc;
    }}
    .toggle-switch {{
      position: relative;
      width: 36px; height: 20px;
    }}
    .toggle-switch input {{ opacity: 0; width: 0; height: 0; }}
    .toggle-slider {{
      position: absolute; inset: 0;
      background: rgba(255,255,255,0.15);
      border-radius: 20px;
      cursor: pointer;
      transition: background 0.2s;
    }}
    .toggle-slider::before {{
      content: "";
      position: absolute;
      width: 14px; height: 14px;
      left: 3px; top: 3px;
      background: #fff;
      border-radius: 50%;
      transition: transform 0.2s;
    }}
    input:checked + .toggle-slider {{ background: #3b82f6; }}
    input:checked + .toggle-slider::before {{ transform: translateX(16px); }}

    /* ── Wrapper del gráfico con botones ◀ ▶ ─────────────────────── */
    .chart-wrapper {{
      position: relative;
      flex: 1;
      min-height: 0;
    }}
    #humedad-chart {{
      width: 100%;
      height: 100%;
    }}
    .pan-btn {{
      position: absolute;
      top: 50%; transform: translateY(-50%);
      z-index: 10;
      background: rgba(14,22,46,0.80);
      border: 1px solid rgba(255,255,255,0.16);
      color: #e8f2ff;
      font-size: 1.2rem;
      width: 28px; height: 70px;
      border-radius: 8px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      backdrop-filter: blur(6px);
      transition: background 0.15s;
      user-select: none;
    }}
    .pan-btn:hover {{ background: rgba(56,100,200,0.85); }}
    .pan-btn.left  {{ left: 6px; }}
    .pan-btn.right {{ right: 6px; }}

    /* ── Leyenda ──────────────────────────────────────────────────── */
    .legend {{
      display: flex; gap: 16px;
      padding: 4px 52px 8px;
      font-size: 0.78rem;
      color: #8aabcc;
      flex-shrink: 0;
    }}
    .leg-item {{ display: flex; align-items: center; gap: 5px; }}
    .leg-dot  {{ width: 10px; height: 10px; border-radius: 50%; }}
    .leg-line {{ width: 18px; height: 2px; border-radius: 1px; }}
    .jump-bar {{ display:flex; align-items:center; gap:10px; padding:3px 48px; flex-shrink:0; font-size:.78rem; color:#8aabcc; }}
    .jump-bar select, .jump-bar input[type="date"] {{ background:rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.15); border-radius:8px; color:#e8f2ff; padding:3px 8px; font-size:.75rem; cursor:pointer; outline:none; }}
    .jump-bar select:focus, .jump-bar input[type="date"]:focus {{ border-color:rgba(56,178,255,.6); }}
  </style>
</head>
<body>

  <!-- Tira de tarjetas diarias -->
  <div class="day-strip" id="day-strip"></div>

  <!-- Salto rápido a mes / fecha -->
  <div class="jump-bar">
    <span>Mes:</span><select id="month-select"></select>
    <span>Fecha:</span><input type="date" id="date-pick">
  </div>

  <!-- Cabecera gráfico + toggle -->
  <div class="chart-header">
    <span class="chart-title">Humedad</span>
    <div class="toggle-wrap">
      <label class="toggle-switch">
        <input type="checkbox" id="toggle-dew" checked>
        <span class="toggle-slider"></span>
      </label>
      <span>Punto de rocío</span>
    </div>
  </div>

  <!-- Gráfico con botones ◀ ▶ -->
  <div class="chart-wrapper">
    <button class="pan-btn left"  onclick="pan(-1)" title="Retroceder">&#9664;</button>
    <div id="humedad-chart"></div>
    <button class="pan-btn right" onclick="pan( 1)" title="Avanzar">&#9654;</button>
  </div>

  <!-- Leyenda -->
  <div class="legend" id="leyenda"></div>

<script>
// ── Datos embebidos desde Python ───────────────────────────────────────
const DATA     = {data_json};
const STRIP    = {strip_json};
const DIAS_ORD = {dias_ord_json};

// ── Variables globales ─────────────────────────────────────────────────
const GD       = document.getElementById('humedad-chart');
let activeDay  = DIAS_ORD[DIAS_ORD.length - 1];
let showDew    = true;
let traceCache = {{}};

// ── Etiqueta de día ────────────────────────────────────────────────────
function dayLabel(iso) {{
  const d = new Date(iso + 'T12:00:00');
  const today = new Date(); today.setHours(0,0,0,0);
  const diff = Math.round((d - today) / 86400000);
  if (diff === 0)  return 'Hoy';
  if (diff === -1) return 'Ayer';
  if (diff === 1)  return 'Mañana';
  return d.toLocaleDateString('es-SV', {{weekday:'short'}});
}}

// ── Renderizar tira de tarjetas ────────────────────────────────────────
function renderStrip() {{
  const strip = document.getElementById('day-strip');
  strip.innerHTML = '';
  DIAS_ORD.forEach(iso => {{
    const st   = STRIP[iso] || {{}};
    const maxV = Math.max(...[st.eep?.max, st.ues?.max].filter(v => v !== undefined));
    const minV = Math.min(...[st.eep?.min, st.ues?.min].filter(v => v !== undefined));
    const fillPct = Math.round(Math.min(maxV || 0, 100));
    const card = document.createElement('div');
    card.className = 'day-card' + (iso === activeDay ? ' active' : '');
    card.dataset.date = iso;
    card.innerHTML = `
      <div class="day-num">${{new Date(iso + 'T12:00:00').getDate()}}</div>
      <div class="day-lbl">${{dayLabel(iso)}}</div>
      <div class="day-max">${{isFinite(maxV) ? Math.round(maxV) : '--'}}<span>%</span></div>
      <div class="day-pill"><div class="day-pill-fill" style="height:${{fillPct}}%"></div></div>
      <div class="day-min">${{isFinite(minV) ? Math.round(minV) : '--'}}<span>%</span></div>
    `;
    card.addEventListener('click', () => selectDay(iso));
    strip.appendChild(card);
  }});
  const active = strip.querySelector('.day-card.active');
  if (active) active.scrollIntoView({{behavior:'smooth', block:'nearest', inline:'center'}});
}}

// ── Construir trazas para un día específico (solo ~288 pts) ───────────
function buildDayTraces(iso) {{
  const traces = [];
  const legendItems = [];
  for (const [clave, d] of Object.entries(DATA)) {{
    const day = d.dias[iso];
    if (!day) continue;
    const humVals = day.hum || [];
    const dewVals = day.dew || [];
    const intvMs  = d.interval * 60000;
    const t0      = new Date(iso + 'T00:00:00').getTime();
    const tsHum   = humVals.map((_, i) => new Date(t0 + i * intvMs).toISOString());
    const tsDew   = dewVals.map((_, i) => new Date(t0 + i * intvMs).toISOString());

    traces.push({{
      x: tsHum, y: humVals,
      name: d.nombre + ' — Hum',
      type: 'scatter', mode: 'lines',
      fill: 'tozeroy',
      fillcolor: d.color_area + '33',
      line: {{ color: d.color_area, width: 2 }},
      yaxis: 'y',
      hoverlabel: {{ bgcolor: d.color_area, bordercolor: d.color_area, font: {{ color: '#fff', size: 12 }} }},
      hovertemplate: '%{{x|%d/%m %H:%M}}<br>Humedad: %{{y:.0f}}%<extra>' + d.nombre + '</extra>',
    }});
    traces.push({{
      x: tsDew, y: dewVals,
      name: d.nombre + ' — Dew',
      type: 'scatter', mode: 'lines',
      line: {{ color: d.color_line, width: 1.5, dash: 'dot' }},
      yaxis: 'y2',
      visible: showDew ? true : 'legendonly',
      hoverlabel: {{ bgcolor: d.color_line, bordercolor: d.color_line, font: {{ color: '#fff', size: 12 }} }},
      hovertemplate: '%{{x|%d/%m %H:%M}}<br>Rocío: %{{y:.1f}}°C<extra>' + d.nombre + '</extra>',
    }});
    legendItems.push(
      `<div class="leg-item"><div class="leg-dot" style="background:${{d.color_area}}"></div>${{d.nombre}} Humedad</div>`,
      `<div class="leg-item"><div class="leg-line" style="background:${{d.color_line}};border-top:2px dashed ${{d.color_line}};height:0"></div>${{d.nombre}} Rocío</div>`
    );
  }}
  document.getElementById('leyenda').innerHTML = legendItems.join('');
  return traces;
}}

// ── Layout de Plotly ───────────────────────────────────────────────────
function buildLayout() {{
  return {{
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor:  'rgba(18,28,56,0.80)',
    font:          {{ color: '#e8f2ff', size: 11 }},
    showlegend:    false,
    margin:        {{ l:46, r:46, t:10, b:36 }},
    hovermode:     'x',
    xaxis: {{
      type:       'date',
      range:      [activeDay + 'T00:00:00', activeDay + 'T23:59:59'],
      gridcolor:  'rgba(255,255,255,0.07)',
      color:      '#8aabcc',
      tickformat: '%H:%M',
    }},
    yaxis: {{
      title:      '%',
      range:      [0, 105],
      gridcolor:  'rgba(255,255,255,0.07)',
      color:      '#8aabcc',
      ticksuffix: '%',
    }},
    yaxis2: {{
      title:      '°C',
      overlaying: 'y',
      side:       'right',
      range:      [5, 40],
      gridcolor:  'rgba(0,0,0,0)',
      color:      '#8aabcc',
      ticksuffix: '°',
      showgrid:   false,
    }},
  }};
}}

// ── Pre-cachear días adyacentes en background ──────────────────────────
function preCache(iso) {{
  const idx = DIAS_ORD.indexOf(iso);
  [-2, -1, 1, 2].forEach(d => {{
    const nIdx = idx + d;
    if (nIdx >= 0 && nIdx < DIAS_ORD.length) {{
      const nIso = DIAS_ORD[nIdx];
      if (!traceCache[nIso]) {{
        setTimeout(() => {{ traceCache[nIso] = buildDayTraces(nIso); }}, 0);
      }}
    }}
  }});
}}

// ── Inicializar gráfico ────────────────────────────────────────────────
function initChart() {{
  Plotly.newPlot(GD, buildDayTraces(activeDay), buildLayout(), {{
    responsive: true, displayModeBar: false,
  }});
  preCache(activeDay);
}}

// ── Salto a mes / fecha ────────────────────────────────────────────────
const MESES=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
function initJumpBar() {{
  const sel=document.getElementById('month-select');
  const dp=document.getElementById('date-pick');
  const months=[...new Set(DIAS_ORD.map(d=>d.substring(0,7)))];
  months.forEach(ym=>{{
    const[y,m]=ym.split('-');
    const o=document.createElement('option');
    o.value=ym; o.textContent=MESES[parseInt(m)-1]+' '+y;
    sel.appendChild(o);
  }});
  sel.value=activeDay.substring(0,7);
  dp.value=activeDay; dp.min=DIAS_ORD[0]; dp.max=DIAS_ORD[DIAS_ORD.length-1];
  sel.addEventListener('change',()=>{{
    const c=DIAS_ORD.filter(d=>d.startsWith(sel.value));
    if(c.length)selectDay(c[c.length-1]);
  }});
  dp.addEventListener('change',()=>{{
    const iso=dp.value; if(!iso)return;
    if(DIAS_ORD.includes(iso)){{selectDay(iso);return;}}
    const idx=DIAS_ORD.findIndex(d=>d>=iso);
    selectDay(idx>=0?DIAS_ORD[idx]:DIAS_ORD[DIAS_ORD.length-1]);
  }});
}}

// ── Seleccionar día ────────────────────────────────────────────────────
function selectDay(iso) {{
  activeDay = iso;
  document.querySelectorAll('.day-card').forEach(c =>
    c.classList.toggle('active', c.dataset.date === iso)
  );
  const active = document.querySelector('.day-card.active');
  if (active) active.scrollIntoView({{behavior:'smooth', block:'nearest', inline:'center'}});
  const sel=document.getElementById('month-select'); if(sel) sel.value=iso.substring(0,7);
  const dp=document.getElementById('date-pick'); if(dp) dp.value=iso;
  Plotly.react(GD, traceCache[iso] || buildDayTraces(iso), buildLayout());
  preCache(iso);
}}

// ── Panning ◀ ▶ (navega al día adyacente) ─────────────────────────────
function pan(dir) {{
  const idx  = DIAS_ORD.indexOf(activeDay);
  const nIdx = Math.max(0, Math.min(DIAS_ORD.length - 1, idx + dir));
  if (nIdx !== idx) selectDay(DIAS_ORD[nIdx]);
}}

// ── Toggle Dew Point ───────────────────────────────────────────────────
document.getElementById('toggle-dew').addEventListener('change', function() {{
  showDew = this.checked;
  traceCache = {{}};
  Plotly.react(GD, buildDayTraces(activeDay), buildLayout());
}});

// ── Inicio ─────────────────────────────────────────────────────────────
renderStrip();
initJumpBar();
initChart();
</script>
</body>
</html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Humedad guardado: {os.path.basename(guardar_en)}")

        return html

    # ──────────────────────────────────────────────────────────────────────────
    # PANEL VIENTO ESTILO MSN WEATHER
    # ──────────────────────────────────────────────────────────────────────────

    def panel_viento_panning(self, guardar_en: str = None,
                             solo_estacion: str = None) -> str:
        """
        Panel Viento estilo MSN: área (Avg Wind Speed) + línea (High Wind Speed).
        Tarjetas diarias. Navegación por día con Plotly.react() — sin lag.

        Args:
            solo_estacion: 'eep' | 'ues' | None (None = ambas estaciones).
        """
        import json

        COLORES = {"eep": ("#38b2ff", "#93c5fd"), "ues": ("#ffaa44", "#fcd34d")}
        stations: dict = {}
        strip:    dict = {}

        for clave, est in [("eep", self.eep), ("ues", self.ues)]:
            if solo_estacion and clave != solo_estacion:
                continue
            if est is None:
                continue
            dias, _, intervalo = self._dias_indexados(est, {"avg": "Avg Wind Speed", "high": "High Wind Speed"})
            if not dias:
                continue
            stations[clave] = {"nombre": est.nombre_estacion,
                               "interval": intervalo, "dias": dias}
            for iso, d in dias.items():
                high = d.get("high", [])
                avg  = d.get("avg",  [])
                strip.setdefault(iso, {})[clave] = {
                    "max": round(max(high), 1) if high else (round(max(avg), 1) if avg else 0),
                    "avg": round(sum(avg) / len(avg), 1) if avg else 0,
                }

        if not stations:
            return ""

        dias_ord   = sorted(strip)
        dia_activo = dias_ord[-1]

        data_json     = json.dumps({k: {"interval": v["interval"], "dias": v["dias"]}
                                    for k, v in stations.items()}, ensure_ascii=False)
        strip_json    = json.dumps(strip, ensure_ascii=False)
        dias_ord_json = json.dumps(dias_ord, ensure_ascii=False)
        names_json    = json.dumps({k: v["nombre"] for k, v in stations.items()}, ensure_ascii=False)
        colors_json   = json.dumps({k: {"area": COLORES[k][0], "line": COLORES[k][1]}
                                    for k in stations}, ensure_ascii=False)
        claves_json   = json.dumps(list(stations.keys()), ensure_ascii=False)

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Viento</title>
  <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{background:#0c1528;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#e8f2ff;display:flex;flex-direction:column;height:100vh;overflow:hidden}}
    .day-strip{{display:flex;gap:8px;padding:10px 48px;overflow-x:auto;scrollbar-width:none;flex-shrink:0}}
    .day-strip::-webkit-scrollbar{{display:none}}
    .day-card{{flex:0 0 auto;min-width:72px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);border-radius:14px;padding:10px 8px;text-align:center;cursor:pointer;transition:background .18s,border-color .18s;display:flex;flex-direction:column;align-items:center;gap:4px}}
    .day-card:hover{{background:rgba(255,255,255,.09)}}
    .day-card.active{{background:rgba(56,178,255,.15);border-color:rgba(56,178,255,.45)}}
    .day-num{{font-size:1.25rem;font-weight:700;line-height:1}}
    .day-lbl{{font-size:.68rem;color:#8aabcc;text-transform:uppercase;letter-spacing:.04em}}
    .day-max{{font-size:1rem;font-weight:600}}.day-max span{{font-size:.7rem;font-weight:400;color:#8aabcc}}
    .day-min{{font-size:.75rem;color:#8aabcc}}.day-min span{{font-size:.65rem}}
    .day-pill{{width:18px;height:52px;background:rgba(255,255,255,.08);border-radius:9px;position:relative;overflow:hidden;margin:2px 0}}
    .day-pill-fill{{position:absolute;bottom:0;left:0;right:0;background:rgba(56,178,255,.45);border-radius:9px;transition:height .3s ease}}
    .day-card.active .day-pill-fill{{background:#38b2ff}}
    .chart-header{{display:flex;align-items:center;justify-content:space-between;padding:4px 52px;flex-shrink:0}}
    .chart-title{{font-size:1rem;font-weight:600}}
    .toggle-wrap{{display:flex;align-items:center;gap:8px;font-size:.82rem;color:#8aabcc}}
    .toggle-switch{{position:relative;width:36px;height:20px}}
    .toggle-switch input{{opacity:0;width:0;height:0}}
    .toggle-slider{{position:absolute;inset:0;background:rgba(255,255,255,.15);border-radius:20px;cursor:pointer;transition:background .2s}}
    .toggle-slider::before{{content:"";position:absolute;width:14px;height:14px;left:3px;top:3px;background:#fff;border-radius:50%;transition:transform .2s}}
    input:checked+.toggle-slider{{background:#3b82f6}}
    input:checked+.toggle-slider::before{{transform:translateX(16px)}}
    .chart-wrapper{{position:relative;flex:1;min-height:0}}
    #viento-chart{{width:100%;height:100%}}
    .pan-btn{{position:absolute;top:50%;transform:translateY(-50%);z-index:10;background:rgba(14,22,46,.80);border:1px solid rgba(255,255,255,.16);color:#e8f2ff;font-size:1.2rem;width:28px;height:70px;border-radius:8px;cursor:pointer;display:flex;align-items:center;justify-content:center;backdrop-filter:blur(6px);transition:background .15s;user-select:none}}
    .pan-btn:hover{{background:rgba(56,100,200,.85)}}
    .pan-btn.left{{left:6px}}.pan-btn.right{{right:6px}}
    .legend{{display:flex;gap:16px;padding:4px 52px 8px;font-size:.78rem;color:#8aabcc;flex-shrink:0}}
    .leg-item{{display:flex;align-items:center;gap:5px}}
    .leg-dot{{width:10px;height:10px;border-radius:50%}}
    .jump-bar{{display:flex;align-items:center;gap:10px;padding:3px 48px;flex-shrink:0;font-size:.78rem;color:#8aabcc}}
    .jump-bar select,.jump-bar input[type="date"]{{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.15);border-radius:8px;color:#e8f2ff;padding:3px 8px;font-size:.75rem;cursor:pointer;outline:none}}
    .jump-bar select:focus,.jump-bar input[type="date"]:focus{{border-color:rgba(56,178,255,.6)}}
  </style>
</head>
<body>
  <div class="day-strip" id="day-strip"></div>
  <div class="jump-bar">
    <span>Mes:</span><select id="month-select"></select>
    <span>Fecha:</span><input type="date" id="date-pick">
  </div>
  <div class="chart-header">
    <span class="chart-title">Viento</span>
    <div class="toggle-wrap">
      <label class="toggle-switch">
        <input type="checkbox" id="toggle-rafaga" checked>
        <span class="toggle-slider"></span>
      </label>
      <span>Ráfaga máxima</span>
    </div>
  </div>
  <div class="chart-wrapper">
    <button class="pan-btn left"  onclick="pan(-1)">&#9664;</button>
    <div id="viento-chart"></div>
    <button class="pan-btn right" onclick="pan( 1)">&#9654;</button>
  </div>
  <div class="legend" id="leyenda"></div>

<script>
/* ── Datos indexados por día — sin timestamps explícitos ──────────────────
   timestamps[i] = t0 + i × interval_ms  (reconstruidos en JS, no en JSON) */
const DATA={data_json}, STRIP={strip_json}, DIAS_ORD={dias_ord_json};
const NAMES={names_json}, COLORS={colors_json}, CLAVES={claves_json};
const GD=document.getElementById('viento-chart');
let activeDay='{dia_activo}', showRaf=true;
const traceCache={{}};

const globalMax=Math.max(...Object.values(STRIP).flatMap(d=>Object.values(d).map(s=>s.max||0)));

function dayLabel(iso){{
  const d=new Date(iso+'T12:00:00'),t=new Date();t.setHours(0,0,0,0);
  const df=Math.round((d-t)/86400000);
  if(df===0)return'Hoy';if(df===-1)return'Ayer';
  return d.toLocaleDateString('es-SV',{{weekday:'short'}});
}}

function renderStrip(){{
  const el=document.getElementById('day-strip');el.innerHTML='';
  DIAS_ORD.forEach(iso=>{{
    const s=STRIP[iso]||{{}};
    const maxV=Math.max(...Object.values(s).map(e=>e.max||0).filter(Number.isFinite));
    const avgV=Math.max(...Object.values(s).map(e=>e.avg||0).filter(Number.isFinite));
    const pct=globalMax>0?Math.round((maxV/globalMax)*100):0;
    const c=document.createElement('div');
    c.className='day-card'+(iso===activeDay?' active':'');
    c.dataset.date=iso;
    const d=new Date(iso+'T12:00:00');
    c.innerHTML=`<div class="day-num">${{d.getDate()}}</div>
      <div class="day-lbl">${{dayLabel(iso)}}</div>
      <div class="day-max">${{Number.isFinite(maxV)?Math.round(maxV):'--'}}<span> km/h</span></div>
      <div class="day-pill"><div class="day-pill-fill" style="height:${{pct}}%"></div></div>
      <div class="day-min"><span>avg </span>${{Number.isFinite(avgV)?avgV.toFixed(1):'--'}}</div>`;
    c.addEventListener('click',()=>selectDay(iso));
    el.appendChild(c);
  }});
  const ac=el.querySelector('.day-card.active');
  if(ac)ac.scrollIntoView({{behavior:'auto',block:'nearest',inline:'center'}});
}}

function buildDayTraces(iso){{
  const traces=[],leg=[];
  CLAVES.forEach(k=>{{
    const st=DATA[k];if(!st)return;
    const d=st.dias[iso];if(!d)return;
    const intvMs=st.interval*60000;
    const t0=new Date(iso+'T00:00:00').getTime();
    const xA=(d.avg||[]).map((_,i)=>new Date(t0+i*intvMs));
    const xH=(d.high||[]).map((_,i)=>new Date(t0+i*intvMs));
    const c=COLORS[k],nm=NAMES[k];
    traces.push({{x:xA,y:d.avg||[],name:nm+' Promedio',type:'scatter',mode:'lines',
      fill:'tozeroy',fillcolor:c.area+'33',line:{{color:c.area,width:2}},
      hoverlabel:{{bgcolor:c.area,bordercolor:c.area,font:{{color:'#fff',size:12}}}},
      hovertemplate:'%{{x|%H:%M}}: %{{y:.1f}} km/h<extra>'+nm+'</extra>'}});
    traces.push({{x:xH,y:d.high||[],name:nm+' Ráfaga',type:'scatter',mode:'lines',
      line:{{color:c.line,width:1.5,dash:'dot'}},visible:showRaf?true:'legendonly',
      hoverlabel:{{bgcolor:c.line,bordercolor:c.line,font:{{color:'#fff',size:12}}}},
      hovertemplate:'%{{x|%H:%M}}: %{{y:.1f}} km/h<extra>'+nm+' Ráfaga</extra>'}});
    leg.push(`<div class="leg-item"><div class="leg-dot" style="background:${{c.area}}"></div>${{nm}} Promedio</div>`);
    leg.push(`<div class="leg-item"><div class="leg-dot" style="background:${{c.line}}"></div>${{nm}} Ráfaga</div>`);
  }});
  document.getElementById('leyenda').innerHTML=leg.join('');
  return traces;
}}

function buildLayout(){{
  return{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(18,28,56,.80)',
    font:{{color:'#e8f2ff',size:11}},showlegend:false,margin:{{l:46,r:20,t:10,b:36}},
    hovermode:'x',
    xaxis:{{type:'date',tickformat:'%H:%M',gridcolor:'rgba(255,255,255,.07)',color:'#8aabcc'}},
    yaxis:{{title:'km/h',gridcolor:'rgba(255,255,255,.07)',color:'#8aabcc',rangemode:'tozero'}}}};
}}

function preCache(iso){{
  const idx=DIAS_ORD.indexOf(iso);
  [-2,-1,1,2].forEach(offset=>{{
    const adj=DIAS_ORD[idx+offset];
    if(adj&&!traceCache[adj])setTimeout(()=>{{traceCache[adj]=buildDayTraces(adj);}},0);
  }});
}}

const MESES=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
function initJumpBar(){{
  const sel=document.getElementById('month-select');
  const dp=document.getElementById('date-pick');
  const months=[...new Set(DIAS_ORD.map(d=>d.substring(0,7)))];
  months.forEach(ym=>{{
    const[y,m]=ym.split('-');
    const o=document.createElement('option');
    o.value=ym;o.textContent=MESES[parseInt(m)-1]+' '+y;sel.appendChild(o);
  }});
  sel.value=activeDay.substring(0,7);
  dp.value=activeDay;dp.min=DIAS_ORD[0];dp.max=DIAS_ORD[DIAS_ORD.length-1];
  sel.addEventListener('change',()=>{{
    const c=DIAS_ORD.filter(d=>d.startsWith(sel.value));
    if(c.length)selectDay(c[c.length-1]);
  }});
  dp.addEventListener('change',()=>{{
    const iso=dp.value;if(!iso)return;
    if(DIAS_ORD.includes(iso)){{selectDay(iso);return;}}
    const idx=DIAS_ORD.findIndex(d=>d>=iso);
    selectDay(idx>=0?DIAS_ORD[idx]:DIAS_ORD[DIAS_ORD.length-1]);
  }});
}}

function selectDay(iso){{
  activeDay=iso;
  document.querySelectorAll('.day-card').forEach(c=>c.classList.toggle('active',c.dataset.date===iso));
  const ac=document.querySelector('.day-card[data-date="'+iso+'"]');
  if(ac)ac.scrollIntoView({{behavior:'smooth',block:'nearest',inline:'center'}});
  const sel=document.getElementById('month-select');if(sel)sel.value=iso.substring(0,7);
  const dp=document.getElementById('date-pick');if(dp)dp.value=iso;
  if(!traceCache[iso])traceCache[iso]=buildDayTraces(iso);
  Plotly.react(GD,traceCache[iso],buildLayout(),{{responsive:true,displayModeBar:false}});
  preCache(iso);
}}

function pan(dir){{
  const idx=DIAS_ORD.indexOf(activeDay);
  const ni=Math.max(0,Math.min(DIAS_ORD.length-1,idx+dir));
  if(ni!==idx)selectDay(DIAS_ORD[ni]);
}}

document.getElementById('toggle-rafaga').addEventListener('change',function(){{
  showRaf=this.checked;
  Object.keys(traceCache).forEach(k=>delete traceCache[k]);
  Plotly.react(GD,buildDayTraces(activeDay),buildLayout(),{{responsive:true,displayModeBar:false}});
}});

renderStrip();initJumpBar();selectDay(activeDay);
</script>
</body></html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Viento guardado: {os.path.basename(guardar_en)}")
        return html

    # ──────────────────────────────────────────────────────────────────────────
    # PANEL LLUVIA ESTILO MSN WEATHER
    # ──────────────────────────────────────────────────────────────────────────

    def panel_lluvia_panning(self, guardar_en: str = None,
                             solo_estacion: str = None) -> str:
        """
        Panel Lluvia estilo MSN: barras por intervalo + acumulado diario.
        Arquitectura optimizada: day-indexed JSON + Plotly.react() por día (~288 pts).

        Args:
            solo_estacion: 'eep' | 'ues' | None (None = ambas estaciones).
        """
        import json

        # ── 1. Recolectar datos día-indexados por estación ─────────────────
        stations = {}
        strip    = {}   # {iso: {eep: {total}, ues: {total}}}

        for clave, est, c_bar, c_cum in [
            ("eep", self.eep, "#38b2ff", "#93c5fd"),
            ("ues", self.ues, "#ffaa44", "#fcd34d"),
        ]:
            if solo_estacion and clave != solo_estacion:
                continue
            if est is None:
                continue
            dias, orden, intervalo = self._dias_indexados(
                est, {"rain": "Rain"}, decimales=2
            )
            if not dias:
                continue
            stations[clave] = {
                "nombre":    est.nombre_estacion,
                "color_bar": c_bar,
                "color_cum": c_cum,
                "interval":  intervalo,
                "dias":      dias,
            }
            for iso, d in dias.items():
                if "rain" not in d:
                    continue
                total = round(sum(max(0.0, v) for v in d["rain"]), 1)
                strip.setdefault(iso, {})[clave] = {"total": total}

        if not stations:
            return ""

        dias_ord = sorted(set().union(*[set(s["dias"].keys()) for s in stations.values()]))

        global_max = max(
            (st[k]["total"] for st in strip.values() for k in st),
            default=1
        )

        data_json     = json.dumps(stations, ensure_ascii=False)
        strip_json    = json.dumps(strip,    ensure_ascii=False)
        dias_ord_json = json.dumps(dias_ord, ensure_ascii=False)
        gmt_str       = str(global_max)

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Lluvia</title>
  <script src="https://cdn.plot.ly/plotly-3.6.0.min.js"
          integrity="sha256-QaOVwtVY0T02VaHrr6pnoHLCwayMJp4O5n4YyaE3rJk="
          crossorigin="anonymous"></script>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{background:#0c1528;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#e8f2ff;display:flex;flex-direction:column;height:100vh;overflow:hidden}}
    .day-strip{{display:flex;gap:8px;padding:10px 48px;overflow-x:auto;scrollbar-width:none;flex-shrink:0}}
    .day-strip::-webkit-scrollbar{{display:none}}
    .day-card{{flex:0 0 auto;min-width:72px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);border-radius:14px;padding:10px 8px;text-align:center;cursor:pointer;transition:background .18s,border-color .18s;display:flex;flex-direction:column;align-items:center;gap:4px}}
    .day-card:hover{{background:rgba(255,255,255,.09)}}
    .day-card.active{{background:rgba(56,178,255,.15);border-color:rgba(56,178,255,.45)}}
    .day-card.active .day-pill-fill{{background:#38b2ff}}
    .day-num{{font-size:1.25rem;font-weight:700;line-height:1}}
    .day-lbl{{font-size:.68rem;color:#8aabcc;text-transform:uppercase;letter-spacing:.04em}}
    .day-total{{font-size:1rem;font-weight:600}}.day-total span{{font-size:.7rem;font-weight:400;color:#8aabcc}}
    .day-pill{{width:18px;height:52px;background:rgba(255,255,255,.08);border-radius:9px;position:relative;overflow:hidden;margin:2px 0}}
    .day-pill-fill{{position:absolute;bottom:0;left:0;right:0;background:rgba(56,178,255,.45);border-radius:9px;transition:height .3s ease}}
    .chart-header{{display:flex;align-items:center;justify-content:space-between;padding:4px 52px;flex-shrink:0}}
    .chart-title{{font-size:1rem;font-weight:600}}
    .toggle-wrap{{display:flex;align-items:center;gap:8px;font-size:.82rem;color:#8aabcc}}
    .toggle-switch{{position:relative;width:36px;height:20px}}
    .toggle-switch input{{opacity:0;width:0;height:0}}
    .toggle-slider{{position:absolute;inset:0;background:rgba(255,255,255,.15);border-radius:20px;cursor:pointer;transition:background .2s}}
    .toggle-slider::before{{content:"";position:absolute;width:14px;height:14px;left:3px;top:3px;background:#fff;border-radius:50%;transition:transform .2s}}
    input:checked+.toggle-slider{{background:#3b82f6}}
    input:checked+.toggle-slider::before{{transform:translateX(16px)}}
    .chart-wrapper{{position:relative;flex:1;min-height:0}}
    #lluvia-chart{{width:100%;height:100%}}
    .pan-btn{{position:absolute;top:50%;transform:translateY(-50%);z-index:10;background:rgba(14,22,46,.80);border:1px solid rgba(255,255,255,.16);color:#e8f2ff;font-size:1.2rem;width:28px;height:70px;border-radius:8px;cursor:pointer;display:flex;align-items:center;justify-content:center;backdrop-filter:blur(6px);transition:background .15s;user-select:none}}
    .pan-btn:hover{{background:rgba(56,100,200,.85)}}
    .pan-btn.left{{left:6px}}.pan-btn.right{{right:6px}}
    .legend{{display:flex;gap:16px;padding:4px 52px 8px;font-size:.78rem;color:#8aabcc;flex-shrink:0}}
    .leg-item{{display:flex;align-items:center;gap:5px}}
    .leg-dot{{width:10px;height:10px;border-radius:50%}}
    .jump-bar{{display:flex;align-items:center;gap:10px;padding:3px 48px;flex-shrink:0;font-size:.78rem;color:#8aabcc}}
    .jump-bar select,.jump-bar input[type="date"]{{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.15);border-radius:8px;color:#e8f2ff;padding:3px 8px;font-size:.75rem;cursor:pointer;outline:none}}
    .jump-bar select:focus,.jump-bar input[type="date"]:focus{{border-color:rgba(56,178,255,.6)}}
  </style>
</head>
<body>
  <div class="day-strip" id="day-strip"></div>
  <div class="jump-bar">
    <span>Mes:</span><select id="month-select"></select>
    <span>Fecha:</span><input type="date" id="date-pick">
  </div>
  <div class="chart-header">
    <span class="chart-title">Lluvia</span>
    <div class="toggle-wrap">
      <label class="toggle-switch">
        <input type="checkbox" id="toggle-cum" checked>
        <span class="toggle-slider"></span>
      </label>
      <span>Acumulado del día</span>
    </div>
  </div>
  <div class="chart-wrapper">
    <button class="pan-btn left"  onclick="pan(-1)">&#9664;</button>
    <div id="lluvia-chart"></div>
    <button class="pan-btn right" onclick="pan( 1)">&#9654;</button>
  </div>
  <div class="legend" id="leyenda"></div>

<script>
const DATA={data_json}, STRIP={strip_json}, DIAS_ORD={dias_ord_json};
const GD=document.getElementById('lluvia-chart');
const GLOBAL_MAX={gmt_str};
let activeDay=DIAS_ORD[DIAS_ORD.length-1], showCum=true;
let traceCache={{}};

function dayLabel(iso){{
  const d=new Date(iso+'T12:00:00'),t=new Date();t.setHours(0,0,0,0);
  const diff=Math.round((d-t)/86400000);
  if(diff===0)return'Hoy';if(diff===-1)return'Ayer';if(diff===1)return'Mañana';
  return d.toLocaleDateString('es-SV',{{weekday:'short'}});
}}

function renderStrip(){{
  const strip=document.getElementById('day-strip');strip.innerHTML='';
  DIAS_ORD.forEach(iso=>{{
    const st=STRIP[iso]||{{}};
    const total=Math.max(...Object.values(st).map(e=>e.total||0).filter(isFinite),0);
    const fillPct=GLOBAL_MAX>0?Math.min(100,Math.round((total/GLOBAL_MAX)*100)):0;
    const card=document.createElement('div');
    card.className='day-card'+(iso===activeDay?' active':'');
    card.dataset.date=iso;
    card.innerHTML=`<div class="day-num">${{new Date(iso+'T12:00:00').getDate()}}</div>
      <div class="day-lbl">${{dayLabel(iso)}}</div>
      <div class="day-total">${{total.toFixed(1)}}<span> mm</span></div>
      <div class="day-pill"><div class="day-pill-fill" style="height:${{fillPct}}%"></div></div>
      <div class="day-total" style="font-size:.72rem;color:#8aabcc">acum.</div>`;
    card.addEventListener('click',()=>selectDay(iso));
    strip.appendChild(card);
  }});
  const ac=strip.querySelector('.day-card.active');
  if(ac)ac.scrollIntoView({{behavior:'smooth',block:'nearest',inline:'center'}});
}}

function buildDayTraces(iso){{
  const traces=[],leg=[];
  for(const[clave,d]of Object.entries(DATA)){{
    const day=d.dias[iso];
    if(!day)continue;
    const rainVals=day.rain||[];
    const intvMs=d.interval*60000;
    const t0=new Date(iso+'T00:00:00').getTime();
    const ts=rainVals.map((_,i)=>new Date(t0+i*intvMs).toISOString());
    let acc=0;
    const cumVals=rainVals.map(v=>{{acc+=Math.max(0,v);return Math.round(acc*100)/100;}});
    traces.push({{x:ts,y:rainVals.map(v=>Math.max(0,v)),name:d.nombre+' Lluvia',type:'bar',
      marker:{{color:d.color_bar+'99'}},
      hoverlabel:{{bgcolor:d.color_bar,bordercolor:d.color_bar,font:{{color:'#fff',size:12}}}},
      hovertemplate:'%{{x|%H:%M}}<br>Lluvia: %{{y:.2f}} mm<extra>'+d.nombre+'</extra>'}});
    traces.push({{x:ts,y:cumVals,name:d.nombre+' Acum.',type:'scatter',mode:'lines',
      line:{{color:d.color_cum,width:2}},yaxis:'y2',
      visible:showCum?true:'legendonly',
      hoverlabel:{{bgcolor:d.color_cum,bordercolor:d.color_cum,font:{{color:'#fff',size:12}}}},
      hovertemplate:'%{{x|%H:%M}}<br>Acumulado: %{{y:.1f}} mm<extra>'+d.nombre+'</extra>'}});
    leg.push(`<div class="leg-item"><div class="leg-dot" style="background:${{d.color_bar}}"></div>${{d.nombre}} Lluvia</div>`);
    leg.push(`<div class="leg-item"><div class="leg-dot" style="background:${{d.color_cum}}"></div>${{d.nombre}} Acum.</div>`);
  }}
  document.getElementById('leyenda').innerHTML=leg.join('');
  return traces;
}}

function buildLayout(){{
  return{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(18,28,56,.80)',
    font:{{color:'#e8f2ff',size:11}},showlegend:false,margin:{{l:46,r:46,t:10,b:36}},
    hovermode:'x',barmode:'group',
    xaxis:{{type:'date',range:[activeDay+'T00:00:00',activeDay+'T23:59:59'],gridcolor:'rgba(255,255,255,.07)',color:'#8aabcc',tickformat:'%H:%M'}},
    yaxis:{{title:'mm',gridcolor:'rgba(255,255,255,.07)',color:'#8aabcc',rangemode:'tozero'}},
    yaxis2:{{title:'mm acum.',overlaying:'y',side:'right',color:'#8aabcc',showgrid:false,rangemode:'tozero'}}}};
}}

function preCache(iso){{
  const idx=DIAS_ORD.indexOf(iso);
  [-2,-1,1,2].forEach(d=>{{
    const nIdx=idx+d;
    if(nIdx>=0&&nIdx<DIAS_ORD.length){{
      const nIso=DIAS_ORD[nIdx];
      if(!traceCache[nIso])setTimeout(()=>{{traceCache[nIso]=buildDayTraces(nIso);}},0);
    }}
  }});
}}

function initChart(){{
  Plotly.newPlot(GD,buildDayTraces(activeDay),buildLayout(),{{responsive:true,displayModeBar:false}});
  preCache(activeDay);
}}

const MESES=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
function initJumpBar(){{
  const sel=document.getElementById('month-select');
  const dp=document.getElementById('date-pick');
  const months=[...new Set(DIAS_ORD.map(d=>d.substring(0,7)))];
  months.forEach(ym=>{{
    const[y,m]=ym.split('-');
    const o=document.createElement('option');
    o.value=ym;o.textContent=MESES[parseInt(m)-1]+' '+y;sel.appendChild(o);
  }});
  sel.value=activeDay.substring(0,7);
  dp.value=activeDay;dp.min=DIAS_ORD[0];dp.max=DIAS_ORD[DIAS_ORD.length-1];
  sel.addEventListener('change',()=>{{
    const c=DIAS_ORD.filter(d=>d.startsWith(sel.value));
    if(c.length)selectDay(c[c.length-1]);
  }});
  dp.addEventListener('change',()=>{{
    const iso=dp.value;if(!iso)return;
    if(DIAS_ORD.includes(iso)){{selectDay(iso);return;}}
    const idx=DIAS_ORD.findIndex(d=>d>=iso);
    selectDay(idx>=0?DIAS_ORD[idx]:DIAS_ORD[DIAS_ORD.length-1]);
  }});
}}

function selectDay(iso){{
  activeDay=iso;
  document.querySelectorAll('.day-card').forEach(c=>c.classList.toggle('active',c.dataset.date===iso));
  const ac=document.querySelector('.day-card.active');
  if(ac)ac.scrollIntoView({{behavior:'smooth',block:'nearest',inline:'center'}});
  const sel=document.getElementById('month-select');if(sel)sel.value=iso.substring(0,7);
  const dp=document.getElementById('date-pick');if(dp)dp.value=iso;
  Plotly.react(GD,traceCache[iso]||buildDayTraces(iso),buildLayout());
  preCache(iso);
}}

function pan(dir){{
  const idx=DIAS_ORD.indexOf(activeDay);
  const nIdx=Math.max(0,Math.min(DIAS_ORD.length-1,idx+dir));
  if(nIdx!==idx)selectDay(DIAS_ORD[nIdx]);
}}

document.getElementById('toggle-cum').addEventListener('change',function(){{
  showCum=this.checked;
  traceCache={{}};
  Plotly.react(GD,buildDayTraces(activeDay),buildLayout());
}});

renderStrip();initJumpBar();initChart();
</script>
</body></html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Lluvia guardado: {os.path.basename(guardar_en)}")
        return html

    # ──────────────────────────────────────────────────────────────────────────
    # PANEL NUBOSIDAD ESTILO MSN WEATHER
    # ──────────────────────────────────────────────────────────────────────────

    def panel_nubosidad_panning(self, guardar_en: str = None,
                                solo_estacion: str = None) -> str:
        """
        Panel Nubosidad derivado de Radiación Solar.
        Arquitectura optimizada: day-indexed JSON + Plotly.react() por día (~288 pts).
        Cloud index = max(0, 1 - solar_rad / ref_horaria_P95) × 100; null en horas nocturnas.

        Args:
            solo_estacion: 'eep' | 'ues' | None (None = ambas estaciones).
        """
        import json
        from collections import defaultdict, Counter

        stations = {}
        strip    = {}   # {iso: {clave: {avg}}}

        for clave, est, c_area in [
            ("eep", self.eep, "#38b2ff"),
            ("ues", self.ues, "#ffaa44"),
        ]:
            if solo_estacion and clave != solo_estacion:
                continue
            if est is None:
                continue
            pares_rad = est.obtener_columna_con_fechas("Solar Rad")
            if not pares_rad:
                continue

            # Detectar intervalo (distributed sampling, igual que _dias_indexados)
            n = len(pares_rad)
            intervalo = est.intervalo_minutos
            if n >= 4:
                step = max(1, n // 100)
                diffs = []
                for i in range(0, n - 1, step):
                    secs = (pares_rad[i+1][0] - pares_rad[i][0]).total_seconds()
                    if 1 < secs < 3600:
                        diffs.append(int(secs // 60))
                if diffs:
                    intervalo = Counter(diffs).most_common(1)[0][0]

            # Percentil 95 de solar_rad por hora → referencia cielo despejado
            por_hora = defaultdict(list)
            for ts, v in pares_rad:
                por_hora[ts.hour].append(v)
            ref_horaria = {}
            for h, vals in por_hora.items():
                if len(vals) >= 5:
                    sv = sorted(vals)
                    ref_horaria[h] = sv[min(len(sv)-1, int(len(sv)*0.95))]
                else:
                    ref_horaria[h] = 0.0

            # Construir estructura día-indexada con cloud (null en noche) y solar
            dias = {}
            for ts, rad in pares_rad:
                iso = ts.date().isoformat()
                ref = ref_horaria.get(ts.hour, 0.0)
                if ref >= 50.0:
                    cidx = round(max(0.0, 100.0 * (1.0 - rad / ref)), 1)
                else:
                    cidx = None   # hora nocturna → null en JSON
                dias.setdefault(iso, {"cloud": [], "solar": []})
                dias[iso]["cloud"].append(cidx)
                dias[iso]["solar"].append(round(rad, 1))

            if not dias:
                continue

            stations[clave] = {
                "nombre":     est.nombre_estacion,
                "color_area": c_area,
                "color_line": "#fbbf24",
                "interval":   intervalo,
                "dias":       dias,
            }
            for iso, d in dias.items():
                valid = [v for v in d["cloud"] if v is not None]
                if not valid:
                    continue
                strip.setdefault(iso, {})[clave] = {
                    "avg": round(sum(valid) / len(valid), 1),
                }

        if not stations:
            return ""

        dias_ord = sorted(set().union(*[set(s["dias"].keys()) for s in stations.values()]))

        data_json     = json.dumps(stations, ensure_ascii=False)
        strip_json    = json.dumps(strip,    ensure_ascii=False)
        dias_ord_json = json.dumps(dias_ord, ensure_ascii=False)

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Nubosidad</title>
  <script src="https://cdn.plot.ly/plotly-3.6.0.min.js"
          integrity="sha256-QaOVwtVY0T02VaHrr6pnoHLCwayMJp4O5n4YyaE3rJk="
          crossorigin="anonymous"></script>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{background:#0c1528;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#e8f2ff;display:flex;flex-direction:column;height:100vh;overflow:hidden}}
    .day-strip{{display:flex;gap:8px;padding:10px 48px;overflow-x:auto;scrollbar-width:none;flex-shrink:0}}
    .day-strip::-webkit-scrollbar{{display:none}}
    .day-card{{flex:0 0 auto;min-width:72px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);border-radius:14px;padding:10px 8px;text-align:center;cursor:pointer;transition:background .18s,border-color .18s;display:flex;flex-direction:column;align-items:center;gap:4px}}
    .day-card:hover{{background:rgba(255,255,255,.09)}}
    .day-card.active{{background:rgba(56,178,255,.15);border-color:rgba(56,178,255,.45)}}
    .day-card.active .day-pill-fill{{background:#38b2ff}}
    .day-num{{font-size:1.25rem;font-weight:700;line-height:1}}
    .day-lbl{{font-size:.68rem;color:#8aabcc;text-transform:uppercase;letter-spacing:.04em}}
    .day-val{{font-size:1rem;font-weight:600}}.day-val span{{font-size:.7rem;font-weight:400;color:#8aabcc}}
    .day-sub{{font-size:.72rem;color:#8aabcc}}
    .day-pill{{width:18px;height:52px;background:rgba(255,255,255,.08);border-radius:9px;position:relative;overflow:hidden;margin:2px 0}}
    .day-pill-fill{{position:absolute;bottom:0;left:0;right:0;background:rgba(56,178,255,.45);border-radius:9px;transition:height .3s ease}}
    .chart-header{{display:flex;align-items:center;justify-content:space-between;padding:4px 52px;flex-shrink:0}}
    .chart-title{{font-size:1rem;font-weight:600}}
    .toggle-wrap{{display:flex;align-items:center;gap:8px;font-size:.82rem;color:#8aabcc}}
    .toggle-switch{{position:relative;width:36px;height:20px}}
    .toggle-switch input{{opacity:0;width:0;height:0}}
    .toggle-slider{{position:absolute;inset:0;background:rgba(255,255,255,.15);border-radius:20px;cursor:pointer;transition:background .2s}}
    .toggle-slider::before{{content:"";position:absolute;width:14px;height:14px;left:3px;top:3px;background:#fff;border-radius:50%;transition:transform .2s}}
    input:checked+.toggle-slider{{background:#3b82f6}}
    input:checked+.toggle-slider::before{{transform:translateX(16px)}}
    .chart-wrapper{{position:relative;flex:1;min-height:0}}
    #nub-chart{{width:100%;height:100%}}
    .pan-btn{{position:absolute;top:50%;transform:translateY(-50%);z-index:10;background:rgba(14,22,46,.80);border:1px solid rgba(255,255,255,.16);color:#e8f2ff;font-size:1.2rem;width:28px;height:70px;border-radius:8px;cursor:pointer;display:flex;align-items:center;justify-content:center;backdrop-filter:blur(6px);transition:background .15s;user-select:none}}
    .pan-btn:hover{{background:rgba(56,100,200,.85)}}
    .pan-btn.left{{left:6px}}.pan-btn.right{{right:6px}}
    .legend{{display:flex;gap:16px;padding:4px 52px 8px;font-size:.78rem;color:#8aabcc;flex-shrink:0}}
    .leg-item{{display:flex;align-items:center;gap:5px}}
    .leg-dot{{width:10px;height:10px;border-radius:50%}}
    .note{{padding:2px 52px 4px;font-size:.7rem;color:#5a7a99}}
    .jump-bar{{display:flex;align-items:center;gap:10px;padding:3px 48px;flex-shrink:0;font-size:.78rem;color:#8aabcc}}
    .jump-bar select,.jump-bar input[type="date"]{{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.15);border-radius:8px;color:#e8f2ff;padding:3px 8px;font-size:.75rem;cursor:pointer;outline:none}}
    .jump-bar select:focus,.jump-bar input[type="date"]:focus{{border-color:rgba(56,178,255,.6)}}
  </style>
</head>
<body>
  <div class="day-strip" id="day-strip"></div>
  <div class="jump-bar">
    <span>Mes:</span><select id="month-select"></select>
    <span>Fecha:</span><input type="date" id="date-pick">
  </div>
  <div class="chart-header">
    <span class="chart-title">Nubosidad</span>
    <div class="toggle-wrap">
      <label class="toggle-switch">
        <input type="checkbox" id="toggle-solar" checked>
        <span class="toggle-slider"></span>
      </label>
      <span>Radiación solar</span>
    </div>
  </div>
  <div class="chart-wrapper">
    <button class="pan-btn left"  onclick="pan(-1)">&#9664;</button>
    <div id="nub-chart"></div>
    <button class="pan-btn right" onclick="pan( 1)">&#9654;</button>
  </div>
  <div class="legend" id="leyenda"></div>
  <div class="note">Nubosidad estimada: índice = 1 − (Solar Rad / ref. horaria P95). Null en horas nocturnas.</div>

<script>
const DATA={data_json}, STRIP={strip_json}, DIAS_ORD={dias_ord_json};
const GD=document.getElementById('nub-chart');
let activeDay=DIAS_ORD[DIAS_ORD.length-1], showSolar=true;
let traceCache={{}};

function dayLabel(iso){{
  const d=new Date(iso+'T12:00:00'),t=new Date();t.setHours(0,0,0,0);
  const diff=Math.round((d-t)/86400000);
  if(diff===0)return'Hoy';if(diff===-1)return'Ayer';if(diff===1)return'Mañana';
  return d.toLocaleDateString('es-SV',{{weekday:'short'}});
}}

function renderStrip(){{
  const strip=document.getElementById('day-strip');strip.innerHTML='';
  DIAS_ORD.forEach(iso=>{{
    const st=STRIP[iso]||{{}};
    const avg=Math.max(...Object.values(st).map(e=>e.avg||0).filter(isFinite),0);
    const fillPct=Math.min(100,Math.round(avg));
    const card=document.createElement('div');
    card.className='day-card'+(iso===activeDay?' active':'');
    card.dataset.date=iso;
    card.innerHTML=`<div class="day-num">${{new Date(iso+'T12:00:00').getDate()}}</div>
      <div class="day-lbl">${{dayLabel(iso)}}</div>
      <div class="day-val">${{Math.round(avg)}}<span>%</span></div>
      <div class="day-pill"><div class="day-pill-fill" style="height:${{fillPct}}%"></div></div>
      <div class="day-sub">nub. prom.</div>`;
    card.addEventListener('click',()=>selectDay(iso));
    strip.appendChild(card);
  }});
  const ac=strip.querySelector('.day-card.active');
  if(ac)ac.scrollIntoView({{behavior:'smooth',block:'nearest',inline:'center'}});
}}

function buildDayTraces(iso){{
  const traces=[],leg=[];
  for(const[clave,d]of Object.entries(DATA)){{
    const day=d.dias[iso];
    if(!day)continue;
    const cloudVals=day.cloud||[];
    const solarVals=day.solar||[];
    const intvMs=d.interval*60000;
    const t0=new Date(iso+'T00:00:00').getTime();
    const ts=cloudVals.map((_,i)=>new Date(t0+i*intvMs).toISOString());
    traces.push({{x:ts,y:cloudVals,name:d.nombre+' Nub',type:'scatter',mode:'lines',
      fill:'tozeroy',fillcolor:d.color_area+'33',line:{{color:d.color_area,width:2}},
      connectgaps:false,
      hoverlabel:{{bgcolor:d.color_area,bordercolor:d.color_area,font:{{color:'#fff',size:12}}}},
      hovertemplate:'%{{x|%H:%M}}<br>Nubosidad: %{{y:.0f}}%<extra>'+d.nombre+'</extra>'}});
    traces.push({{x:ts,y:solarVals,name:d.nombre+' Solar',type:'scatter',mode:'lines',
      line:{{color:d.color_line,width:1.5}},yaxis:'y2',
      visible:showSolar?true:'legendonly',
      hoverlabel:{{bgcolor:d.color_line,bordercolor:d.color_line,font:{{color:'#fff',size:12}}}},
      hovertemplate:'%{{x|%H:%M}}<br>Solar Rad: %{{y:.0f}} W/m²<extra>'+d.nombre+'</extra>'}});
    leg.push(`<div class="leg-item"><div class="leg-dot" style="background:${{d.color_area}}"></div>${{d.nombre}} Nubosidad</div>`);
    leg.push(`<div class="leg-item"><div class="leg-dot" style="background:${{d.color_line}}"></div>Radiación solar</div>`);
  }}
  document.getElementById('leyenda').innerHTML=leg.join('');
  return traces;
}}

function buildLayout(){{
  return{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(18,28,56,.80)',
    font:{{color:'#e8f2ff',size:11}},showlegend:false,margin:{{l:46,r:56,t:10,b:36}},
    hovermode:'x',
    xaxis:{{type:'date',range:[activeDay+'T00:00:00',activeDay+'T23:59:59'],gridcolor:'rgba(255,255,255,.07)',color:'#8aabcc',tickformat:'%H:%M'}},
    yaxis:{{title:'Nubosidad %',range:[0,105],gridcolor:'rgba(255,255,255,.07)',color:'#8aabcc',ticksuffix:'%'}},
    yaxis2:{{title:'W/m²',overlaying:'y',side:'right',color:'#8aabcc',showgrid:false,rangemode:'tozero'}}}};
}}

function preCache(iso){{
  const idx=DIAS_ORD.indexOf(iso);
  [-2,-1,1,2].forEach(d=>{{
    const nIdx=idx+d;
    if(nIdx>=0&&nIdx<DIAS_ORD.length){{
      const nIso=DIAS_ORD[nIdx];
      if(!traceCache[nIso])setTimeout(()=>{{traceCache[nIso]=buildDayTraces(nIso);}},0);
    }}
  }});
}}

function initChart(){{
  Plotly.newPlot(GD,buildDayTraces(activeDay),buildLayout(),{{responsive:true,displayModeBar:false}});
  preCache(activeDay);
}}

const MESES=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
function initJumpBar(){{
  const sel=document.getElementById('month-select');
  const dp=document.getElementById('date-pick');
  const months=[...new Set(DIAS_ORD.map(d=>d.substring(0,7)))];
  months.forEach(ym=>{{
    const[y,m]=ym.split('-');
    const o=document.createElement('option');
    o.value=ym;o.textContent=MESES[parseInt(m)-1]+' '+y;sel.appendChild(o);
  }});
  sel.value=activeDay.substring(0,7);
  dp.value=activeDay;dp.min=DIAS_ORD[0];dp.max=DIAS_ORD[DIAS_ORD.length-1];
  sel.addEventListener('change',()=>{{
    const c=DIAS_ORD.filter(d=>d.startsWith(sel.value));
    if(c.length)selectDay(c[c.length-1]);
  }});
  dp.addEventListener('change',()=>{{
    const iso=dp.value;if(!iso)return;
    if(DIAS_ORD.includes(iso)){{selectDay(iso);return;}}
    const idx=DIAS_ORD.findIndex(d=>d>=iso);
    selectDay(idx>=0?DIAS_ORD[idx]:DIAS_ORD[DIAS_ORD.length-1]);
  }});
}}

function selectDay(iso){{
  activeDay=iso;
  document.querySelectorAll('.day-card').forEach(c=>c.classList.toggle('active',c.dataset.date===iso));
  const ac=document.querySelector('.day-card.active');
  if(ac)ac.scrollIntoView({{behavior:'smooth',block:'nearest',inline:'center'}});
  const sel=document.getElementById('month-select');if(sel)sel.value=iso.substring(0,7);
  const dp=document.getElementById('date-pick');if(dp)dp.value=iso;
  Plotly.react(GD,traceCache[iso]||buildDayTraces(iso),buildLayout());
  preCache(iso);
}}

function pan(dir){{
  const idx=DIAS_ORD.indexOf(activeDay);
  const nIdx=Math.max(0,Math.min(DIAS_ORD.length-1,idx+dir));
  if(nIdx!==idx)selectDay(DIAS_ORD[nIdx]);
}}

document.getElementById('toggle-solar').addEventListener('change',function(){{
  showSolar=this.checked;
  traceCache={{}};
  Plotly.react(GD,buildDayTraces(activeDay),buildLayout());
}});

renderStrip();initJumpBar();initChart();
</script>
</body></html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Nubosidad guardado: {os.path.basename(guardar_en)}")
        return html

    # ──────────────────────────────────────────────────────────────────────────
    # ENERGÍA SOLAR
    # ──────────────────────────────────────────────────────────────────────────

    def panel_energia_solar(self, guardar_en: str = None,
                            solo_estacion: str = None) -> str:
        """
        Panel Energía Solar — 3 vistas en pestañas:
          1. Curva diaria promedio: irradiancia (W/m²) por hora del día, facetada por mes.
          2. Serie temporal: energía diaria acumulada (Wh/m²/día).
          3. Boxplot mensual: distribución estadística de energía diaria por mes.

        Args:
            solo_estacion: 'eep' | 'ues' | None (ambas).
        """
        import json
        from collections import defaultdict

        MESES_ES = ["Ene","Feb","Mar","Abr","May","Jun",
                    "Jul","Ago","Sep","Oct","Nov","Dic"]

        estaciones_cfg = [
            ("eep", self.eep, COLOR_EEP, "#38b2ff"),
            ("ues", self.ues, COLOR_UES, "#ffaa44"),
        ]

        # Fechas con sensor averiado (apagón piranómetro EEP, confirmado en CSV limpio).
        # Se excluyen de todos los cálculos y se insertan como null en la serie temporal
        # para que Plotly muestre un gap en lugar de cero o valor interpolado erróneo.
        FECHAS_SIN_DATOS_EEP = frozenset({
            "2025-10-02","2025-10-03","2025-10-04",
            "2025-10-05","2025-10-06","2025-10-07","2025-10-08",
        })

        # ── Recopilar datos por estación ──────────────────────────────────────
        data = {}   # {clave: {nombre, color, curva_mes, serie_diaria, boxplot_mes}}

        for clave, est, color_main, color_area in estaciones_cfg:
            if solo_estacion and clave != solo_estacion:
                continue
            if est is None:
                continue

            pares_rad = est.obtener_columna_con_fechas("Solar Rad")
            pares_ene = est.obtener_columna_con_fechas("Solar Energy")
            if not pares_rad:
                continue

            fechas_excluir = FECHAS_SIN_DATOS_EEP if clave == "eep" else frozenset()

            # 1. Curva diaria promedio: {mes: {hora: [valores W/m²]}}
            por_mes_hora = defaultdict(lambda: defaultdict(list))
            for ts, v in pares_rad:
                if ts.date().isoformat() in fechas_excluir:
                    continue
                por_mes_hora[ts.month][ts.hour].append(v)

            curva_mes = {}  # {mes: {hora: avg}}
            for mes, horas in por_mes_hora.items():
                curva_mes[mes] = {
                    h: round(sum(vs)/len(vs), 1)
                    for h, vs in horas.items() if vs
                }

            # 2. Serie temporal de energía diaria
            por_dia = defaultdict(float)
            for ts, v in (pares_ene or []):
                if ts.date().isoformat() in fechas_excluir:
                    continue
                por_dia[ts.date().isoformat()] += v

            serie_diaria = {d: round(v, 1) for d, v in sorted(por_dia.items())}

            # Insertar None para días sin datos: Plotly renderiza gap, no cero
            for fecha_mala in sorted(fechas_excluir):
                serie_diaria[fecha_mala] = None
            serie_diaria = dict(sorted(serie_diaria.items()))

            # 3. Boxplot mensual: {mes: [valores diarios]} — saltar nulls
            boxplot_mes = defaultdict(list)
            for iso, v in serie_diaria.items():
                if v is None:
                    continue
                mes = int(iso[5:7])
                boxplot_mes[mes].append(v)

            data[clave] = {
                "nombre":    est.nombre_estacion,
                "color":     color_main,
                "color_area": color_area,
                "curva_mes":  {str(k): v for k, v in curva_mes.items()},
                "serie":      serie_diaria,
                "boxplot":    {str(k): v for k, v in sorted(boxplot_mes.items())},
            }

        if not data:
            return ""

        data_json = json.dumps(data, ensure_ascii=False)
        meses_json = json.dumps(MESES_ES, ensure_ascii=False)

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Energía Solar</title>
  <script src="https://cdn.plot.ly/plotly-3.6.0.min.js"
          integrity="sha256-QaOVwtVY0T02VaHrr6pnoHLCwayMJp4O5n4YyaE3rJk="
          crossorigin="anonymous"></script>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{background:#0c1528;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
          color:#e8f2ff;display:flex;flex-direction:column;height:100vh;overflow:hidden}}
    .top-bar{{display:flex;align-items:center;gap:0;padding:10px 16px 0;flex-shrink:0;border-bottom:1px solid rgba(255,255,255,.08)}}
    .tab{{padding:8px 20px;font-size:.82rem;font-weight:600;cursor:pointer;border-radius:8px 8px 0 0;
          color:#8aabcc;border:1px solid transparent;border-bottom:none;transition:background .15s,color .15s;user-select:none}}
    .tab:hover{{background:rgba(255,255,255,.06);color:#c8dff2}}
    .tab.active{{background:#0c1528;border-color:rgba(255,255,255,.15);color:#e8f2ff;
                 margin-bottom:-1px;border-bottom:1px solid #0c1528}}
    .subtitle{{margin-left:auto;font-size:.74rem;color:#5a7a99;padding-right:8px}}
    .chart-wrap{{flex:1;min-height:0;position:relative}}
    #sol-chart{{width:100%;height:100%}}
    .controls{{display:flex;align-items:center;gap:14px;padding:7px 16px;flex-shrink:0;
               border-top:1px solid rgba(255,255,255,.06);font-size:.78rem;color:#8aabcc}}
    .ctrl-group{{display:flex;align-items:center;gap:6px}}
    select{{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.15);border-radius:7px;
            color:#e8f2ff;padding:3px 8px;font-size:.75rem;cursor:pointer;outline:none}}
    select:focus{{border-color:rgba(56,178,255,.5)}}
    .legend-row{{display:flex;gap:16px;padding:4px 16px 6px;flex-shrink:0;font-size:.76rem;color:#8aabcc}}
    .leg-item{{display:flex;align-items:center;gap:5px}}
    .leg-dot{{width:10px;height:10px;border-radius:50%}}
  </style>
</head>
<body>

<div class="top-bar">
  <div class="tab active" id="tab-curva"   onclick="switchTab('curva')">☀ Curva Diaria Prom.</div>
  <div class="tab"        id="tab-serie"   onclick="switchTab('serie')">⚡ Energía Diaria</div>
  <div class="tab"        id="tab-boxplot" onclick="switchTab('boxplot')">📊 Distribución Mensual</div>
  <span class="subtitle" id="subtitulo">Irradiancia promedio por hora del día · W/m²</span>
</div>

<div class="controls">
  <div class="ctrl-group" id="ctrl-mes" style="display:flex">
    <span>Mes:</span>
    <select id="sel-mes">
      <option value="0">Todos los meses</option>
    </select>
  </div>
  <div class="ctrl-group" id="ctrl-año" style="display:none">
    <span>Año:</span>
    <select id="sel-año"><option value="0">Todos</option></select>
  </div>
</div>

<div class="legend-row" id="legend-row"></div>
<div class="chart-wrap"><div id="sol-chart"></div></div>

<script>
const DATA   = {data_json};
const MESES  = {meses_json};
const CLAVES = Object.keys(DATA);

let activeTab = 'curva';

// ── Colores de meses (12) ─────────────────────────────────────────────────
const MES_COLORS = [
  '#4dc9ff','#38e3c0','#a3e635','#fbbf24','#fb923c','#f87171',
  '#e879f9','#818cf8','#60a5fa','#34d399','#facc15','#f472b6'
];

// ── Construir selects ─────────────────────────────────────────────────────
function buildControls() {{
  const selMes = document.getElementById('sel-mes');
  MESES.forEach((m,i) => {{
    const o = document.createElement('option');
    o.value = i+1; o.textContent = m;
    selMes.appendChild(o);
  }});
  selMes.addEventListener('change', render);

  const selAño = document.getElementById('sel-año');
  const años = new Set();
  CLAVES.forEach(c => Object.keys(DATA[c].serie).forEach(d => años.add(d.slice(0,4))));
  [...años].sort().forEach(y => {{
    const o = document.createElement('option'); o.value = y; o.textContent = y;
    selAño.appendChild(o);
  }});
  selAño.addEventListener('change', render);
}}

// ── Leyenda ───────────────────────────────────────────────────────────────
function buildLegend() {{
  const row = document.getElementById('legend-row');
  row.innerHTML = '';
  CLAVES.forEach(c => {{
    const item = document.createElement('div'); item.className = 'leg-item';
    item.innerHTML = `<div class="leg-dot" style="background:${{DATA[c].color}}"></div>${{DATA[c].nombre}}`;
    row.appendChild(item);
  }});
}}

// ── Pestaña activa ────────────────────────────────────────────────────────
function switchTab(tab) {{
  activeTab = tab;
  ['curva','serie','boxplot'].forEach(t => {{
    document.getElementById('tab-'+t).classList.toggle('active', t===tab);
  }});
  const subtitles = {{
    curva:   'Irradiancia promedio por hora del día · W/m²',
    serie:   'Energía diaria acumulada · Wh/m²',
    boxplot: 'Distribución estadística de energía diaria por mes · Wh/m²',
  }};
  document.getElementById('subtitulo').textContent = subtitles[tab];
  // Mostrar/ocultar controles según pestaña
  document.getElementById('ctrl-mes').style.display  = tab==='curva'   ? 'flex' : 'none';
  document.getElementById('ctrl-año').style.display  = tab==='serie'   ? 'flex' : 'none';
  render();
}}

// ── Render principal ──────────────────────────────────────────────────────
function render() {{
  if (activeTab === 'curva')   renderCurva();
  else if (activeTab === 'serie')   renderSerie();
  else if (activeTab === 'boxplot') renderBoxplot();
}}

const LAYOUT_BASE = {{
  paper_bgcolor:'#0c1528', plot_bgcolor:'#0e1b38',
  font:{{family:"-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif", color:'#e8f2ff', size:11}},
  margin:{{t:30, r:24, b:48, l:60}},
  hovermode:'x unified',
  xaxis:{{gridcolor:'rgba(255,255,255,.07)', zerolinecolor:'rgba(255,255,255,.15)'}},
  yaxis:{{gridcolor:'rgba(255,255,255,.07)', zerolinecolor:'rgba(255,255,255,.15)'}},
  legend:{{bgcolor:'rgba(14,22,46,.7)', bordercolor:'rgba(255,255,255,.15)',
           borderwidth:1, font:{{size:10}}}},
}};

// ── Vista 1: Curva diaria promedio ────────────────────────────────────────
function renderCurva() {{
  const mesSel = parseInt(document.getElementById('sel-mes').value);
  const traces = [];

  CLAVES.forEach(c => {{
    const d = DATA[c];
    const meses = mesSel === 0
      ? Object.keys(d.curva_mes).map(Number).sort((a,b)=>a-b)
      : [mesSel];

    meses.forEach(m => {{
      const cm = d.curva_mes[String(m)];
      if (!cm) return;
      const horas = [...Array(24).keys()];
      const vals  = horas.map(h => cm[h] ?? 0);
      const isSingle = CLAVES.length === 1;
      traces.push({{
        x: horas, y: vals,
        type:'scatter', mode:'lines',
        name: isSingle ? MESES[m-1] : `${{MESES[m-1]}} · ${{d.nombre}}`,
        line: {{color: isSingle ? MES_COLORS[m-1] : d.color, width:2,
               dash: c==='ues' ? 'dot' : 'solid'}},
        hovertemplate: '<b>%{{x}}h</b>: %{{y:.0f}} W/m²<extra></extra>',
        hoverlabel: {{bgcolor: isSingle ? MES_COLORS[m-1] : d.color,
                     bordercolor: isSingle ? MES_COLORS[m-1] : d.color,
                     font:{{color:'#fff',size:11}}}},
      }});
    }});
  }});

  const layout = Object.assign({{}}, LAYOUT_BASE, {{
    title: {{text:'Irradiancia solar promedio por hora del día', font:{{size:13}}, x:.02}},
    xaxis: Object.assign({{}}, LAYOUT_BASE.xaxis, {{
      title:'Hora del día', tickvals:[...Array(24).keys()],
      ticktext:[...Array(24).keys()].map(h=>h+'h'),
    }}),
    yaxis: Object.assign({{}}, LAYOUT_BASE.yaxis, {{title:'W/m²'}}),
  }});

  Plotly.react('sol-chart', traces, layout, {{responsive:true, displaylogo:false}});
}}

// ── Vista 2: Serie temporal energía diaria ────────────────────────────────
function renderSerie() {{
  const añoSel = document.getElementById('sel-año').value;
  const traces = [];

  CLAVES.forEach(c => {{
    const d = DATA[c];
    let fechas = Object.keys(d.serie);
    let vals   = fechas.map(f => d.serie[f]);

    if (añoSel !== '0') {{
      const idx = fechas.reduce((acc,f,i) => (f.startsWith(añoSel) ? [...acc,i] : acc), []);
      fechas = idx.map(i=>fechas[i]);
      vals   = idx.map(i=>vals[i]);
    }}

    // Media móvil 7 días — ventana centrada, ignora nulls (días sin datos)
    const ma7 = vals.map((_,i) => {{
      const sl = vals.slice(Math.max(0,i-3), i+4).filter(v => v !== null && v !== undefined);
      if (sl.length === 0) return null;
      return Math.round(sl.reduce((a,b)=>a+b,0)/sl.length);
    }});

    traces.push({{
      x:fechas, y:vals, type:'scatter', mode:'markers',
      name:d.nombre+' (diario)',
      marker:{{color:d.color_area, size:3, opacity:.6}},
      hovertemplate:'%{{x}}: <b>%{{y:.0f}}</b> Wh/m²<extra>${{d.nombre}}</extra>',
      hoverlabel:{{bgcolor:d.color,bordercolor:d.color,font:{{color:'#fff',size:11}}}},
    }});
    traces.push({{
      x:fechas, y:ma7, type:'scatter', mode:'lines',
      name:d.nombre+' (MM7d)',
      line:{{color:d.color, width:2}},
      hovertemplate:'MM7d %{{x}}: <b>%{{y:.0f}}</b> Wh/m²<extra>${{d.nombre}}</extra>',
      hoverlabel:{{bgcolor:d.color,bordercolor:d.color,font:{{color:'#fff',size:11}}}},
    }});
  }});

  const layout = Object.assign({{}}, LAYOUT_BASE, {{
    title:{{text:'Energía solar diaria acumulada (con media móvil 7 días)',font:{{size:13}},x:.02}},
    xaxis:Object.assign({{}},LAYOUT_BASE.xaxis,{{title:'Fecha', type:'date'}}),
    yaxis:Object.assign({{}},LAYOUT_BASE.yaxis,{{title:'Wh/m²/día'}}),
    hovermode:'x unified',
  }});

  Plotly.react('sol-chart', traces, layout, {{responsive:true, displaylogo:false}});
}}

// ── Vista 3: Boxplot mensual ──────────────────────────────────────────────
function renderBoxplot() {{
  const traces = [];

  CLAVES.forEach(c => {{
    const d = DATA[c];
    Object.keys(d.boxplot).sort((a,b)=>+a-+b).forEach(m => {{
      traces.push({{
        y: d.boxplot[m],
        type:'box', name:`${{MESES[+m-1]}}`,
        marker:{{color:d.color}},
        line:{{color:d.color}},
        fillcolor: d.color+'33',
        boxmean:'sd',
        legendgroup: c,
        legendgrouptitle:{{text:d.nombre}},
        hovertemplate:'<b>%{{y:.0f}}</b> Wh/m²<extra>${{d.nombre}} · ${{MESES[+m-1]}}</extra>',
        hoverlabel:{{bgcolor:d.color,bordercolor:d.color,font:{{color:'#fff',size:11}}}},
      }});
    }});
  }});

  const layout = Object.assign({{}}, LAYOUT_BASE, {{
    title:{{text:'Distribución de energía solar diaria por mes (con media ± desv. estándar)',
           font:{{size:13}},x:.02}},
    xaxis:Object.assign({{}},LAYOUT_BASE.xaxis,{{title:'Mes'}}),
    yaxis:Object.assign({{}},LAYOUT_BASE.yaxis,{{title:'Wh/m²/día'}}),
    boxmode:'group',
    hovermode:'closest',
  }});

  Plotly.react('sol-chart', traces, layout, {{responsive:true, displaylogo:false}});
}}

buildControls();
buildLegend();
render();
</script>
</body></html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Energía Solar guardado: {os.path.basename(guardar_en)}")
        return html

    # ──────────────────────────────────────────────────────────────────────────
    # SERIES TEMPORALES CON PANNING (◀ ▶)
    # ──────────────────────────────────────────────────────────────────────────

    def panel_serie_temporal_panning(
        self,
        variable: str,
        ventana_horas: float = 24.0,
        guardar_en: str = None,
        solo_estacion: str = None,
    ) -> str:
        """
        Genera un HTML de serie temporal con botones ◀ ▶ para navegar en el
        tiempo sin recargar datos (Plotly.relayout sobre el eje X).

        Args:
            variable      : Clave de la variable (ej. "Temp", "Avg Wind Speed").
            ventana_horas : Horas de datos que muestra la ventana inicial.
            guardar_en    : Ruta del archivo .html de salida. Si es None no guarda.

        Returns:
            String con el HTML completo.
        """
        from datetime import timedelta

        info     = VARIABLES_INFO.get(variable, {"unidad": "", "etiqueta": variable})
        unidad   = info["unidad"]
        etiqueta = info["etiqueta"]
        div_id   = "serie_" + variable.lower().replace(" ", "_")

        fig = go.Figure()
        ts_min_global = None
        ts_max_global = None

        colores = {"eep": "#38b2ff", "ues": "#ffaa44"}

        for clave, estacion in [("eep", self.eep), ("ues", self.ues)]:
            if solo_estacion and clave != solo_estacion:
                continue
            if estacion is None:
                continue
            pares = estacion.obtener_columna_con_fechas(variable)
            if not pares:
                continue
            ts_list, val_list = zip(*pares)
            fig.add_trace(go.Scatter(
                x    = list(ts_list),
                y    = list(val_list),
                name = estacion.nombre_estacion,
                mode = "lines",
                line = dict(color=colores[clave], width=1.5),
                hovertemplate = (
                    f"%{{x|%d/%m %H:%M}}<br>"
                    f"{etiqueta}: %{{y:.2f}} {unidad}"
                    f"<extra>{estacion.nombre_estacion}</extra>"
                ),
            ))
            t_min = min(ts_list)
            t_max = max(ts_list)
            ts_min_global = t_min if ts_min_global is None else min(ts_min_global, t_min)
            ts_max_global = t_max if ts_max_global is None else max(ts_max_global, t_max)

        if ts_max_global is None:
            print(f"⚠️  Sin datos para '{variable}'")
            return ""

        # Ventana inicial: últimas ventana_horas desde el dato más reciente
        t_fin = ts_max_global
        t_ini = t_fin - timedelta(hours=ventana_horas)

        fig.update_layout(
            xaxis=dict(
                type  = "date",
                range = [t_ini.isoformat(), t_fin.isoformat()],
                gridcolor = "rgba(255,255,255,0.08)",
                color     = "#8aabcc",
            ),
            yaxis=dict(
                title     = f"{etiqueta} ({unidad})" if unidad else etiqueta,
                gridcolor = "rgba(255,255,255,0.08)",
                color     = "#8aabcc",
            ),
            paper_bgcolor = "rgba(0,0,0,0)",
            plot_bgcolor  = "rgba(18,28,56,0.80)",
            font          = dict(color="#e8f2ff", size=12),
            legend        = dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#e8f2ff")),
            margin        = dict(l=55, r=20, t=20, b=40),
            hovermode     = "x",
        )

        # Generar solo el <div> + <script> sin Plotly embebido
        div_str     = fig.to_html(include_plotlyjs=False, full_html=False, div_id=div_id)
        ts_min_iso  = ts_min_global.isoformat()
        ts_max_iso  = ts_max_global.isoformat()

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{etiqueta}</title>
  <script src="https://cdn.plot.ly/plotly-3.6.0.min.js"
          integrity="sha256-QaOVwtVY0T02VaHrr6pnoHLCwayMJp4O5n4YyaE3rJk="
          crossorigin="anonymous"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: #0c1528; overflow: hidden; }}
    .chart-wrapper {{
      position: relative;
      width: 100%;
      height: 100vh;
    }}
    .pan-btn {{
      position: absolute;
      top: 50%;
      transform: translateY(-50%);
      z-index: 10;
      background: rgba(50, 80, 150, 0.85);
      border: 1px solid rgba(255,255,255,0.18);
      color: #e8f2ff;
      font-size: 1.3rem;
      width: 2.2rem;
      height: 5rem;
      border-radius: 8px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      backdrop-filter: blur(8px);
      transition: background 0.18s, transform 0.1s;
      user-select: none;
    }}
    .pan-btn:hover  {{ background: rgba(80,120,210,0.95); }}
    .pan-btn:active {{ transform: translateY(-50%) scale(0.94); }}
    .pan-btn.left   {{ left: 4px; }}
    .pan-btn.right  {{ right: 4px; }}
  </style>
</head>
<body>
  <div class="chart-wrapper"
       data-min="{ts_min_iso}"
       data-max="{ts_max_iso}">

    <button class="pan-btn left"
            onclick="desplazarGrafico('{div_id}', -1)"
            title="Retroceder">&#9664;</button>

    {div_str}

    <button class="pan-btn right"
            onclick="desplazarGrafico('{div_id}', 1)"
            title="Avanzar">&#9654;</button>
  </div>

  <script>
  function desplazarGrafico(idGrafico, direccion) {{
    var gd      = document.getElementById(idGrafico);
    var wrapper = gd.closest('[data-min]');
    var hardMin = wrapper ? new Date(wrapper.dataset.min).getTime() : null;
    var hardMax = wrapper ? new Date(wrapper.dataset.max).getTime() : null;

    var rango    = gd.layout.xaxis.range;
    var ini      = new Date(rango[0]).getTime();
    var fin      = new Date(rango[1]).getTime();
    var amplitud = fin - ini;
    var delta    = amplitud * 0.75 * direccion;

    var nuevoIni = ini + delta;
    var nuevoFin = fin + delta;

    if (hardMin !== null && nuevoIni < hardMin) {{
      nuevoIni = hardMin;
      nuevoFin = hardMin + amplitud;
    }}
    if (hardMax !== null && nuevoFin > hardMax) {{
      nuevoFin = hardMax;
      nuevoIni = hardMax - amplitud;
    }}

    Plotly.relayout(gd, {{
      'xaxis.range': [
        new Date(nuevoIni).toISOString().replace('T', ' ').substring(0, 19),
        new Date(nuevoFin).toISOString().replace('T', ' ').substring(0, 19)
      ]
    }});
  }}
  </script>
</body>
</html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Serie guardada: {os.path.basename(guardar_en)}")

        return html

    # ──────────────────────────────────────────────────────────────────────────
    # PANEL TENDENCIAS ESTILO MSN WEATHER TRENDS
    # ──────────────────────────────────────────────────────────────────────────

    def panel_trends_msn(self, guardar_en: str = None,
                          solo_estacion: str = None) -> str:
        """
        Panel Tendencias estilo MSN Weather Trends:
        - Tabs: Temperatura | Precipitación | Humedad | Viento
        - Gráfico de área anual con máximos/mínimos diarios y promedio móvil 30d
        - Línea vertical "Hoy"
        - Tarjetas inferiores: Información climática + Resumen diario (últimos 12 meses)

        Args:
            solo_estacion: 'eep' | 'ues' | None (None = ambas estaciones).
        """
        import json, datetime as _dt
        from collections import defaultdict

        MESES = {1:"Enero",2:"Febrero",3:"Marzo",4:"Abril",5:"Mayo",6:"Junio",
                 7:"Julio",8:"Agosto",9:"Septiembre",10:"Octubre",11:"Noviembre",12:"Diciembre"}

        def rolling_avg(series: list, window: int = 30) -> list:
            n = len(series)
            half = window // 2
            result = []
            for i in range(n):
                start, end = max(0, i - half), min(n, i + half + 1)
                vals = [v for v in series[start:end] if v is not None]
                result.append(round(sum(vals) / len(vals), 1) if vals else None)
            return result

        def agg_daily(por_dia: dict, func: str) -> dict:
            result = {}
            for d, vals in por_dia.items():
                v = [x for x in vals if x is not None]
                if not v:
                    continue
                if func == 'avg':
                    result[d] = round(sum(v) / len(v), 2)
                elif func == 'sum':
                    result[d] = round(sum(v), 2)
                elif func == 'max':
                    result[d] = round(max(v), 2)
                elif func == 'min':
                    result[d] = round(min(v), 2)
            return result

        def to_series(daily_dict: dict) -> tuple:
            pairs = sorted(daily_dict.items())
            return [d.isoformat() for d, _ in pairs], [v for _, v in pairs]

        def monthly_stat(daily_dict: dict, func: str) -> dict:
            by_month = defaultdict(list)
            for d, v in daily_dict.items():
                by_month[d.month].append(v)
            out = {}
            for m, vals in by_month.items():
                if not vals:
                    continue
                if func == 'avg':
                    out[m] = sum(vals) / len(vals)
                elif func == 'sum':
                    out[m] = sum(vals)
                elif func == 'max':
                    out[m] = max(vals)
            return out

        def last_12m_stats(daily_dict: dict) -> dict:
            if not daily_dict:
                return {"max": None, "avg": None, "min": None}
            max_d = max(daily_dict)
            cutoff = max_d - _dt.timedelta(days=365)
            vals = [v for d, v in daily_dict.items() if d >= cutoff and v is not None]
            if not vals:
                return {"max": None, "avg": None, "min": None}
            return {
                "max": round(max(vals), 1),
                "avg": round(sum(vals) / len(vals), 1),
                "min": round(min(vals), 1),
            }

        # ─── Recopilar datos por estación ─────────────────────────────────────
        station_data = {}
        for clave, est in [("eep", self.eep), ("ues", self.ues)]:
            if solo_estacion and clave != solo_estacion:
                continue
            if est is None:
                continue
            sd = {}
            sd["daily_high"]     = agg_daily(est.obtener_columna_por_dia("High Temp"),       "max")
            sd["daily_low"]      = agg_daily(est.obtener_columna_por_dia("Low Temp"),        "min")
            sd["daily_rain"]     = agg_daily(est.obtener_columna_por_dia("Rain"),            "sum")
            sd["daily_hum_max"]  = agg_daily(est.obtener_columna_por_dia("Hum"),             "max")
            sd["daily_hum_min"]  = agg_daily(est.obtener_columna_por_dia("Hum"),             "min")
            sd["daily_wind_avg"] = agg_daily(est.obtener_columna_por_dia("Avg Wind Speed"),  "avg")
            sd["daily_wind_max"] = agg_daily(est.obtener_columna_por_dia("High Wind Speed"), "max")
            station_data[clave] = sd

        # ─── Armar datos JSON por TAB ──────────────────────────────────────────
        tabs_json = {}

        for clave, sd in station_data.items():
            # TEMPERATURA
            h_dates, h_vals = to_series(sd["daily_high"])
            l_dates, l_vals = to_series(sd["daily_low"])
            tabs_json.setdefault("temp", {})[clave] = {
                "high_dates": h_dates, "high_vals": h_vals,
                "low_dates":  l_dates, "low_vals":  l_vals,
                "roll_dates": h_dates,
                "roll_high":  rolling_avg(h_vals),
                "roll_low":   rolling_avg(l_vals),
            }

            # PRECIPITACIÓN
            r_dates, r_vals = to_series(sd["daily_rain"])
            tabs_json.setdefault("precip", {})[clave] = {
                "dates": r_dates, "vals": r_vals,
                "roll":  rolling_avg(r_vals),
            }

            # HUMEDAD
            ah_dates, ah_vals = to_series(sd["daily_hum_max"])
            al_dates, al_vals = to_series(sd["daily_hum_min"])
            tabs_json.setdefault("hum", {})[clave] = {
                "high_dates": ah_dates, "high_vals": ah_vals,
                "low_dates":  al_dates, "low_vals":  al_vals,
                "roll_high":  rolling_avg(ah_vals),
                "roll_low":   rolling_avg(al_vals),
            }

            # VIENTO
            wa_dates, wa_vals = to_series(sd["daily_wind_avg"])
            wm_dates, wm_vals = to_series(sd["daily_wind_max"])
            tabs_json.setdefault("wind", {})[clave] = {
                "avg_dates": wa_dates, "avg_vals": wa_vals,
                "max_dates": wm_dates, "max_vals": wm_vals,
                "roll":      rolling_avg(wa_vals),
            }

        # ─── Climate info (mes más destacado) ─────────────────────────────────
        climate_info = {}
        for clave, sd in station_data.items():
            m_hot  = monthly_stat(sd["daily_high"],     "avg")
            m_cold = monthly_stat(sd["daily_low"],      "avg")
            m_wet  = monthly_stat(sd["daily_rain"],     "sum")
            m_wind = monthly_stat(sd["daily_wind_avg"], "avg")
            ci = {}
            if m_hot:
                best = max(m_hot, key=m_hot.get)
                ci["hottest_month"] = MESES[best]
                ci["hottest_val"] = round(m_hot[best], 1)
            if m_cold:
                best = min(m_cold, key=m_cold.get)
                ci["coldest_month"] = MESES[best]
                ci["coldest_val"] = round(m_cold[best], 1)
            if m_wet:
                best = max(m_wet, key=m_wet.get)
                ci["wettest_month"] = MESES[best]
                ci["wettest_val"] = round(m_wet[best], 1)
            if m_wind:
                best = max(m_wind, key=m_wind.get)
                ci["windiest_month"] = MESES[best]
                ci["windiest_val"] = round(m_wind[best], 1)
            climate_info[clave] = ci

        # ─── Daily summary (últimos 12 meses) ─────────────────────────────────
        daily_summary = {}
        for clave, sd in station_data.items():
            daily_summary[clave] = {
                "high_temp": last_12m_stats(sd["daily_high"]),
                "low_temp":  last_12m_stats(sd["daily_low"]),
                "rain_mm":   last_12m_stats(sd["daily_rain"]),
                "wind_kmh":  last_12m_stats(sd["daily_wind_avg"]),
            }

        data_json  = json.dumps({"tabs": tabs_json, "climate": climate_info, "summary": daily_summary}, ensure_ascii=False)
        claves     = list(station_data.keys())
        first_clave = claves[0] if claves else "eep"
        claves_json = json.dumps(claves)

        # Botones de estación
        eep_btn_html = ""
        ues_btn_html = ""
        if "eep" in station_data:
            eep_btn_html = '<button class="st-btn active-eep" id="btn-eep" onclick="selectStation(\'eep\')"><span class="dot dot-eep"></span>EEP San Luis Talpa</button>'
        if "ues" in station_data:
            ues_btn_html = '<button class="st-btn" id="btn-ues" onclick="selectStation(\'ues\')"><span class="dot dot-ues"></span>Univ. El Salvador</button>'

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Tendencias Climáticas</title>
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Segoe UI',system-ui,sans-serif;background:#0d1b2e;color:#e8f2ff;min-height:100vh}}
.tab-nav{{display:flex;gap:4px;padding:10px 14px 0;background:#111e30;border-bottom:1px solid rgba(255,255,255,.08)}}
.tab-btn{{padding:7px 16px;border:none;border-radius:8px 8px 0 0;cursor:pointer;font-size:.83rem;
  font-weight:600;letter-spacing:.4px;transition:background .18s,color .18s;
  background:transparent;color:rgba(255,255,255,.45)}}
.tab-btn:hover{{color:#fff;background:rgba(255,255,255,.08)}}
.tab-btn.active{{background:#1e90ff;color:#fff}}
.station-bar{{display:flex;gap:8px;padding:7px 14px;background:#111e30;align-items:center;
  border-bottom:1px solid rgba(255,255,255,.06)}}
.station-bar span{{font-size:.77rem;color:rgba(255,255,255,.4);margin-right:2px}}
.st-btn{{padding:4px 12px;border:1px solid rgba(255,255,255,.2);border-radius:20px;cursor:pointer;
  font-size:.77rem;background:transparent;color:rgba(255,255,255,.55);transition:.15s}}
.st-btn.active-eep{{background:#1c4ca3;border-color:#4488ff;color:#fff}}
.st-btn.active-ues{{background:#7b3200;border-color:#ff8833;color:#fff}}
.st-btn.active-all{{background:#1a3a1a;border-color:#55cc55;color:#fff}}
.st-btn:hover{{filter:brightness(1.3)}}
.chart-wrap{{padding:4px 6px 0;background:#111e30}}
#trends-chart{{height:330px;width:100%}}
.cards-grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:8px 10px 12px;background:#0d1b2e}}
@media(max-width:580px){{.cards-grid{{grid-template-columns:1fr}}}}
.card{{background:#14243a;border:1px solid rgba(255,255,255,.08);border-radius:10px;padding:11px}}
.card-title{{font-size:.73rem;font-weight:700;letter-spacing:.8px;text-transform:uppercase;
  color:rgba(255,255,255,.38);margin-bottom:7px;padding-bottom:5px;
  border-bottom:1px solid rgba(255,255,255,.07)}}
.info-row{{display:flex;justify-content:space-between;align-items:center;
  padding:5px 0;border-bottom:1px solid rgba(255,255,255,.04);font-size:.81rem}}
.info-row:last-child{{border-bottom:none}}
.info-label{{color:rgba(255,255,255,.52)}}
.info-val{{font-weight:600;color:#e8f2ff}}
.info-sub{{color:rgba(255,255,255,.38);font-weight:400;font-size:.73rem;margin-left:3px}}
.sum-table{{width:100%;border-collapse:collapse;font-size:.79rem}}
.sum-table th{{text-align:right;color:rgba(255,255,255,.37);font-weight:600;
  padding:2px 5px;font-size:.68rem;letter-spacing:.5px;text-transform:uppercase}}
.sum-table th:first-child{{text-align:left}}
.sum-table td{{padding:5px 5px;border-bottom:1px solid rgba(255,255,255,.05)}}
.sum-table td:not(:first-child){{text-align:right}}
.sum-table tr:last-child td{{border-bottom:none}}
.col-max{{color:#ff7766}}.col-avg{{color:#88bbff}}.col-min{{color:#66d9cc}}
.row-label{{color:rgba(255,255,255,.58)}}
.dot{{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:4px}}
.dot-eep{{background:#4488ff}}.dot-ues{{background:#ff8833}}
.st-legend{{font-size:.7rem;color:rgba(255,255,255,.38);margin-bottom:6px}}
</style>
</head>
<body>
<div class="tab-nav">
  <button class="tab-btn active" data-tab="temp"   onclick="switchTab('temp')">🌡 Temperatura</button>
  <button class="tab-btn"        data-tab="precip" onclick="switchTab('precip')">🌧 Precipitación</button>
  <button class="tab-btn"        data-tab="hum"    onclick="switchTab('hum')">💧 Humedad</button>
  <button class="tab-btn"        data-tab="wind"   onclick="switchTab('wind')">💨 Viento</button>
</div>
<div class="station-bar">
  <span>Estación:</span>
  {eep_btn_html}
  {ues_btn_html}
  <button class="st-btn" id="btn-all" onclick="selectStation('all')">Ambas</button>
</div>
<div class="chart-wrap"><div id="trends-chart"></div></div>
<div class="cards-grid">
  <div class="card"><div class="card-title">Información Climática</div><div id="climate-body"></div></div>
  <div class="card"><div class="card-title">Resumen Diario — Últimos 12 meses</div><div id="summary-body"></div></div>
</div>
<script>
const DATA={data_json};
const GD=document.getElementById('trends-chart');
let activeTab='{first_clave}'==='ues'?'temp':'temp';
activeTab='temp';
let activeSt='{first_clave}';
const CLAVES={claves_json};
const C={{
  eep:{{high:'#e05555',low:'#4488ff',fill_h:'rgba(220,80,80,0.22)',fill_l:'rgba(40,120,230,0.28)',roll:'rgba(180,210,255,0.60)'}},
  ues:{{high:'#ff8833',low:'#33ccaa',fill_h:'rgba(255,120,40,0.18)',fill_l:'rgba(40,190,155,0.20)',roll:'rgba(255,200,100,0.55)'}},
}};
const todayISO=new Date().toISOString().substring(0,10);

function todayShape(){{return{{type:'line',x0:todayISO,x1:todayISO,y0:0,y1:1,yref:'paper',line:{{color:'rgba(255,230,80,0.70)',width:1.5,dash:'dot'}}}};}}
function todayAnno(){{return{{x:todayISO,y:1,yref:'paper',text:'<b>Hoy</b>',showarrow:false,bgcolor:'rgba(20,36,58,0.92)',bordercolor:'rgba(255,230,80,0.65)',borderwidth:1,borderpad:4,font:{{color:'rgba(255,230,80,0.9)',size:10}}}};}}

function getSts(){{return activeSt==='all'?CLAVES:[activeSt];}}

function mkTraces(){{
  const sts=getSts(),t=activeTab,traces=[];
  sts.forEach(k=>{{
    const c=C[k],d=DATA.tabs[t][k];
    if(!d)return;
    const hl=(col)=>{{return{{bgcolor:col,bordercolor:col,font:{{color:'#fff',size:11}}}};}}
    if(t==='temp'){{
      traces.push({{x:d.roll_dates,y:d.roll_high,type:'scatter',mode:'lines',line:{{color:c.roll,width:1.5,dash:'dot'}},name:(k==='eep'?'EEP':'UES')+' Prom.Alta',hoverlabel:hl(c.roll),hovertemplate:'%{{y:.1f}}°C<extra>Prom.Alta</extra>'}});
      traces.push({{x:d.roll_dates,y:d.roll_low, type:'scatter',mode:'lines',line:{{color:c.roll,width:1.5,dash:'dot'}},name:(k==='eep'?'EEP':'UES')+' Prom.Baja',hoverlabel:hl(c.roll),hovertemplate:'%{{y:.1f}}°C<extra>Prom.Baja</extra>'}});
      traces.push({{x:d.high_dates,y:d.high_vals,type:'scatter',mode:'lines',fill:'tozeroy',fillcolor:c.fill_h,line:{{color:c.high,width:2}},name:(k==='eep'?'EEP':'UES')+' Máx.Día',hoverlabel:hl(c.high),hovertemplate:'%{{x|%d %b}}: %{{y:.1f}}°C<extra>Máx.</extra>'}});
      traces.push({{x:d.low_dates, y:d.low_vals, type:'scatter',mode:'lines',fill:'tozeroy',fillcolor:c.fill_l,line:{{color:c.low, width:2}},name:(k==='eep'?'EEP':'UES')+' Mín.Día',hoverlabel:hl(c.low),hovertemplate:'%{{x|%d %b}}: %{{y:.1f}}°C<extra>Mín.</extra>'}});
    }} else if(t==='precip'){{
      const barCol=k==='eep'?'rgba(40,140,230,0.55)':'rgba(255,140,40,0.50)';
      const barSolid=k==='eep'?'#288ce6':'#ff8c28';
      traces.push({{x:d.dates,y:d.roll,type:'scatter',mode:'lines',line:{{color:c.roll,width:2,dash:'dot'}},name:(k==='eep'?'EEP':'UES')+' Prom.30d',hoverlabel:hl(c.roll),hovertemplate:'%{{y:.1f}} mm<extra>Prom.30d</extra>'}});
      traces.push({{x:d.dates,y:d.vals,type:'bar',marker:{{color:barCol,line:{{width:0}}}},name:(k==='eep'?'EEP':'UES')+' Lluvia Diaria',hoverlabel:hl(barSolid),hovertemplate:'%{{x|%d %b}}: %{{y:.1f}} mm<extra></extra>'}});
    }} else if(t==='hum'){{
      traces.push({{x:d.high_dates,y:d.roll_high,type:'scatter',mode:'lines',line:{{color:c.roll,width:1.5,dash:'dot'}},name:(k==='eep'?'EEP':'UES')+' Prom.Máx.',hoverlabel:hl(c.roll),hovertemplate:'%{{y:.0f}}%<extra>Prom.Máx.</extra>'}});
      traces.push({{x:d.high_dates,y:d.high_vals,type:'scatter',mode:'lines',fill:'tozeroy',fillcolor:c.fill_h,line:{{color:c.high,width:2}},name:(k==='eep'?'EEP':'UES')+' Hum.Máx.',hoverlabel:hl(c.high),hovertemplate:'%{{x|%d %b}}: %{{y:.0f}}%<extra>Máx.</extra>'}});
      traces.push({{x:d.low_dates, y:d.low_vals, type:'scatter',mode:'lines',fill:'tozeroy',fillcolor:c.fill_l,line:{{color:c.low, width:2}},name:(k==='eep'?'EEP':'UES')+' Hum.Mín.',hoverlabel:hl(c.low),hovertemplate:'%{{x|%d %b}}: %{{y:.0f}}%<extra>Mín.</extra>'}});
    }} else if(t==='wind'){{
      traces.push({{x:d.avg_dates,y:d.roll,    type:'scatter',mode:'lines',line:{{color:c.roll,width:2,dash:'dot'}},name:(k==='eep'?'EEP':'UES')+' Prom.30d',hoverlabel:hl(c.roll),hovertemplate:'%{{y:.1f}} km/h<extra>Prom.30d</extra>'}});
      traces.push({{x:d.max_dates,y:d.max_vals,type:'scatter',mode:'lines',fill:'tozeroy',fillcolor:c.fill_h,line:{{color:c.high,width:2}},name:(k==='eep'?'EEP':'UES')+' Ráfaga Máx.',hoverlabel:hl(c.high),hovertemplate:'%{{x|%d %b}}: %{{y:.1f}} km/h<extra>Máx.</extra>'}});
      traces.push({{x:d.avg_dates,y:d.avg_vals,type:'scatter',mode:'lines',fill:'tozeroy',fillcolor:c.fill_l,line:{{color:c.low, width:2}},name:(k==='eep'?'EEP':'UES')+' Viento Prom.',hoverlabel:hl(c.low),hovertemplate:'%{{x|%d %b}}: %{{y:.1f}} km/h<extra>Prom.</extra>'}});
    }}
  }});
  return traces;
}}

function mkLayout(){{
  const yTitles={{temp:'Temperatura (°C)',precip:'Lluvia (mm)',hum:'Humedad (%)',wind:'Viento (km/h)'}};
  return{{
    paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',
    margin:{{t:22,r:18,b:48,l:55}},
    legend:{{orientation:'h',x:0,y:1.05,font:{{color:'rgba(255,255,255,.55)',size:9.5}},bgcolor:'rgba(0,0,0,0)'}},
    xaxis:{{type:'date',tickfont:{{color:'rgba(255,255,255,.42)',size:10}},tickformat:'%b %Y',
      gridcolor:'rgba(255,255,255,.07)',linecolor:'rgba(255,255,255,.14)',showgrid:true}},
    yaxis:{{title:{{text:yTitles[activeTab],font:{{color:'rgba(255,255,255,.38)',size:10}}}},
      tickfont:{{color:'rgba(255,255,255,.42)',size:10}},gridcolor:'rgba(255,255,255,.07)',
      linecolor:'rgba(255,255,255,.14)',showgrid:true,zeroline:false}},
    barmode:'overlay',
    shapes:[todayShape()],
    annotations:[todayAnno()],
    hovermode:'x',
  }};
}}

function switchTab(tab){{
  activeTab=tab;
  document.querySelectorAll('.tab-btn').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));
  Plotly.react(GD,mkTraces(),mkLayout(),{{responsive:true,displayModeBar:false}});
  renderCards();
}}

function selectStation(st){{
  activeSt=st;
  ['eep','ues','all'].forEach(id=>{{
    const btn=document.getElementById('btn-'+id);
    if(!btn)return;
    btn.classList.remove('active-eep','active-ues','active-all');
  }});
  const activeBtn=document.getElementById('btn-'+st);
  if(activeBtn)activeBtn.classList.add(st==='eep'?'active-eep':st==='ues'?'active-ues':'active-all');
  Plotly.react(GD,mkTraces(),mkLayout(),{{responsive:true,displayModeBar:false}});
  renderCards();
}}

function bestSt(){{return activeSt==='all'?CLAVES[0]:activeSt;}}

function renderClimate(){{
  const k=bestSt(),c=DATA.climate[k];
  if(!c)return'<p style="color:rgba(255,255,255,.3);font-size:.8rem">Sin datos</p>';
  const icon=k==='eep'?'<span class="dot dot-eep"></span>EEP':'<span class="dot dot-ues"></span>UES';
  const rows=[
    ['🌡 Mes más caluroso',c.hottest_month,c.hottest_val!=null?c.hottest_val+'°C':''],
    ['❄ Mes más frío',     c.coldest_month,c.coldest_val!=null?c.coldest_val+'°C':''],
    ['🌧 Mes más lluvioso', c.wettest_month,c.wettest_val!=null?c.wettest_val+' mm':''],
    ['💨 Mes más ventoso',  c.windiest_month,c.windiest_val!=null?c.windiest_val+' km/h':''],
  ];
  return'<div class="st-legend">'+icon+'</div>'+rows.map(([lbl,mon,val])=>
    `<div class="info-row"><span class="info-label">${{lbl}}</span>`+
    `<span class="info-val">${{mon||'—'}}<span class="info-sub">${{val}}</span></span></div>`
  ).join('');
}}

function renderSummary(){{
  const k=bestSt(),s=DATA.summary[k];
  if(!s)return'<p style="color:rgba(255,255,255,.3);font-size:.8rem">Sin datos</p>';
  const varMaps={{
    temp:[['high_temp','Temp. máx. (°C)'],['low_temp','Temp. mín. (°C)'],['rain_mm','Lluvia (mm/día)'],['wind_kmh','Viento (km/h)']],
    precip:[['rain_mm','Lluvia (mm/día)'],['high_temp','Temp. máx. (°C)'],['wind_kmh','Viento (km/h)']],
    hum:[['high_temp','Temp. máx. (°C)'],['low_temp','Temp. mín. (°C)'],['rain_mm','Lluvia (mm/día)'],['wind_kmh','Viento (km/h)']],
    wind:[['wind_kmh','Viento prom. (km/h)'],['high_temp','Temp. máx. (°C)'],['rain_mm','Lluvia (mm/día)']],
  }};
  const icon=k==='eep'?'<span class="dot dot-eep"></span>EEP':'<span class="dot dot-ues"></span>UES';
  let html='<div class="st-legend">'+icon+'</div>';
  html+='<table class="sum-table"><tr><th></th><th class="col-max">Máx.</th><th class="col-avg">Prom.</th><th class="col-min">Mín.</th></tr>';
  (varMaps[activeTab]||varMaps.temp).forEach(([key,label])=>{{
    const d=s[key];if(!d)return;
    html+=`<tr><td class="row-label">${{label}}</td><td class="col-max">${{d.max??'—'}}</td><td class="col-avg">${{d.avg??'—'}}</td><td class="col-min">${{d.min??'—'}}</td></tr>`;
  }});
  html+='</table>';
  return html;
}}

function renderCards(){{
  document.getElementById('climate-body').innerHTML=renderClimate();
  document.getElementById('summary-body').innerHTML=renderSummary();
}}

Plotly.newPlot(GD,mkTraces(),mkLayout(),{{responsive:true,displayModeBar:false}});
renderCards();
</script>
</body></html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Tendencias guardado: {os.path.basename(guardar_en)}")
        return html

    # =========================================================
    # PANEL ESTADÍSTICA DESCRIPTIVA + FASE IV (tablas)
    # =========================================================
    def panel_estadisticas_descriptivas(self, guardar_en: str = None) -> str:
        """
        Genera un HTML con tablas de estadística descriptiva completa
        (percentiles, octiles, deciles) para cada estación, más la
        comparación EEP vs UES con correlación de Pearson (Fase IV).
        """
        import json, math as _math
        from Estadistica import Estadistica

        # ── Variables a analizar, agrupadas por categoría ─────────────────
        GRUPOS = [
            ("🌡 Temperatura", [
                ("Temp",           "°C",   "Temp. exterior"),
                ("High Temp",      "°C",   "Temp. máxima"),
                ("Low Temp",       "°C",   "Temp. mínima"),
                ("Heat Index",     "°C",   "Índice de calor"),
                ("Dew Point",      "°C",   "Punto de rocío"),
                ("Wet Bulb",       "°C",   "Bulbo húmedo"),
            ]),
            ("💧 Humedad & Presión", [
                ("Hum",            "%",    "Humedad relativa"),
                ("Barometer",      "hPa",  "Presión barométrica"),
            ]),
            ("💨 Viento", [
                ("Avg Wind Speed",  "km/h", "Vel. viento prom."),
                ("High Wind Speed", "km/h", "Vel. viento máx."),
            ]),
            ("🌧 Lluvia & Radiación", [
                ("Rain",           "mm",   "Precipitación"),
                ("Solar Rad",      "W/m²", "Radiación solar"),
                ("ET",             "mm",   "Evapotranspiración"),
            ]),
        ]

        # ── Función para calcular todas las métricas de una lista ──────────
        def calcular(vals: list) -> dict:
            if not vals:
                return {}
            e = Estadistica(vals)
            e.ordenar(verbose=False)
            vmin, vmax = e.minimo_maximo()
            return {
                "n":    len(vals),
                "med":  round(e.media(), 3),
                "mdn":  round(e.percentil(50), 3),
                "moda": round(e.moda(), 3),
                "std":  round(e.desviacion_estandar_optimizada(), 4),
                "var":  round(e.varianza(), 4),
                "min":  round(vmin, 3),
                "max":  round(vmax, 3),
                "rng":  round(vmax - vmin, 3),
                "cv":   round(e.coeficiente_variacion(), 2),
                "iqr":  round(e.rango_intercuartil(), 3),
                # Percentiles clave
                "p01":  round(e.percentil(1),    3),
                "p05":  round(e.percentil(5),    3),
                "p10":  round(e.percentil(10),   3),
                "o1":   round(e.percentil(12.5), 3),
                "q1":   round(e.percentil(25),   3),
                "o3":   round(e.percentil(37.5), 3),
                "q2":   round(e.percentil(50),   3),
                "o5":   round(e.percentil(62.5), 3),
                "q3":   round(e.percentil(75),   3),
                "o7":   round(e.percentil(87.5), 3),
                "p90":  round(e.percentil(90),   3),
                "p95":  round(e.percentil(95),   3),
                "p99":  round(e.percentil(99),   3),
            }

        # ── Función Pearson sin librerías externas ─────────────────────────
        def pearson(x: list, y: list) -> float:
            n = len(x)
            if n < 3:
                return float("nan")
            mx = sum(x) / n
            my = sum(y) / n
            num = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
            den_x = (sum((xi - mx) ** 2 for xi in x)) ** 0.5
            den_y = (sum((yi - my) ** 2 for yi in y)) ** 0.5
            if den_x == 0 or den_y == 0:
                return float("nan")
            return round(num / (den_x * den_y), 4)

        # ── Recopilar stats por estación ───────────────────────────────────
        resultado = {}   # {clave: {grupo: [(col, unidad, etiq, stats_dict), ...]}}
        for clave, est in [("eep", self.eep), ("ues", self.ues)]:
            if est is None:
                continue
            resultado[clave] = {}
            for grupo, vars_grupo in GRUPOS:
                filas = []
                for col, unidad, etiq in vars_grupo:
                    vals = est.obtener_columna(col)
                    if not vals:
                        continue
                    filas.append((col, unidad, etiq, calcular(vals)))
                if filas:
                    resultado[clave][grupo] = filas

        # ── Datos alineados para correlación (Fase IV) ────────────────────
        pearson_data = {}   # {col: {"r": float, "n": int, "eep": stats, "ues": stats}}
        if "eep" in resultado and "ues" in resultado:
            for grupo, vars_grupo in GRUPOS:
                for col, unidad, etiq in vars_grupo:
                    pares_eep = self.eep.obtener_columna_con_fechas(col) if self.eep else []
                    pares_ues = self.ues.obtener_columna_con_fechas(col) if self.ues else []
                    if not pares_eep or not pares_ues:
                        continue
                    mapa_eep = {ts: v for ts, v in pares_eep}
                    mapa_ues = {ts: v for ts, v in pares_ues}
                    comun = sorted(set(mapa_eep) & set(mapa_ues))
                    if len(comun) < 10:
                        continue
                    x = [mapa_eep[t] for t in comun]
                    y = [mapa_ues[t] for t in comun]
                    # stats individuales ya calculadas
                    eep_s = next(
                        (s for g, fls in resultado["eep"].items()
                         for c, u, e2, s in fls if c == col), {}
                    )
                    ues_s = next(
                        (s for g, fls in resultado["ues"].items()
                         for c, u, e2, s in fls if c == col), {}
                    )
                    pearson_data[col] = {
                        "etiq":   etiq,
                        "unidad": unidad,
                        "grupo":  grupo,
                        "r":      pearson(x, y),
                        "n_comun": len(comun),
                        "eep":    eep_s,
                        "ues":    ues_s,
                    }

        # ── Función para formatear un número ───────────────────────────────
        def fmt(v, dec=2):
            if v is None or (_math.isnan(v) if isinstance(v, float) else False):
                return "—"
            return f"{v:.{dec}f}"

        # ── Generación de HTML ─────────────────────────────────────────────
        def tabla_estacion(clave: str) -> str:
            if clave not in resultado:
                return "<p style='color:#8aabcc'>Sin datos</p>"
            est_nom = (self.eep if clave == "eep" else self.ues).nombre_estacion
            color   = "#38b2ff" if clave == "eep" else "#ffaa44"
            partes  = []
            for grupo, filas in resultado[clave].items():
                # tabla 1: estadísticos básicos
                rows1 = ""
                for col, unidad, etiq, s in filas:
                    rows1 += (
                        f"<tr><td class='vname'>{etiq}<br>"
                        f"<span class='vsub'>{col} [{unidad}]</span></td>"
                        f"<td>{s.get('n','')}</td>"
                        f"<td>{fmt(s.get('med'))}</td>"
                        f"<td>{fmt(s.get('mdn'))}</td>"
                        f"<td>{fmt(s.get('moda'))}</td>"
                        f"<td>{fmt(s.get('std'))}</td>"
                        f"<td>{fmt(s.get('var'))}</td>"
                        f"<td>{fmt(s.get('min'))}</td>"
                        f"<td>{fmt(s.get('max'))}</td>"
                        f"<td>{fmt(s.get('rng'))}</td>"
                        f"<td>{fmt(s.get('cv'))}%</td>"
                        f"<td>{fmt(s.get('iqr'))}</td></tr>"
                    )
                # tabla 2: cuantiles
                rows2 = ""
                for col, unidad, etiq, s in filas:
                    rows2 += (
                        f"<tr><td class='vname'>{etiq}<br>"
                        f"<span class='vsub'>{col} [{unidad}]</span></td>"
                        f"<td>{fmt(s.get('p01'))}</td>"
                        f"<td>{fmt(s.get('p05'))}</td>"
                        f"<td>{fmt(s.get('p10'))}</td>"
                        f"<td class='hl'>{fmt(s.get('o1'))}</td>"
                        f"<td class='hl'>{fmt(s.get('q1'))}</td>"
                        f"<td class='hl'>{fmt(s.get('o3'))}</td>"
                        f"<td class='med'>{fmt(s.get('q2'))}</td>"
                        f"<td class='hl'>{fmt(s.get('o5'))}</td>"
                        f"<td class='hl'>{fmt(s.get('q3'))}</td>"
                        f"<td class='hl'>{fmt(s.get('o7'))}</td>"
                        f"<td>{fmt(s.get('p90'))}</td>"
                        f"<td>{fmt(s.get('p95'))}</td>"
                        f"<td>{fmt(s.get('p99'))}</td></tr>"
                    )
                partes.append(f"""
<div class="group-block">
  <div class="group-title">{grupo}</div>
  <p class="sub-label">Estadísticos básicos</p>
  <div class="tbl-wrap">
  <table>
    <thead><tr>
      <th>Variable</th><th>n</th><th>Media</th><th>Mediana</th><th>Moda</th>
      <th>σ</th><th>σ²</th><th>Mín</th><th>Máx</th><th>Rango</th><th>CV%</th><th>IQR</th>
    </tr></thead>
    <tbody>{rows1}</tbody>
  </table>
  </div>
  <p class="sub-label" style="margin-top:12px">Percentiles &amp; Octiles</p>
  <div class="tbl-wrap">
  <table>
    <thead><tr>
      <th>Variable</th>
      <th>P1</th><th>P5</th><th>P10</th>
      <th class="hl">O1<br><span class="subh">P12.5</span></th>
      <th class="hl">Q1<br><span class="subh">P25</span></th>
      <th class="hl">O3<br><span class="subh">P37.5</span></th>
      <th class="med">Q2<br><span class="subh">P50</span></th>
      <th class="hl">O5<br><span class="subh">P62.5</span></th>
      <th class="hl">Q3<br><span class="subh">P75</span></th>
      <th class="hl">O7<br><span class="subh">P87.5</span></th>
      <th>P90</th><th>P95</th><th>P99</th>
    </tr></thead>
    <tbody>{rows2}</tbody>
  </table>
  </div>
</div>""")
            return "".join(partes)

        def tabla_comparacion() -> str:
            if not pearson_data:
                return "<p style='color:#8aabcc'>Se necesitan ambas estaciones.</p>"

            # agrupa por grupo
            grupos_comp: dict = {}
            for col, d in pearson_data.items():
                grupos_comp.setdefault(d["grupo"], []).append((col, d))

            partes = []
            for grupo, items in grupos_comp.items():
                rows = ""
                for col, d in items:
                    es = d["eep"]
                    us = d["ues"]
                    r  = d["r"]
                    if _math.isnan(r):
                        r_txt = "—"
                        r_cls = ""
                    elif abs(r) >= 0.8:
                        r_txt = f"{r:.4f} ★★★"
                        r_cls = "r-fuerte"
                    elif abs(r) >= 0.5:
                        r_txt = f"{r:.4f} ★★"
                        r_cls = "r-mod"
                    else:
                        r_txt = f"{r:.4f} ★"
                        r_cls = "r-debil"

                    def delta(a, b, key):
                        va = a.get(key)
                        vb = b.get(key)
                        if va is None or vb is None:
                            return "—", ""
                        d2 = round(va - vb, 3)
                        cls = "pos" if d2 > 0 else ("neg" if d2 < 0 else "")
                        return (f"+{d2}" if d2 > 0 else str(d2)), cls

                    dm, dmc = delta(es, us, "med")
                    rows += (
                        f"<tr>"
                        f"<td class='vname'>{d['etiq']}<br>"
                        f"<span class='vsub'>{col} [{d['unidad']}]</span></td>"
                        f"<td>{fmt(es.get('med'))}</td><td>{fmt(us.get('med'))}</td>"
                        f"<td class='{dmc}'>{dm}</td>"
                        f"<td>{fmt(es.get('std'))}</td><td>{fmt(us.get('std'))}</td>"
                        f"<td>{fmt(es.get('q1'))}</td><td>{fmt(us.get('q1'))}</td>"
                        f"<td>{fmt(es.get('q2'))}</td><td>{fmt(us.get('q2'))}</td>"
                        f"<td>{fmt(es.get('q3'))}</td><td>{fmt(us.get('q3'))}</td>"
                        f"<td>{fmt(es.get('p10'))}</td><td>{fmt(us.get('p10'))}</td>"
                        f"<td>{fmt(es.get('p90'))}</td><td>{fmt(us.get('p90'))}</td>"
                        f"<td class='{r_cls}'>{r_txt}</td>"
                        f"<td>{d['n_comun']:,}</td>"
                        f"</tr>"
                    )

                partes.append(f"""
<div class="group-block">
  <div class="group-title">{grupo}</div>
  <div class="tbl-wrap">
  <table>
    <thead>
      <tr>
        <th rowspan="2">Variable</th>
        <th colspan="3">Media</th>
        <th colspan="2">σ</th>
        <th colspan="2">Q1 (P25)</th>
        <th colspan="2">Mediana</th>
        <th colspan="2">Q3 (P75)</th>
        <th colspan="2">P10</th>
        <th colspan="2">P90</th>
        <th rowspan="2">Pearson r</th>
        <th rowspan="2">n común</th>
      </tr>
      <tr>
        <th style="color:#38b2ff">EEP</th>
        <th style="color:#ffaa44">UES</th>
        <th>Δ EEP−UES</th>
        <th style="color:#38b2ff">EEP</th>
        <th style="color:#ffaa44">UES</th>
        <th style="color:#38b2ff">EEP</th>
        <th style="color:#ffaa44">UES</th>
        <th style="color:#38b2ff">EEP</th>
        <th style="color:#ffaa44">UES</th>
        <th style="color:#38b2ff">EEP</th>
        <th style="color:#ffaa44">UES</th>
        <th style="color:#38b2ff">EEP</th>
        <th style="color:#ffaa44">UES</th>
        <th style="color:#38b2ff">EEP</th>
        <th style="color:#ffaa44">UES</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
  </div>
</div>""")
            return "".join(partes)

        nom_eep = self.eep.nombre_estacion if self.eep else "EEP"
        nom_ues = self.ues.nombre_estacion if self.ues else "UES"
        tab_eep = tabla_estacion("eep")
        tab_ues = tabla_estacion("ues")
        tab_cmp = tabla_comparacion()

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Estadística Descriptiva</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0c1528;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  color:#e8f2ff;display:flex;flex-direction:column;height:100vh;overflow:hidden}}

/* ── Tabs ── */
.tab-nav{{display:flex;gap:0;background:rgba(255,255,255,.05);border-bottom:1px solid rgba(255,255,255,.1);
  flex-shrink:0;padding:0 16px}}
.tab-btn{{padding:10px 22px;font-size:.85rem;font-weight:600;color:#8aabcc;cursor:pointer;
  border:none;background:none;border-bottom:2px solid transparent;transition:all .18s}}
.tab-btn:hover{{color:#e8f2ff}}
.tab-btn.active{{color:#38b2ff;border-bottom-color:#38b2ff}}
.tab-btn.ues-tab.active{{color:#ffaa44;border-bottom-color:#ffaa44}}
.tab-btn.cmp-tab.active{{color:#a78bfa;border-bottom-color:#a78bfa}}

/* ── Content ── */
.tab-content{{display:none;flex:1;overflow-y:auto;padding:18px 20px 30px}}
.tab-content.active{{display:block}}

/* ── Groups ── */
.group-block{{margin-bottom:32px}}
.group-title{{font-size:1rem;font-weight:700;color:#e8f2ff;margin-bottom:8px;
  padding:6px 12px;background:rgba(255,255,255,.06);border-radius:8px;
  border-left:3px solid #38b2ff}}
.tab-content.ues-content .group-title{{border-left-color:#ffaa44}}
.tab-content.cmp-content .group-title{{border-left-color:#a78bfa}}
.sub-label{{font-size:.72rem;color:#8aabcc;margin-bottom:4px;padding-left:2px}}

/* ── Tables ── */
.tbl-wrap{{overflow-x:auto;border-radius:8px;border:1px solid rgba(255,255,255,.09)}}
table{{width:100%;border-collapse:collapse;font-size:.78rem;min-width:600px}}
thead tr{{background:rgba(255,255,255,.07)}}
th{{padding:7px 10px;text-align:right;color:#8aabcc;font-weight:600;font-size:.72rem;
  border-bottom:1px solid rgba(255,255,255,.10);white-space:nowrap}}
th:first-child{{text-align:left}}
td{{padding:6px 10px;text-align:right;border-bottom:1px solid rgba(255,255,255,.05)}}
td:first-child{{text-align:left}}
tr:last-child td{{border-bottom:none}}
tr:hover td{{background:rgba(255,255,255,.04)}}

/* ── Special cells ── */
.vname{{font-size:.78rem;font-weight:600;color:#e8f2ff;min-width:130px}}
.vsub{{font-size:.66rem;color:#5a7a99;font-weight:400}}
.subh{{font-size:.62rem;color:#5a7a99;font-weight:400}}
td.hl, th.hl{{background:rgba(56,178,255,.07)}}
td.med, th.med{{background:rgba(56,178,255,.15);color:#93c5fd;font-weight:700}}

/* Pearson */
.r-fuerte{{color:#4ade80;font-weight:700}}
.r-mod{{color:#facc15;font-weight:600}}
.r-debil{{color:#8aabcc}}

/* Delta */
.pos{{color:#4ade80}}
.neg{{color:#f87171}}
</style>
</head>
<body>

<div class="tab-nav">
  <button class="tab-btn active" onclick="showTab('eep',this)">📍 {nom_eep}</button>
  <button class="tab-btn ues-tab" onclick="showTab('ues',this)">📍 {nom_ues}</button>
  <button class="tab-btn cmp-tab" onclick="showTab('cmp',this)">⚖️ Comparación EEP vs UES</button>
</div>

<div id="tab-eep" class="tab-content active">{tab_eep}</div>
<div id="tab-ues" class="tab-content ues-content">{tab_ues}</div>
<div id="tab-cmp" class="tab-content cmp-content">{tab_cmp}</div>

<script>
function showTab(id, btn) {{
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + id).classList.add('active');
  btn.classList.add('active');
}}
</script>
</body>
</html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"💾 Estadísticas guardado: {os.path.basename(guardar_en)}")
        return html

    def panel_histogramas_boxplots(self, guardar_en: str = None) -> str:
        """
        Panel Fase IV — Histogramas con Regla de Sturges + KDE (Silverman)
        y Boxplots mensuales con estadísticas manuales (Tukey fence).
        Referencia: companion project TAREA_FINAL_ANN/modulo_graficos.py.
        """
        import json, math as _math, random as _random
        from Estadistica import Estadistica

        VARS_CFG = [
            ("Temp",           "Temperatura ext.",      "°C"),
            ("Hum",            "Humedad relativa",      "%"),
            ("Avg Wind Speed", "Vel. viento prom.",     "km/h"),
            ("Solar Rad",      "Energía Solar Diaria",  "kWh/m²/día"),
            ("Barometer",      "Presión Atmosférica",   "hPa"),
            ("Rain",           "Lluvia diaria",         "mm/día"),
        ]
        MESES_CORTO_ES = {1:"Ene",2:"Feb",3:"Mar",4:"Abr",5:"May",6:"Jun",
                          7:"Jul",8:"Ago",9:"Sep",10:"Oct",11:"Nov",12:"Dic"}

        ESTS = []
        if self.eep: ESTS.append(("EEP", "7GT-EEP", self.eep, "#00a8e0"))
        if self.ues: ESTS.append(("UES", "7GT-UES", self.ues, "#ff7f0e"))

        # ── Helpers físicamente correctos ────────────────────────────────
        def _energia_solar_diaria(est):
            """Integra irradiancia (W/m²) × Δt → kWh/m²/día. Clave: datetime.date."""
            dt_h = est.intervalo_minutos / 60.0
            dias = est.obtener_columna_por_dia("Solar Rad")   # {date: [floats]}
            return {d: sum(v * dt_h for v in vs) / 1000.0
                    for d, vs in dias.items() if vs}

        def _energia_solar_por_mes(est):
            """Agrupa energía diaria en {(yr,mo): [kWh/m²/día, ...]}."""
            e_dia = _energia_solar_diaria(est)
            out = {}
            for d, e in e_dia.items():
                out.setdefault((d.year, d.month), []).append(e)
            return out

        def _lluvia_diaria_por_mes(est):
            """Acumula lluvia por día → {(yr,mo): [mm_día, ...]}."""
            dias = est.obtener_columna_por_dia("Rain")   # {date: [floats]}
            out = {}
            for d, vs in dias.items():
                out.setdefault((d.year, d.month), []).append(sum(vs))
            return out

        # ── KDE con muestra aleatoria (ancho de banda Silverman) ──────────
        def _kde(data, n_eval=220, n_sample=1500):
            if len(data) < 5:
                return [], []
            _random.seed(42)
            sample = _random.sample(data, min(len(data), n_sample))
            n = len(sample)
            mu = sum(sample) / n
            std_s = _math.sqrt(sum((x - mu)**2 for x in sample) / n) if n > 1 else 1.0
            if std_s < 1e-12:
                return [], []
            bw = 1.06 * std_s * (n ** -0.2)
            x_mn, x_mx = min(data), max(data)
            margin = (x_mx - x_mn) * 0.08
            step = (x_mx - x_mn + 2 * margin) / (n_eval - 1)
            x_eval = [x_mn - margin + step * i for i in range(n_eval)]
            TWO_BW2 = 2.0 * bw * bw
            c = 1.0 / (n * bw * _math.sqrt(2 * _math.pi))
            kde_dens = [c * sum(_math.exp(-((x - xi)**2) / TWO_BW2) for xi in sample)
                        for x in x_eval]
            return x_eval, kde_dens   # densidad; JS escala ×n×h

        # ── Tabla de Sturges ──────────────────────────────────────────────
        def _hist_table(data):
            n = len(data)
            e_obj = Estadistica(data)
            x_mn, x_mx = e_obj.minimo_maximo()
            k = max(5, _math.ceil(1 + 3.322 * _math.log10(n)))
            k = min(k, 50)
            h = (x_mx - x_mn) / k
            if h == 0:
                h = 1.0; k = 1
            fi = [0] * k
            for v in data:
                idx = min(int((v - x_mn) / h), k - 1)
                fi[idx] += 1
            acum = 0
            bins = []
            for i in range(k):
                li = x_mn + i * h
                ls = li + h
                acum += fi[i]
                fri = fi[i] / n
                bins.append({"i": i+1, "li": round(li,4), "ls": round(ls,4),
                              "mc": round((li+ls)/2,4), "fi": fi[i],
                              "fri": round(fri,6), "fri_pct": round(fri*100,3),
                              "Fi": acum, "dens": round(fri/h,8) if h else 0})
            e_obj.ordenar(verbose=False)
            return {"n": n, "k": k, "h": round(h,4),
                    "xmin": round(x_mn,3), "xmax": round(x_mx,3),
                    "bins": bins,
                    "media":   round(e_obj.media(),4),
                    "mediana": round(e_obj.percentil(50),4)}

        # ── Estadísticas de boxplot por mes ───────────────────────────────
        def _box_mes(vals_mes_dict):
            out = []
            for (yr, mo), vals in sorted(vals_mes_dict.items()):
                if len(vals) < 4:
                    continue
                e_obj = Estadistica(vals)
                e_obj.ordenar(verbose=False)
                q1 = e_obj.percentil(25)
                q2 = e_obj.percentil(50)
                q3 = e_obj.percentil(75)
                iqr  = q3 - q1
                lim_inf = q1 - 1.5 * iqr
                lim_sup = q3 + 1.5 * iqr
                dentro = [v for v in vals if lim_inf <= v <= lim_sup]
                w_low  = min(dentro) if dentro else q1
                w_high = max(dentro) if dentro else q3
                out_v  = [v for v in vals if v < lim_inf or v > lim_sup]
                _random.seed(7)
                out_s = _random.sample(out_v, min(len(out_v), 80)) if out_v else []
                lbl = f"{MESES_CORTO_ES[mo]}-{str(yr)[-2:]}"
                out.append({"mes": lbl, "yr": yr, "mo": mo, "n": len(vals),
                             "q1": round(q1,3), "q2": round(q2,3), "q3": round(q3,3),
                             "iqr": round(iqr,3),
                             "w_low": round(w_low,3), "w_high": round(w_high,3),
                             "mean": round(e_obj.media(),3),
                             "n_out": len(out_v),
                             "out": [round(v,3) for v in out_s]})
            return out

        # ── Calcular todos los datos ───────────────────────────────────────
        print("  Calculando histogramas (Sturges + KDE Silverman)...")
        hist_data: dict = {}
        for col, label, unit in VARS_CFG:
            vid = col.replace(" ", "_")
            hist_data[vid] = {"label": label, "unit": unit, "est": {}}
            for eid, ename, est, color in ESTS:
                # Solar Rad → energía diaria integrada (kWh/m²/día)
                if col == "Solar Rad":
                    e_dia = _energia_solar_diaria(est)
                    vals  = [round(v, 4) for v in e_dia.values()]
                # Rain → acumulado diario (mm/día); excluye días secos
                elif col == "Rain":
                    dias = est.obtener_columna_por_dia("Rain")
                    vals = [sum(vs) for vs in dias.values() if sum(vs) > 0]
                else:
                    vals = est.obtener_columna(col)
                if len(vals) < 10:
                    continue
                tbl = _hist_table(vals)
                kde_x, kde_dens = _kde(vals)
                n, h = tbl["n"], tbl["h"]
                kde_y = [round(d * n * h, 2) for d in kde_dens]
                hist_data[vid]["est"][eid] = {
                    "ename": ename, "color": color,
                    **tbl,
                    "kde_x": [round(x, 4) for x in kde_x],
                    "kde_y": kde_y,
                }
                print(f"    {eid} {col}: n={n:,}, k={tbl['k']}, h={h:.3f}")

        print("  Calculando boxplots mensuales (Tukey 1.5×IQR)...")
        box_data: dict = {}
        for col, label, unit in VARS_CFG:
            vid = col.replace(" ", "_")
            box_data[vid] = {"label": label, "unit": unit, "est": {}}
            for eid, ename, est, color in ESTS:
                # Solar Rad → distribución de energías diarias por mes
                if col == "Solar Rad":
                    vals_mes = _energia_solar_por_mes(est)
                # Rain → acumulado diario por mes (días secos incluidos como 0)
                elif col == "Rain":
                    vals_mes = _lluvia_diaria_por_mes(est)
                else:
                    vals_mes = est.obtener_columna_por_mes(col)
                if not vals_mes:
                    continue
                box_data[vid]["est"][eid] = {
                    "ename": ename, "color": color,
                    "meses": _box_mes(vals_mes)
                }
                nm = len(box_data[vid]["est"][eid]["meses"])
                print(f"    {eid} {col}: {nm} meses")

        hist_json = json.dumps(hist_data, ensure_ascii=False)
        box_json  = json.dumps(box_data,  ensure_ascii=False)

        # ── Tabs HTML ──────────────────────────────────────────────────────
        var_tabs_html = "".join(
            f'<button class="vtab{"  active" if i==0 else ""}" '
            f'onclick="selVar(\'{col.replace(" ","_")}\',this)">{label}</button>'
            for i, (col, label, _) in enumerate(VARS_CFG)
        )
        est_tabs_html = "".join(
            f'<button class="etab{"  active" if i==0 else ""}" '
            f'onclick="selEst(\'{eid}\',this)">{eid}</button>'
            for i, (eid, *_) in enumerate(ESTS)
        )
        first_vid = VARS_CFG[0][0].replace(" ", "_")
        first_eid = ESTS[0][0] if ESTS else "EEP"

        # ── Colores Plotly layout ──────────────────────────────────────────
        FONDO  = "#0d1b2a"
        PANEL  = "#1a2f4a"
        GRID   = "#243b55"
        TEXTO  = "#e8f0fe"
        TEXTO2 = "#7a9cbd"

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Histogramas y Boxplots — Fase IV</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js" charset="utf-8"></script>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{FONDO};color:{TEXTO};font-family:'Segoe UI',Arial,sans-serif;font-size:14px}}
.hdr{{background:linear-gradient(135deg,#0a1525,#1a2f4a);padding:1.3rem 1.6rem;border-bottom:1px solid {GRID}}}
.hdr h1{{font-size:1.25rem;font-weight:700}}
.hdr p{{color:{TEXTO2};font-size:.83rem;margin-top:.25rem}}
.badge{{display:inline-block;background:rgba(0,168,224,.15);border:1px solid rgba(0,168,224,.4);
        color:#00a8e0;padding:.15rem .65rem;border-radius:20px;font-size:.72rem;font-weight:700;
        letter-spacing:.08em;text-transform:uppercase;margin-bottom:.45rem}}
.main{{max-width:1200px;margin:0 auto;padding:1.4rem 1rem 3rem}}
.main-tabs{{display:flex;gap:.5rem;margin-bottom:1.5rem;border-bottom:1px solid {GRID};padding-bottom:.8rem}}
.mtab{{background:none;border:2px solid {GRID};color:{TEXTO2};padding:.4rem 1.1rem;
       border-radius:7px;cursor:pointer;font-size:.9rem;font-weight:600;transition:all .2s}}
.mtab.active{{background:#00a8e0;border-color:#00a8e0;color:#0d1b2a}}
.mtab:hover:not(.active){{border-color:#00a8e0;color:#00a8e0}}
.sec-lbl{{font-size:.75rem;color:{TEXTO2};text-transform:uppercase;letter-spacing:.09em;margin-bottom:.35rem}}
.tab-row{{display:flex;flex-wrap:wrap;gap:.35rem;margin-bottom:.8rem}}
.vtab,.etab{{background:#1a2f4a;border:1px solid {GRID};color:{TEXTO2};padding:.28rem .8rem;
            border-radius:6px;cursor:pointer;font-size:.82rem;transition:all .15s}}
.vtab.active{{background:#00a8e0;border-color:#00a8e0;color:#0d1b2a;font-weight:700}}
.etab.active{{background:#ff7f0e;border-color:#ff7f0e;color:#0d1b2a;font-weight:700}}
.vtab:hover:not(.active){{border-color:#00a8e0;color:#00a8e0}}
.etab:hover:not(.active){{border-color:#ff7f0e;color:#ff7f0e}}
.info-row{{display:flex;gap:.6rem;flex-wrap:wrap;margin-bottom:.9rem}}
.chip{{background:#0d1b2a;border:1px solid {GRID};border-radius:6px;
       padding:.2rem .65rem;color:{TEXTO2};font-size:.79rem}}
.chip strong{{color:{TEXTO}}}
.chart-wrap{{background:{PANEL};border:1px solid {GRID};border-radius:10px;
             padding:.8rem;margin-bottom:1.2rem}}
.tbl-wrap{{background:{PANEL};border:1px solid {GRID};border-radius:10px;overflow:hidden;margin-bottom:2rem}}
.tbl-head{{display:flex;justify-content:space-between;align-items:center;
           padding:.65rem 1rem;border-bottom:1px solid {GRID}}}
.tbl-head span{{font-size:.82rem;font-weight:700}}
.tgl{{background:none;border:1px solid {GRID};color:{TEXTO2};padding:.2rem .6rem;
      border-radius:5px;cursor:pointer;font-size:.75rem}}
.tgl:hover{{border-color:#00a8e0;color:#00a8e0}}
.tbl-body{{overflow-x:auto}}
table{{width:100%;border-collapse:collapse;font-size:.79rem}}
thead th{{background:#0d1b2a;color:{TEXTO2};font-weight:600;padding:.4rem .7rem;
           text-align:right;border-bottom:1px solid {GRID};white-space:nowrap}}
thead th:first-child{{text-align:center}}
tbody tr:nth-child(even){{background:rgba(0,0,0,.12)}}
td{{padding:.33rem .7rem;text-align:right;color:#9ab1cc;
    border-bottom:1px solid rgba(36,59,85,.35);font-family:'Consolas',monospace;white-space:nowrap}}
td:first-child{{text-align:center;color:{TEXTO2};font-family:inherit}}
.max-fi{{color:#00a8e0;font-weight:700}}
.hidden{{display:none}}
.sect{{display:none}}.sect.active{{display:block}}
.no-data{{color:{TEXTO2};font-style:italic;padding:2rem;text-align:center;
           background:{PANEL};border:1px solid {GRID};border-radius:10px;margin-bottom:1rem}}
</style>
</head>
<body>
<div class="hdr">
  <div class="badge">Fase IV · Histogramas &amp; Boxplots</div>
  <h1>📊 Distribución de frecuencias y variabilidad mensual</h1>
  <p>Histogramas con Regla de Sturges + KDE Silverman · Boxplots Tukey (1.5×IQR) · 7GT-EEP &amp; 7GT-UES</p>
</div>
<div class="main">

<!-- ── Tabs principales ── -->
<div class="main-tabs">
  <button class="mtab active" onclick="selMain('hist',this)">📊 Histograma + Tabla de Sturges</button>
  <button class="mtab"        onclick="selMain('box',this)">📦 Boxplot Mensual</button>
</div>

<!-- ══════════════════════════════════════════════
     SECCIÓN: HISTOGRAMA
══════════════════════════════════════════════ -->
<div class="sect active" id="s-hist">
  <div style="margin-bottom:.5rem">
    <div class="sec-lbl">Variable</div>
    <div class="tab-row" id="h-vtabs">{var_tabs_html}</div>
  </div>
  <div style="margin-bottom:1.1rem">
    <div class="sec-lbl">Estación</div>
    <div class="tab-row" id="h-etabs">{est_tabs_html}</div>
  </div>
  <div id="h-chips" class="info-row"></div>
  <div class="chart-wrap"><div id="h-chart" style="height:360px"></div></div>
  <div class="tbl-wrap">
    <div class="tbl-head">
      <span>📋 Tabla de distribución de frecuencias (Sturges)</span>
      <button class="tgl" onclick="toggleT('h-tbl',this)">▼ Expandir</button>
    </div>
    <div id="h-tbl" class="tbl-body hidden">
      <table>
        <thead><tr>
          <th style="text-align:center">Clase</th>
          <th>Lím. Inf.</th><th>Lím. Sup.</th><th>Marca (mc)</th>
          <th>fᵢ</th><th>fᵢ/n</th><th>fᵢ%</th><th>Fᵢ (acum.)</th><th>Densidad</th>
        </tr></thead>
        <tbody id="h-tbody"></tbody>
      </table>
    </div>
  </div>
</div>

<!-- ══════════════════════════════════════════════
     SECCIÓN: BOXPLOT
══════════════════════════════════════════════ -->
<div class="sect" id="s-box">
  <div style="margin-bottom:.5rem">
    <div class="sec-lbl">Variable</div>
    <div class="tab-row" id="b-vtabs">{var_tabs_html}</div>
  </div>
  <div id="b-chips" class="info-row"></div>
  <div class="chart-wrap"><div id="b-chart" style="height:420px"></div></div>
</div>

</div><!-- /main -->

<script>
const HIST = {hist_json};
const BOX  = {box_json};

// ── Estado ──────────────────────────────────────────────────
let curMode = 'hist';
let hVar = '{first_vid}', hEst = '{first_eid}';
let bVar = '{first_vid}';

// ── Clonar tabs para boxplot ─────────────────────────────────
(function(){{
  const src = document.getElementById('h-vtabs');
  const dst = document.getElementById('b-vtabs');
  const re = new RegExp('onclick="selVar[(]', 'g');
  dst.innerHTML = src.innerHTML.replace(re, 'onclick="selBVar(');
}})();

// ── Tema Plotly ──────────────────────────────────────────────
const LAYOUT_BASE = {{
  paper_bgcolor:'{FONDO}', plot_bgcolor:'{PANEL}',
  font:{{color:'{TEXTO}',family:'Segoe UI,Arial,sans-serif',size:12}},
  margin:{{l:60,r:30,t:40,b:50}},
  xaxis:{{gridcolor:'{GRID}',zerolinecolor:'{GRID}',linecolor:'{GRID}'}},
  yaxis:{{gridcolor:'{GRID}',zerolinecolor:'{GRID}',linecolor:'{GRID}'}},
  legend:{{bgcolor:'rgba(26,47,74,.8)',bordercolor:'{GRID}',borderwidth:1}},
  hovermode:'closest',
}};
const CFG = {{responsive:true,displayModeBar:false}};

// ── Navegación principal ─────────────────────────────────────
function selMain(m,btn){{
  curMode=m;
  document.querySelectorAll('.mtab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.sect').forEach(s=>s.classList.remove('active'));
  document.getElementById('s-'+m).classList.add('active');
  if(m==='hist') renderHist();
  else           renderBox();
}}

// ── Tabs histograma ──────────────────────────────────────────
function selVar(v,btn){{
  hVar=v;
  document.querySelectorAll('#h-vtabs .vtab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  renderHist();
}}
function selEst(e,btn){{
  hEst=e;
  document.querySelectorAll('#h-etabs .etab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  renderHist();
}}

// ── Tabs boxplot ─────────────────────────────────────────────
function selBVar(v,btn){{
  bVar=v;
  document.querySelectorAll('#b-vtabs .vtab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  renderBox();
}}

// ── Render Histograma ────────────────────────────────────────
function renderHist(){{
  const vd = HIST[hVar];
  const chips = document.getElementById('h-chips');
  if(!vd){{ chips.innerHTML=''; return; }}
  const ed = vd.est[hEst];
  if(!ed){{
    chips.innerHTML='<div class="no-data">Sin datos para esta combinación.</div>';
    Plotly.purge('h-chart'); return;
  }}
  const u=vd.unit;

  // Chips info
  chips.innerHTML=`
    <div class="chip">n = <strong>${{ed.n.toLocaleString('es')}}</strong></div>
    <div class="chip">k (Sturges) = <strong>${{ed.k}}</strong></div>
    <div class="chip">h (amplitud) = <strong>${{ed.h}} ${{u}}</strong></div>
    <div class="chip">x̄ = <strong>${{ed.media}} ${{u}}</strong></div>
    <div class="chip">Mediana = <strong>${{ed.mediana}} ${{u}}</strong></div>
    <div class="chip">Fórmula: <strong>k = ⌈1 + 3.322·log₁₀(${{ed.n.toLocaleString('es')}})⌉ = ${{ed.k}}</strong></div>`;

  // Max fi for color highlight
  const maxFi = Math.max(...ed.bins.map(b=>b.fi));

  const traces = [
    {{
      type:'bar', name:'Frecuencia',
      x: ed.bins.map(b=>b.mc),
      y: ed.bins.map(b=>b.fi),
      width: ed.h * 0.88,
      marker:{{color: ed.bins.map(b=>b.fi===maxFi?'#ffd700':ed.color),
               opacity:0.85, line:{{color:'{FONDO}',width:.5}}}},
      hoverlabel:{{bgcolor:ed.color,bordercolor:ed.color,font:{{color:'#fff',size:12}}}},
      hovertemplate:'<b>Clase [%{{x:.2f}}]</b><br>fᵢ = %{{y:,}}<extra></extra>',
    }},
  ];
  if(ed.kde_x.length){{
    traces.push({{
      type:'scatter', name:'KDE (Silverman)', mode:'lines',
      x:ed.kde_x, y:ed.kde_y,
      line:{{color:'#ffd700',width:2.5}},
      hoverlabel:{{bgcolor:'#ffd700',bordercolor:'#ffd700',font:{{color:'#000',size:12}}}},
      hovertemplate:'KDE: %{{y:.1f}}<extra></extra>',
    }});
  }}

  const layout = Object.assign({{}}, LAYOUT_BASE, {{
    title:{{text:`Histograma — ${{vd.label}} (${{ed.ename}})  ·  Regla de Sturges`,
            font:{{size:13,color:'{TEXTO}'}}, x:0.02}},
    xaxis:Object.assign({{}},LAYOUT_BASE.xaxis,{{title:`${{vd.label}} (${{u}})`}}),
    yaxis:Object.assign({{}},LAYOUT_BASE.yaxis,{{title:'Frecuencia absoluta (fᵢ)'}},),
    shapes:[
      {{type:'line',xref:'x',yref:'paper',
        x0:ed.media,x1:ed.media,y0:0,y1:1,
        line:{{color:'#00ff88',width:1.8,dash:'dash'}}}},
      {{type:'line',xref:'x',yref:'paper',
        x0:ed.mediana,x1:ed.mediana,y0:0,y1:1,
        line:{{color:'#b48eff',width:1.8,dash:'dot'}}}},
    ],
    annotations:[
      {{xref:'x',yref:'paper',x:ed.media,y:0.97,text:`x̄=${{ed.media}}`,
        showarrow:false,font:{{color:'#00ff88',size:10}},xanchor:'left'}},
      {{xref:'x',yref:'paper',x:ed.mediana,y:0.90,text:`Md=${{ed.mediana}}`,
        showarrow:false,font:{{color:'#b48eff',size:10}},xanchor:'left'}},
    ],
    bargap:0.05,
  }});
  Plotly.react('h-chart', traces, layout, CFG);

  // Fill table
  const tbody = document.getElementById('h-tbody');
  tbody.innerHTML='';
  for(const b of ed.bins){{
    const isMx = b.fi===maxFi;
    const tr=document.createElement('tr');
    tr.innerHTML=`
      <td>${{b.i}}</td>
      <td>${{Number(b.li).toFixed(3)}}</td>
      <td>${{Number(b.ls).toFixed(3)}}</td>
      <td>${{Number(b.mc).toFixed(4)}}</td>
      <td class="${{isMx?'max-fi':''}}">${{b.fi.toLocaleString('es')}}</td>
      <td>${{Number(b.fri).toFixed(5)}}</td>
      <td>${{Number(b.fri_pct).toFixed(3)}}%</td>
      <td>${{b.Fi.toLocaleString('es')}}</td>
      <td>${{Number(b.dens).toFixed(6)}}</td>`;
    tbody.appendChild(tr);
  }}
}}

// ── Render Boxplot ───────────────────────────────────────────
function renderBox(){{
  const vd = BOX[bVar];
  const chips = document.getElementById('b-chips');
  if(!vd){{ chips.innerHTML=''; return; }}

  const traces=[];
  const all_ests = Object.keys(vd.est);

  for(const eid of all_ests){{
    const ed=vd.est[eid];
    if(!ed||!ed.meses.length) continue;
    const meses=ed.meses;
    const xLbls=meses.map(m=>m.mes);

    // Boxplot precomputado
    traces.push({{
      type:'box', name:eid,
      x:xLbls,
      q1:    meses.map(m=>m.q1),
      median:meses.map(m=>m.q2),
      q3:    meses.map(m=>m.q3),
      lowerfence:meses.map(m=>m.w_low),
      upperfence:meses.map(m=>m.w_high),
      mean:  meses.map(m=>m.mean),
      boxmean:true,
      marker:{{color:ed.color, size:4}},
      fillcolor:ed.color.replace(')',',0.25)').replace('rgb','rgba')
                  .replace('#00a8e0','rgba(0,168,224,0.25)')
                  .replace('#ff7f0e','rgba(255,127,14,0.25)'),
      line:{{color:ed.color}},
      offsetgroup:eid,
      hoverlabel:{{bgcolor:ed.color,bordercolor:ed.color,font:{{color:'#fff',size:12}}}},
      hovertemplate:'<b>%{{x}} — '+eid+'</b><br>'+
                    'Q1=%{{q1:.2f}} | Md=%{{median:.2f}} | Q3=%{{q3:.2f}}<br>'+
                    'x̄=%{{mean:.2f}} | W:[%{{lowerfence:.2f}}, %{{upperfence:.2f}}]<extra></extra>',
    }});

    // Outliers como scatter separado
    const ox=[], oy=[];
    for(const m of meses){{
      for(const v of m.out){{ox.push(m.mes);oy.push(v);}}
    }}
    if(ox.length){{
      traces.push({{
        type:'scatter', name:`Outliers ${{eid}}`, mode:'markers',
        x:ox, y:oy, showlegend:false,
        marker:{{color:'#ff4b4b',size:4,opacity:0.5,symbol:'circle'}},
        hovertemplate:'Outlier ${{eid}}: %{{y:.2f}}<extra></extra>',
      }});
    }}
  }}

  // Info chips
  let totalOut=0, totalN=0;
  for(const eid of all_ests){{
    const ed=vd.est[eid];
    if(!ed) continue;
    ed.meses.forEach(m=>{{totalOut+=m.n_out;totalN+=m.n;}});
  }}
  chips.innerHTML=`
    <div class="chip">Variable: <strong>${{vd.label}}</strong></div>
    <div class="chip">Total obs.: <strong>${{totalN.toLocaleString('es')}}</strong></div>
    <div class="chip">Outliers totales: <strong>${{totalOut.toLocaleString('es')}}</strong></div>
    <div class="chip">Valla Tukey: <strong>Q1 − 1.5·IQR / Q3 + 1.5·IQR</strong></div>
    <div class="chip">♦ = Media mensual</div>`;

  const layout = Object.assign({{}}, LAYOUT_BASE, {{
    title:{{text:`Boxplot Mensual — ${{vd.label}} · EEP vs UES`,
            font:{{size:13,color:'{TEXTO}'}},x:0.02}},
    xaxis:Object.assign({{}},LAYOUT_BASE.xaxis,{{title:'Mes',tickangle:-30}}),
    yaxis:Object.assign({{}},LAYOUT_BASE.yaxis,{{title:`${{vd.label}} (${{vd.unit}})`}}),
    boxmode:'group',
    boxgroupgap:0.15,
    boxgap:0.15,
    margin:{{l:65,r:30,t:45,b:80}},
  }});
  Plotly.react('b-chart', traces, layout, CFG);
}}

function toggleT(id,btn){{
  const el=document.getElementById(id);
  const h=el.classList.toggle('hidden');
  btn.textContent=h?'▼ Expandir':'▲ Contraer';
}}

// Inicializar
renderHist();
</script>
</body>
</html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as fh:
                fh.write(html)
            print(f"💾 Histogramas & Boxplots guardado: {os.path.basename(guardar_en)}")
        return html

    # ─────────────────────────────────────────────────────────────────
    # FASE IV — 5i. COMPARACIÓN INTER-ESTACIONAL
    # ─────────────────────────────────────────────────────────────────
    def panel_comparacion_estaciones(self, guardar_en: str = None) -> str:
        """
        Compara EEP vs UES en 6 variables mediante métricas de error
        calculadas manualmente (sin numpy):
          MAE, MSE, RMSE (√MSE vía Método Babilónico), MAPE,
          Covarianza muestral, Pearson r, R² = r².
        Referencia: ComparadorEstaciones en TAREA_FINAL_ANN/modulo_estadistica.py
        """
        import json, math as _math
        from Estadistica import Estadistica

        VARS_CFG = [
            ("Temp",           "Temperatura",            "°C"),
            ("Hum",            "Humedad relativa",       "%"),
            ("Avg Wind Speed", "Vel. viento prom.",      "km/h"),
            ("Solar Rad",      "Energía Solar Diaria",   "kWh/m²/día"),
            ("Barometer",      "Presión Atmosférica",    "hPa"),
            ("Rain",           "Lluvia acumulada",       "mm/mes"),
        ]
        MESES_CORTO = {1:"Ene",2:"Feb",3:"Mar",4:"Abr",5:"May",6:"Jun",
                       7:"Jul",8:"Ago",9:"Sep",10:"Oct",11:"Nov",12:"Dic"}

        # ── Algoritmos manuales ───────────────────────────────────────
        def _media(lst):
            return sum(lst) / len(lst) if lst else 0.0

        def _std(lst, mu):
            if len(lst) < 2: return 0.0
            return _math.sqrt(sum((v - mu)**2 for v in lst) / (len(lst) - 1))

        def _mae(a, b):
            return sum(abs(x - y) for x, y in zip(a, b)) / len(a)

        def _mse(a, b):
            return sum((x - y)**2 for x, y in zip(a, b)) / len(a)

        def _mape(a, b):
            pairs = [(x, y) for x, y in zip(a, b) if abs(x) > 1e-8]
            if not pairs: return float('nan')
            return sum(abs(x - y) / abs(x) for x, y in pairs) / len(pairs) * 100.0

        def _cov(a, b):
            n = len(a)
            if n < 2: return 0.0
            ma, mb = _media(a), _media(b)
            return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (n - 1)

        def _pearson(a, b):
            ma, mb = _media(a), _media(b)
            sa, sb = _std(a, ma), _std(b, mb)
            if sa < 1e-12 or sb < 1e-12: return float('nan')
            return _cov(a, b) / (sa * sb)

        def _bab_sqrt(S, tol=1e-12, max_iter=200):
            """Raíz cuadrada por método babilónico — usado para RMSE."""
            if S <= 0: return 0.0, 0
            x = S / 2.0
            for k in range(1, max_iter + 1):
                xn = (x + S / x) / 2.0
                if abs(xn - x) / abs(xn) < tol * 100:
                    return xn, k
                x = xn
            return x, max_iter

        def _interp_r(r):
            if _math.isnan(r): return ("—", "#7a9cbd")
            ar = abs(r)
            if ar >= 0.9:  return ("Muy fuerte", "#00e676")
            if ar >= 0.7:  return ("Fuerte",     "#69f0ae")
            if ar >= 0.5:  return ("Moderada",   "#ffd740")
            if ar >= 0.3:  return ("Débil",      "#ff8c42")
            return              ("Muy débil",    "#ff5252")

        # ── Helpers físicamente correctos ─────────────────────────────
        def _e_solar_por_mes(est):
            """Media de energía diaria por mes → {(yr,mo): media kWh/m²/día}."""
            dt_h = est.intervalo_minutos / 60.0
            dias = est.obtener_columna_por_dia("Solar Rad")   # {date: [floats]}
            e_mes = {}
            for d, vs in dias.items():
                e_mes.setdefault((d.year, d.month), []).append(
                    sum(v * dt_h for v in vs) / 1000.0)
            return {k: _media(v) for k, v in e_mes.items()}

        def _lluvia_total_mes(est):
            """Suma acumulada de lluvia por mes → {(yr,mo): mm_mes}."""
            raw = est.obtener_columna_por_mes("Rain")
            return {k: sum(vs) for k, vs in raw.items()}

        # ── Calcular métricas por variable ────────────────────────────
        print("  Calculando métricas inter-estacionales (EEP vs UES)...")
        resultados = {}
        for col, label, unit in VARS_CFG:
            vid = col.replace(" ", "_")

            # Obtener series alineadas por mes según variable
            if col == "Solar Rad":
                eep_dict = _e_solar_por_mes(self.eep) if self.eep else {}
                ues_dict = _e_solar_por_mes(self.ues) if self.ues else {}
                claves   = sorted(set(eep_dict) & set(ues_dict))
                eep_means = [eep_dict[k] for k in claves]
                ues_means = [ues_dict[k] for k in claves]
            elif col == "Rain":
                eep_dict = _lluvia_total_mes(self.eep) if self.eep else {}
                ues_dict = _lluvia_total_mes(self.ues) if self.ues else {}
                claves   = sorted(set(eep_dict) & set(ues_dict))
                eep_means = [eep_dict[k] for k in claves]
                ues_means = [ues_dict[k] for k in claves]
            else:
                eep_mes = self.eep.obtener_columna_por_mes(col) if self.eep else {}
                ues_mes = self.ues.obtener_columna_por_mes(col) if self.ues else {}
                claves  = sorted(set(eep_mes) & set(ues_mes))
                eep_means = [_media(eep_mes[k]) for k in claves]
                ues_means = [_media(ues_mes[k]) for k in claves]

            if len(claves) < 3:
                continue
            mes_lbls  = [f"{MESES_CORTO[k[1]]}-{str(k[0])[-2:]}" for k in claves]

            n    = len(eep_means)
            mae  = _mae(eep_means, ues_means)
            mse  = _mse(eep_means, ues_means)
            rmse, n_bab = _bab_sqrt(mse)
            mape = _mape(eep_means, ues_means)
            cov  = _cov(eep_means, ues_means)
            r    = _pearson(eep_means, ues_means)
            r2   = r * r if not _math.isnan(r) else float('nan')
            r_lbl, r_col = _interp_r(r)

            resultados[vid] = {
                "label": label, "unit": unit, "n": n,
                "mae":  round(mae,  5),
                "mse":  round(mse,  5),
                "rmse": round(rmse, 5),
                "n_bab": n_bab,
                "mape": round(mape, 3) if not _math.isnan(mape) else None,
                "cov":  round(cov,  4),
                "r":    round(r,    6) if not _math.isnan(r)    else None,
                "r2":   round(r2,   6) if not _math.isnan(r2)   else None,
                "r_lbl": r_lbl, "r_col": r_col,
                "meses":    mes_lbls,
                "eep_vals": [round(v, 4) for v in eep_means],
                "ues_vals": [round(v, 4) for v in ues_means],
            }
            print(f"    {col}: n={n}, MAE={mae:.3f}, RMSE={rmse:.3f} ({n_bab} iter Bab), r={r:.4f}")

        data_json = json.dumps(resultados, ensure_ascii=False)
        first_vid = list(resultados.keys())[0] if resultados else ""
        var_tabs  = "".join(
            f'<button class="vtab{"  active" if i==0 else ""}" '
            f'onclick="selV(\'{col.replace(" ","_")}\',this)">{label}</button>'
            for i, (col, label, _) in enumerate(VARS_CFG) if col.replace(" ","_") in resultados
        )

        FONDO="#0d1b2a"; PANEL="#1a2f4a"; GRID="#243b55"; TEXTO="#e8f0fe"; DIM="#7a9cbd"

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Comparación Inter-estacional — Fase IV</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js" charset="utf-8"></script>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{FONDO};color:{TEXTO};font-family:'Segoe UI',Arial,sans-serif;font-size:14px}}
.hdr{{background:linear-gradient(135deg,#0a1525,#1a2f4a);padding:1.3rem 1.6rem;border-bottom:1px solid {GRID}}}
.badge{{display:inline-block;background:rgba(0,168,224,.15);border:1px solid rgba(0,168,224,.4);
        color:#00a8e0;padding:.15rem .65rem;border-radius:20px;font-size:.72rem;font-weight:700;
        letter-spacing:.08em;text-transform:uppercase;margin-bottom:.45rem}}
.hdr h1{{font-size:1.22rem;font-weight:700}}
.hdr p{{color:{DIM};font-size:.83rem;margin-top:.25rem}}
.main{{max-width:1250px;margin:0 auto;padding:1.4rem 1rem 3rem}}
.sec-lbl{{font-size:.74rem;color:{DIM};text-transform:uppercase;letter-spacing:.09em;margin-bottom:.35rem}}
.tab-row{{display:flex;flex-wrap:wrap;gap:.35rem;margin-bottom:1.1rem}}
.vtab{{background:#1a2f4a;border:1px solid {GRID};color:{DIM};padding:.3rem .9rem;
       border-radius:6px;cursor:pointer;font-size:.82rem;transition:all .15s}}
.vtab.active{{background:#00a8e0;border-color:#00a8e0;color:#0d1b2a;font-weight:700}}
.vtab:hover:not(.active){{border-color:#00a8e0;color:#00a8e0}}
/* Métricas cards */
.metrics-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(165px,1fr));
               gap:.7rem;margin-bottom:1.2rem}}
.mcard{{background:{PANEL};border:1px solid {GRID};border-radius:9px;padding:.75rem 1rem}}
.mcard .lbl{{font-size:.73rem;color:{DIM};text-transform:uppercase;letter-spacing:.07em}}
.mcard .val{{font-size:1.32rem;font-weight:700;color:{TEXTO};margin:.2rem 0 .1rem}}
.mcard .sub{{font-size:.72rem;color:{DIM}}}
.mcard.highlight{{border-color:#00a8e0;box-shadow:0 0 0 1px rgba(0,168,224,.25)}}
/* Intepretación badge */
.r-badge{{display:inline-block;padding:.18rem .7rem;border-radius:20px;
          font-size:.77rem;font-weight:700;border:1px solid;margin-left:.5rem}}
/* RMSE nota */
.bab-note{{background:rgba(0,168,224,.07);border:1px solid rgba(0,168,224,.25);
           border-radius:7px;padding:.55rem .9rem;font-size:.8rem;color:{DIM};margin-bottom:1.2rem}}
.bab-note strong{{color:#00a8e0}}
/* Charts */
.charts-row{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-bottom:1.4rem}}
.chart-box{{background:{PANEL};border:1px solid {GRID};border-radius:10px;padding:.7rem}}
@media(max-width:760px){{.charts-row{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<div class="hdr">
  <div class="badge">Fase IV · Comparación Inter-estacional</div>
  <h1>📐 Métricas de error y correlación — 7GT-EEP vs 7GT-UES</h1>
  <p>MAE · MSE · RMSE (Método Babilónico) · MAPE · Covarianza · Pearson r · R² — medias mensuales alineadas</p>
</div>
<div class="main">
  <div class="sec-lbl">Variable meteorológica</div>
  <div class="tab-row">{var_tabs}</div>

  <div id="metrics-row" class="metrics-grid"></div>
  <div id="bab-note" class="bab-note"></div>
  <div class="charts-row">
    <div class="chart-box"><div id="chart-ts" style="height:300px"></div></div>
    <div class="chart-box"><div id="chart-sc" style="height:300px"></div></div>
  </div>
</div>

<script>
const D = {data_json};
const CFG = {{responsive:true,displayModeBar:false}};
const LB = {{
  paper_bgcolor:'{FONDO}',plot_bgcolor:'{PANEL}',
  font:{{color:'{TEXTO}',family:'Segoe UI,Arial,sans-serif',size:11}},
  margin:{{l:55,r:15,t:38,b:50}},
  hovermode:'x',
  xaxis:{{gridcolor:'{GRID}',zerolinecolor:'{GRID}',linecolor:'{GRID}',tickangle:-30}},
  yaxis:{{gridcolor:'{GRID}',zerolinecolor:'{GRID}',linecolor:'{GRID}'}},
  legend:{{bgcolor:'rgba(0,0,0,0)',borderwidth:0,orientation:'h',y:1.08}},
}};

let cur = '{first_vid}';

function fmt(v, d=3){{
  if(v===null||v===undefined||isNaN(v)) return '—';
  return Number(v).toFixed(d);
}}

function render(){{
  const vd = D[cur];
  if(!vd) return;

  // ── Metric cards ─────────────────────────────────
  const rBadge = vd.r!==null
    ? `<span class="r-badge" style="color:${{vd.r_col}};border-color:${{vd.r_col}}">${{vd.r_lbl}}</span>`
    : '';
  document.getElementById('metrics-row').innerHTML = `
    <div class="mcard"><div class="lbl">n meses</div>
      <div class="val">${{vd.n}}</div>
      <div class="sub">medias mensuales alineadas</div></div>
    <div class="mcard"><div class="lbl">MAE</div>
      <div class="val">${{fmt(vd.mae)}} ${{vd.unit}}</div>
      <div class="sub">Error absoluto medio</div></div>
    <div class="mcard"><div class="lbl">MSE</div>
      <div class="val">${{fmt(vd.mse)}} ${{vd.unit}}²</div>
      <div class="sub">Error cuadrático medio</div></div>
    <div class="mcard highlight"><div class="lbl">RMSE</div>
      <div class="val">${{fmt(vd.rmse)}} ${{vd.unit}}</div>
      <div class="sub">√MSE — Método Babilónico (${{vd.n_bab}} iter.)</div></div>
    <div class="mcard"><div class="lbl">MAPE</div>
      <div class="val">${{vd.mape!==null ? fmt(vd.mape,2)+'%' : '—'}}</div>
      <div class="sub">Error porcentual absoluto</div></div>
    <div class="mcard"><div class="lbl">Covarianza</div>
      <div class="val">${{fmt(vd.cov,4)}}</div>
      <div class="sub">Cov(EEP,UES) muestral</div></div>
    <div class="mcard highlight"><div class="lbl">Pearson r ${{rBadge}}</div>
      <div class="val">${{fmt(vd.r,4)}}</div>
      <div class="sub">Correlación lineal</div></div>
    <div class="mcard"><div class="lbl">R² = r²</div>
      <div class="val">${{fmt(vd.r2,4)}}</div>
      <div class="sub">Coef. determinación</div></div>`;

  document.getElementById('bab-note').innerHTML =
    `<strong>RMSE mediante Método Babilónico:</strong> ` +
    `x₀ = MSE/2 = ${{fmt(vd.mse/2,4)}} → convergió en <strong>${{vd.n_bab}}</strong> iteraciones → ` +
    `√${{fmt(vd.mse,5)}} = <strong>${{fmt(vd.rmse,5)}} ${{vd.unit}}</strong>. ` +
    `La fórmula xₙ₊₁ = (xₙ + S/xₙ)/2 es idéntica algebraicamente a Newton-Raphson con f(x)=x²−S.`;

  // ── Serie temporal ────────────────────────────────
  const tsLayout = Object.assign({{}},LB,{{
    title:{{text:`${{vd.label}} — Media mensual`,font:{{size:12}},x:0.02}},
    xaxis:Object.assign({{}},LB.xaxis,{{title:'Mes'}}),
    yaxis:Object.assign({{}},LB.yaxis,{{title:`${{vd.unit}}`}}),
  }});
  Plotly.react('chart-ts',[
    {{type:'scatter',mode:'lines+markers',name:'EEP',
      x:vd.meses,y:vd.eep_vals,
      line:{{color:'#00a8e0',width:2}},marker:{{size:5}},
      hoverlabel:{{bgcolor:'#00a8e0',bordercolor:'#00a8e0',font:{{color:'#fff',size:12}}}},
      hovertemplate:'EEP %{{x}}: %{{y:.3f}} ${{vd.unit}}<extra></extra>'}},
    {{type:'scatter',mode:'lines+markers',name:'UES',
      x:vd.meses,y:vd.ues_vals,
      line:{{color:'#ff7f0e',width:2}},marker:{{size:5}},
      hoverlabel:{{bgcolor:'#ff7f0e',bordercolor:'#ff7f0e',font:{{color:'#fff',size:12}}}},
      hovertemplate:'UES %{{x}}: %{{y:.3f}} ${{vd.unit}}<extra></extra>'}},
  ], tsLayout, CFG);

  // ── Dispersión EEP vs UES ─────────────────────────
  const allV = [...vd.eep_vals,...vd.ues_vals].filter(v=>v!==null);
  const mn = Math.min(...allV)*0.98, mx = Math.max(...allV)*1.02;
  const scLayout = Object.assign({{}},LB,{{
    title:{{text:`Dispersión EEP vs UES (r = ${{fmt(vd.r,4)}})`,font:{{size:12}},x:0.02}},
    xaxis:Object.assign({{}},LB.xaxis,{{title:`EEP [${{vd.unit}}]`,tickangle:0,range:[mn,mx]}}),
    yaxis:Object.assign({{}},LB.yaxis,{{title:`UES [${{vd.unit}}]`,range:[mn,mx]}}),
    shapes:[{{type:'line',x0:mn,y0:mn,x1:mx,y1:mx,
              line:{{color:'#555',dash:'dot',width:1}}}}],
  }});
  Plotly.react('chart-sc',[
    {{type:'scatter',mode:'markers',name:'Meses',
      x:vd.eep_vals,y:vd.ues_vals,text:vd.meses,
      marker:{{color:'#ffd740',size:7,opacity:0.85}},
      hoverlabel:{{bgcolor:'#c8a800',bordercolor:'#ffd740',font:{{color:'#fff',size:12}}}},
      hovertemplate:'%{{text}}<br>EEP:%{{x:.3f}} → UES:%{{y:.3f}}<extra></extra>'}},
  ], scLayout, CFG);
}}

function selV(v,btn){{
  cur=v;
  document.querySelectorAll('.vtab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  render();
}}

render();
</script>
</body>
</html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as fh:
                fh.write(html)
            print(f"💾 Comparación inter-estacional guardada: {os.path.basename(guardar_en)}")
        return html

    # ─────────────────────────────────────────────────────────────────
    # FASE IV — 5j. ESTADÍSTICAS MENSUALES
    # ─────────────────────────────────────────────────────────────────
    def panel_estadisticas_mensuales(self, guardar_en: str = None) -> str:
        """
        Barras de media mensual ±1σ, líneas max/min, marcadores P10/P90.
        Referencia: GraficoMensual._grafico_estadisticas_mensuales en
        TAREA_FINAL_ANN/modulo_graficos.py
        """
        import json, math as _math
        from Estadistica import Estadistica

        VARS_CFG = [
            ("Temp",           "Temperatura",         "°C",   "#00a8e0"),
            ("Hum",            "Humedad relativa",    "%",    "#4fc3f7"),
            ("Avg Wind Speed", "Vel. viento prom.",   "km/h", "#ab47bc"),
            ("Solar Rad",      "Radiación solar",     "W/m²", "#ffd740"),
            ("Barometer",      "Presión barométrica", "hPa",  "#69f0ae"),
            ("Rain",           "Lluvia",              "mm",   "#26c6da"),
        ]
        ESTS = []
        if self.eep: ESTS.append(("EEP", "7GT-EEP", self.eep))
        if self.ues: ESTS.append(("UES", "7GT-UES", self.ues))
        MESES_LBL = ["Ene","Feb","Mar","Abr","May","Jun",
                     "Jul","Ago","Sep","Oct","Nov","Dic"]

        def _pct(sorted_lst, p):
            n = len(sorted_lst)
            if n == 0: return 0.0
            L = (p / 100.0) * (n - 1)
            lo = int(L); hi = min(lo + 1, n - 1)
            return sorted_lst[lo] + (L - lo) * (sorted_lst[hi] - sorted_lst[lo])

        print("  Calculando estadísticas mensuales (media ±σ, P10/P90, max/min)...")
        all_data = {}
        for col, label, unit, color in VARS_CFG:
            vid = col.replace(" ", "_")
            all_data[vid] = {"label": label, "unit": unit, "color": color, "est": {}}
            for eid, ename, est in ESTS:
                datos_mes = est.obtener_columna_por_mes(col)
                meses_out = []
                for mo in range(1, 13):
                    # Agrupa todos los años para ese mes
                    vals = []
                    for (yr, m), vs in datos_mes.items():
                        if m == mo: vals.extend(vs)
                    if len(vals) < 5:
                        meses_out.append(None)
                        continue
                    e = Estadistica(vals)
                    mu  = e.media()
                    e.ordenar(verbose=False)
                    sig = e.desviacion_estandar_optimizada()
                    mn_v, mx_v = e.minimo_maximo()
                    s_lst = sorted(vals)
                    meses_out.append({
                        "n":   len(vals),
                        "mu":  round(mu,  3),
                        "sig": round(sig, 3),
                        "min": round(mn_v, 3),
                        "max": round(mx_v, 3),
                        "p10": round(_pct(s_lst, 10), 3),
                        "p90": round(_pct(s_lst, 90), 3),
                    })
                all_data[vid]["est"][eid] = {"ename": ename, "meses": meses_out}
                n_meses = sum(1 for m in meses_out if m is not None)
                print(f"    {eid} {col}: {n_meses} meses con datos")

        data_json = json.dumps(all_data, ensure_ascii=False)
        first_vid = VARS_CFG[0][0].replace(" ", "_")
        first_eid = ESTS[0][0] if ESTS else "EEP"

        var_tabs = "".join(
            f'<button class="vtab{"  active" if i==0 else ""}" '
            f'onclick="selV(\'{col.replace(" ","_")}\',this)">{label}</button>'
            for i, (col, label, _, _c) in enumerate(VARS_CFG)
        )
        est_tabs = "".join(
            f'<button class="etab{"  active" if i==0 else ""}" '
            f'onclick="selE(\'{eid}\',this)">{eid}</button>'
            for i, (eid, *_) in enumerate(ESTS)
        )

        FONDO="#0d1b2a"; PANEL="#1a2f4a"; GRID="#243b55"; TEXTO="#e8f0fe"; DIM="#7a9cbd"

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Estadísticas Mensuales — Fase IV</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js" charset="utf-8"></script>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{FONDO};color:{TEXTO};font-family:'Segoe UI',Arial,sans-serif;font-size:14px}}
.hdr{{background:linear-gradient(135deg,#0a1525,#1a2f4a);padding:1.3rem 1.6rem;border-bottom:1px solid {GRID}}}
.badge{{display:inline-block;background:rgba(0,168,224,.15);border:1px solid rgba(0,168,224,.4);
        color:#00a8e0;padding:.15rem .65rem;border-radius:20px;font-size:.72rem;font-weight:700;
        letter-spacing:.08em;text-transform:uppercase;margin-bottom:.45rem}}
.hdr h1{{font-size:1.22rem;font-weight:700}}
.hdr p{{color:{DIM};font-size:.83rem;margin-top:.25rem}}
.main{{max-width:1250px;margin:0 auto;padding:1.4rem 1rem 3rem}}
.sec-lbl{{font-size:.74rem;color:{DIM};text-transform:uppercase;letter-spacing:.09em;margin-bottom:.35rem}}
.tab-row{{display:flex;flex-wrap:wrap;gap:.35rem;margin-bottom:.8rem}}
.vtab{{background:#1a2f4a;border:1px solid {GRID};color:{DIM};padding:.3rem .9rem;
       border-radius:6px;cursor:pointer;font-size:.82rem;transition:all .15s}}
.vtab.active{{background:#00a8e0;border-color:#00a8e0;color:#0d1b2a;font-weight:700}}
.vtab:hover:not(.active){{border-color:#00a8e0;color:#00a8e0}}
.etab{{background:#1a2f4a;border:1px solid {GRID};color:{DIM};padding:.3rem .9rem;
       border-radius:6px;cursor:pointer;font-size:.82rem;transition:all .15s}}
.etab.active{{background:#ff7f0e;border-color:#ff7f0e;color:#0d1b2a;font-weight:700}}
.etab:hover:not(.active){{border-color:#ff7f0e;color:#ff7f0e}}
.chip-row{{display:flex;gap:.5rem;flex-wrap:wrap;margin-bottom:1rem}}
.chip{{background:{PANEL};border:1px solid {GRID};border-radius:6px;
       padding:.2rem .65rem;color:{DIM};font-size:.78rem}}
.chip strong{{color:{TEXTO}}}
.chart-box{{background:{PANEL};border:1px solid {GRID};border-radius:10px;
            padding:.8rem;margin-bottom:1rem}}
.tbl-wrap{{background:{PANEL};border:1px solid {GRID};border-radius:10px;overflow:hidden}}
.tbl-head{{display:flex;justify-content:space-between;align-items:center;
           padding:.55rem 1rem;border-bottom:1px solid {GRID}}}
.tbl-head span{{font-size:.82rem;font-weight:700;color:{TEXTO}}}
.tgl{{background:none;border:1px solid {GRID};color:{DIM};padding:.18rem .55rem;
      border-radius:5px;cursor:pointer;font-size:.74rem}}
.tbl-body{{overflow-x:auto}}
table{{width:100%;border-collapse:collapse;font-size:.79rem}}
thead th{{background:#0d1b2a;color:{DIM};font-weight:600;padding:.38rem .7rem;
           text-align:right;border-bottom:1px solid {GRID};white-space:nowrap}}
thead th:first-child{{text-align:center}}
tbody tr:nth-child(even){{background:rgba(0,0,0,.1)}}
td{{padding:.3rem .7rem;text-align:right;color:#9ab1cc;
    border-bottom:1px solid rgba(36,59,85,.3);font-family:'Consolas',monospace;white-space:nowrap}}
td:first-child{{text-align:center;color:{TEXTO};font-family:inherit;font-weight:600}}
.hidden{{display:none}}
</style>
</head>
<body>
<div class="hdr">
  <div class="badge">Fase IV · Estadísticas Mensuales</div>
  <h1>📅 Variabilidad mensual — Media ±1σ · P10/P90 · Max/Min</h1>
  <p>Barras: media mensual (todos los años agregados) · Bigotes: ±1σ · Envolvente: P10–P90 · Marcadores: máx/mín · 7GT-EEP &amp; 7GT-UES</p>
</div>
<div class="main">
  <div class="sec-lbl">Variable</div>
  <div class="tab-row">{var_tabs}</div>
  <div class="sec-lbl">Estación</div>
  <div class="tab-row">{est_tabs}</div>
  <div id="chips" class="chip-row"></div>
  <div class="chart-box"><div id="chart-main" style="height:370px"></div></div>
  <div class="tbl-wrap">
    <div class="tbl-head">
      <span>📋 Tabla de estadísticas por mes</span>
      <button class="tgl" onclick="toggleTbl(this)">▼ Expandir</button>
    </div>
    <div id="tbl-body" class="tbl-body hidden">
      <table>
        <thead><tr>
          <th style="text-align:center">Mes</th>
          <th>n</th><th>Media (μ)</th><th>σ</th>
          <th>P10</th><th>P90</th><th>Mínimo</th><th>Máximo</th>
        </tr></thead>
        <tbody id="tbl-tbody"></tbody>
      </table>
    </div>
  </div>
</div>
<script>
const D = {data_json};
const MESES = ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
const CFG = {{responsive:true,displayModeBar:false}};
const LB  = {{
  paper_bgcolor:'{FONDO}',plot_bgcolor:'{PANEL}',
  font:{{color:'{TEXTO}',family:'Segoe UI,Arial,sans-serif',size:11}},
  margin:{{l:62,r:20,t:40,b:50}},
  hovermode:'x',
  xaxis:{{gridcolor:'{GRID}',zerolinecolor:'{GRID}',linecolor:'{GRID}'}},
  yaxis:{{gridcolor:'{GRID}',zerolinecolor:'{GRID}',linecolor:'{GRID}'}},
  legend:{{bgcolor:'rgba(0,0,0,0)',orientation:'h',y:1.10}},
}};

let curV='{first_vid}', curE='{first_eid}';

function render(){{
  const vd = D[curV]; if(!vd) return;
  const ed = vd.est[curE]; if(!ed) return;
  const meses = ed.meses;
  const color = vd.color;
  const lbls=[], mus=[], sigs=[], mns=[], mxs=[], p10s=[], p90s=[], ns=[];
  for(let i=0;i<12;i++){{
    const m=meses[i];
    if(!m){{lbls.push(MESES[i]); mus.push(null);sigs.push(null);mns.push(null);mxs.push(null);p10s.push(null);p90s.push(null);ns.push(0);continue;}}
    lbls.push(MESES[i]); mus.push(m.mu); sigs.push(m.sig);
    mns.push(m.min); mxs.push(m.max); p10s.push(m.p10); p90s.push(m.p90); ns.push(m.n);
  }}
  const yErrP = sigs.map(s=>s);
  const yErrN = sigs.map(s=>s);
  const traces=[
    // Barras media
    {{type:'bar',name:'Media μ',x:lbls,y:mus,
      marker:{{color:color,opacity:0.78,line:{{color:'{FONDO}',width:.5}}}},
      error_y:{{type:'data',symmetric:true,array:yErrP,arrayminus:yErrN,
                color:'rgba(255,255,255,0.5)',thickness:1.5,width:4,visible:true}},
      hoverlabel:{{bgcolor:color,bordercolor:color,font:{{color:'#fff',size:12}}}},
      hovertemplate:'<b>%{{x}}</b><br>μ = %{{y:.3f}}<extra></extra>'}},
    // Línea máximo
    {{type:'scatter',name:'Máximo',x:lbls,y:mxs,mode:'lines+markers',
      line:{{color:'#ff5252',width:1.8,dash:'dot'}},marker:{{symbol:'triangle-up',size:7,color:'#ff5252'}},
      hoverlabel:{{bgcolor:'#ff5252',bordercolor:'#ff5252',font:{{color:'#fff',size:12}}}},
      hovertemplate:'Máx %{{x}}: %{{y:.3f}}<extra></extra>'}},
    // Línea mínimo
    {{type:'scatter',name:'Mínimo',x:lbls,y:mns,mode:'lines+markers',
      line:{{color:'#69f0ae',width:1.8,dash:'dot'}},marker:{{symbol:'triangle-down',size:7,color:'#69f0ae'}},
      hoverlabel:{{bgcolor:'#1b8f56',bordercolor:'#69f0ae',font:{{color:'#fff',size:12}}}},
      hovertemplate:'Mín %{{x}}: %{{y:.3f}}<extra></extra>'}},
    // P90 área superior
    {{type:'scatter',name:'P90',x:lbls,y:p90s,mode:'lines',
      line:{{color:'rgba(255,215,64,0.6)',width:1.2,dash:'dash'}},fill:'none',
      hoverlabel:{{bgcolor:'#c8a800',bordercolor:'#ffd740',font:{{color:'#fff',size:12}}}},
      hovertemplate:'P90 %{{x}}: %{{y:.3f}}<extra></extra>'}},
    // P10 área inferior
    {{type:'scatter',name:'P10',x:lbls,y:p10s,mode:'lines',
      line:{{color:'rgba(255,215,64,0.6)',width:1.2,dash:'dash'}},
      fill:'tonexty',fillcolor:'rgba(255,215,64,0.06)',
      hoverlabel:{{bgcolor:'#c8a800',bordercolor:'#ffd740',font:{{color:'#fff',size:12}}}},
      hovertemplate:'P10 %{{x}}: %{{y:.3f}}<extra></extra>'}},
  ];
  const lay=Object.assign({{}},LB,{{
    title:{{text:`${{vd.label}} — ${{ed.ename}} · Media mensual (todos los años)`,
            font:{{size:12}},x:0.01}},
    yaxis:Object.assign({{}},LB.yaxis,{{title:`${{vd.unit}}`}}),
    bargap:0.35,
  }});
  Plotly.react('chart-main',traces,lay,CFG);

  // Chips
  const validMeses=meses.filter(m=>m);
  const allMu=validMeses.map(m=>m.mu);
  const muMax=Math.max(...allMu), muMin=Math.min(...allMu);
  const mesMuMax=MESES[meses.findIndex(m=>m&&m.mu===muMax)];
  const mesMuMin=MESES[meses.findIndex(m=>m&&m.mu===muMin)];
  const nTotal=validMeses.reduce((a,m)=>a+m.n,0);
  document.getElementById('chips').innerHTML=`
    <div class="chip">n total: <strong>${{nTotal.toLocaleString('es')}}</strong></div>
    <div class="chip">Mes más alto: <strong>${{mesMuMax}} (${{muMax.toFixed(2)}} ${{vd.unit}})</strong></div>
    <div class="chip">Mes más bajo: <strong>${{mesMuMin}} (${{muMin.toFixed(2)}} ${{vd.unit}})</strong></div>
    <div class="chip">Rango mensual: <strong>${{(muMax-muMin).toFixed(2)}} ${{vd.unit}}</strong></div>`;

  // Tabla
  const tb=document.getElementById('tbl-tbody');
  tb.innerHTML='';
  for(let i=0;i<12;i++){{
    const m=meses[i];
    const tr=document.createElement('tr');
    if(!m){{
      tr.innerHTML=`<td>${{MESES[i]}}</td><td colspan="7" style="text-align:center;color:{DIM}">Sin datos</td>`;
    }}else{{
      tr.innerHTML=`<td>${{MESES[i]}}</td>
        <td>${{m.n.toLocaleString('es')}}</td>
        <td>${{Number(m.mu).toFixed(3)}}</td>
        <td>${{Number(m.sig).toFixed(3)}}</td>
        <td>${{Number(m.p10).toFixed(3)}}</td>
        <td>${{Number(m.p90).toFixed(3)}}</td>
        <td>${{Number(m.min).toFixed(3)}}</td>
        <td>${{Number(m.max).toFixed(3)}}</td>`;
    }}
    tb.appendChild(tr);
  }}
}}

function selV(v,btn){{
  curV=v;
  document.querySelectorAll('.vtab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active'); render();
}}
function selE(e,btn){{
  curE=e;
  document.querySelectorAll('.etab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active'); render();
}}
function toggleTbl(btn){{
  const el=document.getElementById('tbl-body');
  const h=el.classList.toggle('hidden');
  btn.textContent=h?'▼ Expandir':'▲ Contraer';
}}
render();
</script>
</body>
</html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as fh:
                fh.write(html)
            print(f"💾 Estadísticas mensuales guardadas: {os.path.basename(guardar_en)}")
        return html

    def panel_metodos_numericos(self, guardar_en: str = None) -> str:
        """
        Panel Fase IV — Convergencia iterativa de √(σ²).
        Muestra el Método Babilónico y Newton-Raphson calculando la
        desviación estándar de 6 variables meteorológicas, con tabla
        de convergencia y gráfico de error relativo por iteración.
        """
        import json, math as _math
        from Estadistica import Estadistica

        VARS_CONFIG = [
            ("Temp",           "Temperatura ext.",    "°C"),
            ("Hum",            "Humedad relativa",    "%"),
            ("Avg Wind Speed", "Vel. viento prom.",   "km/h"),
            ("Solar Rad",      "Radiación solar",     "W/m²"),
            ("Barometer",      "Presión barométrica", "hPa"),
            ("Rain",           "Lluvia",              "mm"),
        ]

        ESTACIONES_CFG = []
        if self.eep:
            ESTACIONES_CFG.append(("EEP", "7GT-EEP — San Luis Talpa",   self.eep))
        if self.ues:
            ESTACIONES_CFG.append(("UES", "7GT-UES — Univ. El Salvador", self.ues))

        # ── Calcular datos de convergencia ─────────────────────────────────
        datos: dict = {}
        for col, label, unit in VARS_CONFIG:
            vid = col.replace(" ", "_")
            datos[vid] = {"label": label, "unit": unit, "est": {}}
            for eid, ename, est in ESTACIONES_CFG:
                vals = est.obtener_columna(col)
                if not vals:
                    continue
                e_obj = Estadistica(vals)
                var   = e_obj.varianza(muestral=False)
                if var <= 0:
                    continue
                sigma_ref        = _math.sqrt(var)
                sigma_bab, i_bab = e_obj.raiz_babilonica(var)
                sigma_nr,  i_nr  = e_obj.raiz_newton_raphson(var)
                datos[vid]["est"][eid] = {
                    "ename":     ename,
                    "n":         len(vals),
                    "varianza":  round(var, 6),
                    "sigma_ref": round(sigma_ref,        8),
                    "sigma_bab": round(sigma_bab or 0.0, 8),
                    "sigma_nr":  round(sigma_nr  or 0.0, 8),
                    "n_bab":     len(i_bab),
                    "n_nr":      len(i_nr),
                    "iters_bab": [{"i": it["iter"],
                                   "xn":  round(it["xn"],        8),
                                   "err": round(it["error_rel"], 14)} for it in i_bab],
                    "iters_nr":  [{"i":  it["iter"],
                                   "xn":  round(it["xn"],        8),
                                   "err": round(it["error_rel"], 14),
                                   "fx":  round(it.get("fx", 0), 6)} for it in i_nr],
                }

        datos_json = json.dumps(datos, ensure_ascii=False)

        # ── Tabs HTML ──────────────────────────────────────────────────────
        var_tabs_html = "".join(
            f'<button class="vtab{"  active" if i == 0 else ""}" '
            f'onclick="selVar(\'{col.replace(" ","_")}\',this)">{label}</button>'
            for i, (col, label, _) in enumerate(VARS_CONFIG)
        )
        est_tabs_html = "".join(
            f'<button class="etab{"  active" if i == 0 else ""}" '
            f'onclick="selEst(\'{eid}\',this)">{eid} — {ename.split("—")[1].strip()}</button>'
            for i, (eid, ename, _) in enumerate(ESTACIONES_CFG)
        )
        first_vid = VARS_CONFIG[0][0].replace(" ", "_") if VARS_CONFIG else "Temp"
        first_eid = ESTACIONES_CFG[0][0] if ESTACIONES_CFG else "EEP"

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Métodos Numéricos — Convergencia √(σ²)</title>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0d1b2a;color:#e8f0fe;font-family:'Segoe UI',Arial,sans-serif;font-size:14px;line-height:1.6}}
.hdr{{background:linear-gradient(135deg,#0a1525,#1a2f4a);padding:1.4rem 1.6rem;border-bottom:1px solid #243b55}}
.hdr h1{{font-size:1.3rem;font-weight:700;display:flex;align-items:center;gap:.5rem}}
.hdr p{{color:#7a9cbd;font-size:.84rem;margin-top:.3rem}}
.badge{{display:inline-block;background:rgba(0,168,224,.15);border:1px solid rgba(0,168,224,.4);
        color:#00a8e0;padding:.15rem .65rem;border-radius:20px;font-size:.72rem;font-weight:700;
        letter-spacing:.08em;text-transform:uppercase;margin-bottom:.5rem}}
.main{{max-width:1100px;margin:0 auto;padding:1.6rem 1rem 4rem}}
.cards{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-bottom:1.8rem}}
@media(max-width:680px){{.cards{{grid-template-columns:1fr}}}}
.card{{background:#1a2f4a;border:1px solid #243b55;border-radius:10px;padding:1.1rem 1.3rem}}
.card h3{{font-size:.93rem;font-weight:700;margin-bottom:.6rem;display:flex;align-items:center;gap:.4rem}}
.card-bab h3{{color:#00a8e0}}.card-nr h3{{color:#ff7f0e}}.card-note h3{{color:#ffd700}}
.card p{{color:#9ab1cc;font-size:.83rem;line-height:1.65}}
.formula{{font-family:'Consolas','Fira Code',monospace;background:#0d1b2a;border:1px solid #243b55;
          border-radius:6px;padding:.5rem .9rem;margin:.5rem 0;font-size:.82rem;color:#e8f0fe;overflow-x:auto}}
.formula .v{{color:#00a8e0}}.formula .o{{color:#ffd700}}
code{{background:#0d1b2a;border:1px solid #243b55;border-radius:4px;padding:.1rem .35rem;
      font-family:'Consolas',monospace;font-size:.8rem;color:#e8f0fe}}
.sec-lbl{{font-size:.75rem;color:#7a9cbd;text-transform:uppercase;letter-spacing:.09em;margin-bottom:.4rem}}
.tab-row{{display:flex;flex-wrap:wrap;gap:.35rem;margin-bottom:.85rem}}
.vtab,.etab{{background:#1a2f4a;border:1px solid #243b55;color:#7a9cbd;padding:.3rem .85rem;
            border-radius:6px;cursor:pointer;font-size:.82rem;transition:background .18s,color .18s,border-color .18s}}
.vtab.active{{background:#00a8e0;border-color:#00a8e0;color:#0d1b2a;font-weight:700}}
.etab.active{{background:#ff7f0e;border-color:#ff7f0e;color:#0d1b2a;font-weight:700}}
.vtab:hover:not(.active){{border-color:#00a8e0;color:#00a8e0}}
.etab:hover:not(.active){{border-color:#ff7f0e;color:#ff7f0e}}
.info-row{{display:flex;gap:.6rem;flex-wrap:wrap;margin-bottom:1rem}}
.chip{{background:#0d1b2a;border:1px solid #243b55;border-radius:6px;padding:.22rem .65rem;
       color:#7a9cbd;font-size:.8rem}}
.chip strong{{color:#e8f0fe}}
.result-grid{{display:grid;grid-template-columns:1fr 240px;gap:1.1rem;align-items:start;margin-bottom:1.1rem}}
@media(max-width:720px){{.result-grid{{grid-template-columns:1fr}}}}
.chart-box{{background:#1a2f4a;border:1px solid #243b55;border-radius:10px;padding:1rem}}
.chart-box canvas{{width:100%;height:auto;display:block}}
.chart-title{{font-size:.78rem;color:#7a9cbd;margin-bottom:.5rem;text-align:center}}
.legend{{display:flex;gap:1rem;justify-content:center;margin-top:.5rem;flex-wrap:wrap}}
.leg{{display:flex;align-items:center;gap:.3rem;font-size:.75rem;color:#9ab1cc}}
.dot{{width:9px;height:9px;border-radius:50%}}
.sum-box{{background:#1a2f4a;border:1px solid #243b55;border-radius:10px;padding:1rem}}
.sum-box h4{{font-size:.78rem;color:#7a9cbd;text-transform:uppercase;letter-spacing:.07em;
              border-bottom:1px solid #243b55;padding-bottom:.4rem;margin-bottom:.7rem}}
.srow{{display:flex;justify-content:space-between;align-items:baseline;
        padding:.28rem 0;border-bottom:1px solid rgba(36,59,85,.45);font-size:.8rem}}
.srow:last-child{{border:none}}
.slbl{{color:#7a9cbd}}.sval{{font-weight:600;font-family:'Consolas',monospace;font-size:.8rem}}
.sval.bab{{color:#00a8e0}}.sval.nr{{color:#ff7f0e}}.sval.ref{{color:#ffd700}}
.sval.good{{color:#00ff88;font-size:.74rem}}
.ibadge{{display:inline-block;background:rgba(0,168,224,.12);border:1px solid rgba(0,168,224,.3);
          color:#00a8e0;padding:.05rem .32rem;border-radius:10px;font-size:.69rem;margin-left:.3rem}}
.ibadge.nr{{background:rgba(255,127,14,.1);border-color:rgba(255,127,14,.3);color:#ff7f0e}}
.tbl-wrap{{background:#1a2f4a;border:1px solid #243b55;border-radius:10px;overflow:hidden;margin-bottom:2rem}}
.tbl-head{{display:flex;justify-content:space-between;align-items:center;
            padding:.65rem 1rem;border-bottom:1px solid #243b55}}
.tbl-head span{{font-size:.82rem;font-weight:700}}
.tgl{{background:none;border:1px solid #243b55;color:#7a9cbd;padding:.2rem .6rem;
      border-radius:5px;cursor:pointer;font-size:.75rem;transition:border-color .15s,color .15s}}
.tgl:hover{{border-color:#00a8e0;color:#00a8e0}}
.tbl-body{{overflow-x:auto}}
table{{width:100%;border-collapse:collapse;font-size:.78rem}}
thead th{{background:#0d1b2a;color:#7a9cbd;font-weight:600;padding:.42rem .7rem;
           text-align:right;border-bottom:1px solid #243b55;white-space:nowrap}}
thead th:first-child{{text-align:center}}
tbody tr:nth-child(even){{background:rgba(0,0,0,.12)}}
td{{padding:.35rem .7rem;text-align:right;color:#9ab1cc;border-bottom:1px solid rgba(36,59,85,.35);
    font-family:'Consolas',monospace;white-space:nowrap}}
td:first-child{{text-align:center;color:#7a9cbd;font-family:inherit}}
.bab-c{{color:#00a8e0}}.nr-c{{color:#ff7f0e}}.conv{{color:#00ff88}}
.hidden{{display:none}}
.no-data{{color:#7a9cbd;font-style:italic;padding:2rem;text-align:center;
           background:#1a2f4a;border:1px solid #243b55;border-radius:10px}}
</style>
</head>
<body>
<div class="hdr">
  <div class="badge">Fase IV · Métodos Numéricos</div>
  <h1>⚙️ Convergencia iterativa de √(σ²)</h1>
  <p>Cálculo de la desviación estándar mediante Método Babilónico y Newton-Raphson — 7GT-EEP &amp; 7GT-UES</p>
</div>
<div class="main">

<div class="cards">
  <div class="card card-bab">
    <h3>🏺 Método Babilónico <em style="font-size:.73rem;font-weight:400;color:#7a9cbd">(Herón de Alejandría, ~60 d.C.)</em></h3>
    <p>Aproxima √S partiendo de <strong>x₀ = S/2</strong> y promediando iterativamente x con S/x:</p>
    <div class="formula">x<sub>n+1</sub> &nbsp;=&nbsp; <span class="o">(</span>x<sub>n</sub> <span class="o">+</span> S / x<sub>n</sub><span class="o">)</span> / 2</div>
    <p>Convergencia <strong>cuadrática</strong>: los dígitos correctos se duplican en cada paso.
    Típicamente converge en 4–8 iteraciones para los rangos de σ² meteorológico.</p>
  </div>
  <div class="card card-nr">
    <h3>📐 Newton-Raphson <em style="font-size:.73rem;font-weight:400;color:#7a9cbd">(Isaac Newton, siglo XVII)</em></h3>
    <p>Lineariza <strong>f(x) = x² − S = 0</strong> con derivada <strong>f'(x) = 2x</strong>, partiendo de <strong>x₀ = 1</strong>:</p>
    <div class="formula">x<sub>n+1</sub> &nbsp;=&nbsp; x<sub>n</sub> <span class="o">−</span> f(x<sub>n</sub>) / f'(x<sub>n</sub>) &nbsp;=&nbsp; <span class="o">(</span>x<sub>n</sub> <span class="o">+</span> S / x<sub>n</sub><span class="o">)</span> / 2</div>
    <p>Algebraicamente idéntico al Babilónico, pero derivado analíticamente. El <strong>x₀ = 1</strong>
    diferente revela trayectorias de convergencia distintas, especialmente para σ² grandes
    (radiación solar: σ² ≈ 92 000 W²/m⁴).</p>
  </div>
  <div class="card card-note" style="grid-column:1/-1">
    <h3>💡 Equivalencia y criterio de parada</h3>
    <p>Ambos métodos producen la misma fórmula iterativa: <code>(xₙ + S/xₙ) / 2</code>.
    La diferencia académica está en la <em>derivación</em> (geométrica vs analítica) y en la
    estimación inicial. El criterio de parada es
    <code>|xₙ₊₁ − xₙ| / |xₙ₊₁| &lt; 10⁻¹²</code>. El resultado se compara con
    <code>math.sqrt()</code> de Python (IEEE 754, doble precisión) como referencia.
    La diferencia típica es del orden de <strong>10⁻¹⁰</strong> — numéricamente idénticos
    a efectos prácticos.</p>
  </div>
</div>

<div style="margin-bottom:.5rem">
  <div class="sec-lbl">Variable meteorológica</div>
  <div class="tab-row" id="vt">{var_tabs_html}</div>
</div>
<div style="margin-bottom:1.3rem">
  <div class="sec-lbl">Estación</div>
  <div class="tab-row" id="et">{est_tabs_html}</div>
</div>

<div id="ca"></div>
</div>

<script>
const D = {datos_json};
let V = '{first_vid}', E = '{first_eid}';

function selVar(v,btn) {{
  V=v;
  document.querySelectorAll('.vtab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  render();
}}
function selEst(e,btn) {{
  E=e;
  document.querySelectorAll('.etab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  render();
}}

function fe(v,d){{
  if(v==null||isNaN(v)) return '—';
  if(v===0) return '0';
  if(Math.abs(v)<1e-9) return v.toExponential(2);
  return Number(v).toFixed(d||8);
}}
function fs(v){{
  if(v==null||isNaN(v)||v===0) return '0';
  if(Math.abs(v)<1e-6) return v.toExponential(2);
  return v.toPrecision(4);
}}
function sup(n){{
  const m={{'0':'⁰','1':'¹','2':'²','3':'³','4':'⁴','5':'⁵',
             '6':'⁶','7':'⁷','8':'⁸','9':'⁹','-':'⁻'}};
  return String(n).split('').map(c=>m[c]||c).join('');
}}

function drawChart(canvas,ibab,inr){{
  const ctx=canvas.getContext('2d');
  const W=canvas.width, H=canvas.height;
  const ml=72,mr=18,mt=28,mb=46;
  const pw=W-ml-mr, ph=H-mt-mb;

  ctx.clearRect(0,0,W,H);

  const allE=[...ibab.map(x=>x.err),...inr.map(x=>x.err)].filter(e=>e>0);
  if(!allE.length)return;
  const maxLog=Math.ceil(Math.log10(Math.max(...allE)));
  const minLog=-13;
  const lRange=maxLog-minLog;
  const maxI=Math.max(ibab.length,inr.length);

  const xC=i=>ml+(i/Math.max(maxI,1))*pw;
  const yC=e=>{{
    if(e<=0)return mt+ph;
    const l=Math.log10(e);
    return mt+ph*(1-(l-minLog)/lRange);
  }};

  // grid
  ctx.lineWidth=0.6; ctx.strokeStyle='#243b55';
  for(let l=minLog;l<=maxLog;l+=2){{
    const y=mt+ph*(1-(l-minLog)/lRange);
    if(y<mt||y>mt+ph)continue;
    ctx.beginPath();ctx.moveTo(ml,y);ctx.lineTo(ml+pw,y);ctx.stroke();
    ctx.fillStyle='#4a6080';ctx.font='9px Consolas,monospace';
    ctx.textAlign='right';
    ctx.fillText('10'+sup(l),ml-4,y+3.5);
  }}
  ctx.textAlign='center';
  for(let i=0;i<=maxI;i++){{
    const x=xC(i);
    ctx.beginPath();ctx.moveTo(x,mt);ctx.lineTo(x,mt+ph);ctx.stroke();
    if(i%Math.max(1,Math.floor(maxI/8))===0||i===maxI){{
      ctx.fillStyle='#4a6080';ctx.font='9px Consolas,monospace';
      ctx.fillText(i,x,mt+ph+14);
    }}
  }}

  // axes
  ctx.strokeStyle='#8899aa';ctx.lineWidth=1.2;
  ctx.beginPath();ctx.moveTo(ml,mt);ctx.lineTo(ml,mt+ph);ctx.lineTo(ml+pw,mt+ph);ctx.stroke();

  // labels
  ctx.fillStyle='#7a9cbd';ctx.font='10px Segoe UI,Arial';
  ctx.textAlign='center';ctx.fillText('Iteración',ml+pw/2,H-6);
  ctx.save();ctx.translate(11,mt+ph/2);ctx.rotate(-Math.PI/2);
  ctx.fillText('|Error relativo| (%)',0,0);ctx.restore();

  // tolerance line
  const ytol=yC(1e-10);
  if(ytol>=mt&&ytol<=mt+ph){{
    ctx.strokeStyle='rgba(0,255,136,.3)';ctx.lineWidth=1;ctx.setLineDash([4,3]);
    ctx.beginPath();ctx.moveTo(ml,ytol);ctx.lineTo(ml+pw,ytol);ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle='rgba(0,255,136,.6)';ctx.font='8px Consolas';
    ctx.textAlign='left';ctx.fillText('tol=10⁻¹⁰',ml+4,ytol-3);
  }}

  // Babilónico line
  ctx.strokeStyle='#00a8e0';ctx.lineWidth=2.2;ctx.setLineDash([]);
  ctx.beginPath();let first=true;
  ibab.forEach(pt=>{{
    if(pt.err<=0)return;
    const x=xC(pt.i),y=yC(pt.err);
    first?(ctx.moveTo(x,y),first=false):ctx.lineTo(x,y);
  }});
  ctx.stroke();
  ibab.forEach(pt=>{{
    if(pt.err<=0)return;
    ctx.fillStyle='#00a8e0';
    ctx.beginPath();ctx.arc(xC(pt.i),yC(pt.err),3.5,0,2*Math.PI);ctx.fill();
  }});

  // Newton-Raphson line
  ctx.strokeStyle='#ff7f0e';ctx.lineWidth=2.2;
  ctx.beginPath();first=true;
  inr.forEach(pt=>{{
    if(pt.err<=0)return;
    const x=xC(pt.i),y=yC(pt.err);
    first?(ctx.moveTo(x,y),first=false):ctx.lineTo(x,y);
  }});
  ctx.stroke();
  inr.forEach(pt=>{{
    if(pt.err<=0)return;
    ctx.fillStyle='#ff7f0e';
    ctx.beginPath();ctx.arc(xC(pt.i),yC(pt.err),3.5,0,2*Math.PI);ctx.fill();
  }});
  ctx.textAlign='left';
}}

function render(){{
  const ca=document.getElementById('ca');
  const vd=D[V];
  if(!vd){{ca.innerHTML='<div class="no-data">Sin datos para esta variable.</div>';return;}}
  const ed=vd.est[E];
  if(!ed){{ca.innerHTML='<div class="no-data">Sin datos para esta combinación.</div>';return;}}

  const ib=ed.iters_bab, ir=ed.iters_nr;
  const ref=ed.sigma_ref, sb=ed.sigma_bab, sn=ed.sigma_nr;
  const db=Math.abs(sb-ref), dn=Math.abs(sn-ref);
  const u=vd.unit;

  ca.innerHTML=`
<div class="info-row">
  <div class="chip">σ² = <strong>${{Number(ed.varianza).toFixed(4)}} ${{u}}²</strong></div>
  <div class="chip">n = <strong>${{ed.n.toLocaleString('es')}}</strong> obs.</div>
  <div class="chip">Bab. <strong style="color:#00a8e0">${{ed.n_bab}} iter.</strong></div>
  <div class="chip">NR <strong style="color:#ff7f0e">${{ed.n_nr}} iter.</strong></div>
  <div class="chip">x₀ Bab = <strong>σ²/2 = ${{Number(ed.varianza/2).toFixed(4)}}</strong></div>
  <div class="chip">x₀ NR = <strong>1.0</strong></div>
</div>
<div class="result-grid">
  <div class="chart-box">
    <div class="chart-title">Error relativo (%) vs Iteración &mdash; eje Y en escala log₁₀</div>
    <canvas id="cv" width="500" height="265"></canvas>
    <div class="legend">
      <div class="leg"><div class="dot" style="background:#00a8e0"></div>Babilónico (x₀=σ²/2)</div>
      <div class="leg"><div class="dot" style="background:#ff7f0e"></div>Newton-Raphson (x₀=1)</div>
      <div class="leg"><div class="dot" style="background:#00ff88;border-radius:2px;width:14px;height:3px"></div>Tol. 10⁻¹⁰</div>
    </div>
  </div>
  <div class="sum-box">
    <h4>Resultados</h4>
    <div class="srow"><span class="slbl">σ Babilónico</span>
      <span class="sval bab">${{fe(sb,6)}} ${{u}}<span class="ibadge">${{ed.n_bab}} it.</span></span></div>
    <div class="srow"><span class="slbl">σ Newton-Raphson</span>
      <span class="sval nr">${{fe(sn,6)}} ${{u}}<span class="ibadge nr">${{ed.n_nr}} it.</span></span></div>
    <div class="srow"><span class="slbl">σ Python (ref)</span>
      <span class="sval ref">${{fe(ref,6)}} ${{u}}</span></div>
    <div class="srow"><span class="slbl">Δ Bab vs ref</span>
      <span class="sval good">${{db.toExponential(2)}}</span></div>
    <div class="srow"><span class="slbl">Δ NR vs ref</span>
      <span class="sval good">${{dn.toExponential(2)}}</span></div>
  </div>
</div>
<div class="tbl-wrap">
  <div class="tbl-head">
    <span>📋 Tabla de convergencia</span>
    <button class="tgl" onclick="toggleT(this)">▼ Expandir</button>
  </div>
  <div class="tbl-body hidden">
    <table>
      <thead>
        <tr>
          <th style="text-align:center">Iter</th>
          <th colspan="2" style="color:#00a8e0">🏺 Babilónico</th>
          <th colspan="3" style="color:#ff7f0e">📐 Newton-Raphson</th>
        </tr>
        <tr>
          <th></th>
          <th>xₙ (Bab)</th><th>|Err| %</th>
          <th>xₙ (NR)</th><th>f(xₙ) = xₙ²−σ²</th><th>|Err| %</th>
        </tr>
      </thead>
      <tbody id="tb"></tbody>
    </table>
  </div>
</div>`;

  const canvas=document.getElementById('cv');
  if(canvas) drawChart(canvas,ib,ir);

  const tbody=document.getElementById('tb');
  const mi=Math.max(ib.length,ir.length);
  for(let i=0;i<mi;i++){{
    const b=ib[i],n=ir[i];
    const cb=b&&b.err<1e-10, cn=n&&n.err<1e-10;
    const tr=document.createElement('tr');
    tr.innerHTML=`
      <td>${{i+1}}</td>
      <td class="${{b?(cb?'conv':'bab-c'):''}}">${{b?fe(b.xn,8):'—'}}</td>
      <td class="${{b?(cb?'conv':'bab-c'):''}}">${{b?fs(b.err):'—'}}</td>
      <td class="${{n?(cn?'conv':'nr-c'):''}}">${{n?fe(n.xn,8):'—'}}</td>
      <td class="${{n?(cn?'conv':'nr-c'):''}}">${{n?fs(n.fx):'—'}}</td>
      <td class="${{n?(cn?'conv':'nr-c'):''}}">${{n?fs(n.err):'—'}}</td>`;
    tbody.appendChild(tr);
  }}
}}

function toggleT(btn){{
  const body=btn.closest('.tbl-wrap').querySelector('.tbl-body');
  const h=body.classList.toggle('hidden');
  btn.textContent=h?'▼ Expandir':'▲ Contraer';
}}

render();
</script>
</body>
</html>"""

        if guardar_en:
            os.makedirs(os.path.dirname(guardar_en) or ".", exist_ok=True)
            with open(guardar_en, "w", encoding="utf-8") as fh:
                fh.write(html)
            print(f"💾 Métodos Numéricos guardado: {os.path.basename(guardar_en)}")
        return html

    @staticmethod
    def _aplicar_hover_colors(fig: go.Figure) -> None:
        """Asigna hoverlabel coloreado a cada trazo según su propio color.

        Extrae el color de la línea o del marcador del trazo y lo usa como
        fondo del tooltip, con texto blanco — así el hover siempre contrasta
        con el color de la variable/estación en lugar de usar un gris genérico.
        """
        for trace in fig.data:
            if getattr(trace, 'type', None) == 'barpolar':
                continue  # hoverlabel ya configurado con color de estación
            color = None
            # (1) Color de línea — Scatter, go.Box (line_color)
            try:
                c = trace.line.color
                if isinstance(c, str) and (c.startswith('#') or c.startswith('rgb')):
                    color = c
            except Exception:
                pass
            # (2) Color de marcador — Histogram, Bar, Box (marker.color)
            if not color:
                try:
                    c = trace.marker.color
                    if isinstance(c, str) and (c.startswith('#') or c.startswith('rgb')):
                        color = c
                except Exception:
                    pass
            if color:
                trace.update(hoverlabel=dict(
                    bgcolor=color,
                    font=dict(color='#ffffff', size=12),
                    bordercolor=color,
                    namelength=-1,
                ))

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
        self._aplicar_hover_colors(fig)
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

    ues = MeteoWeatherLink("7GT-UES", 13.7179, -89.2018, 5)
    ues.cargar_csv_procesado(CSV_UES_INTERP)

    # ── Inicializar generador de gráficos ───────────────────
    graf = GraficosMeteoro(eep=eep, ues=ues)

    CARPETA_OUT = os.path.join(CARPETA, "graficos")

    # ── Variables de series temporales ───────────────────────
    VARS_SERIE = [
        ("Temp",            24),
        ("Hum",             24),
        ("Barometer",       48),
        ("Avg Wind Speed",  24),
        ("Rain",            48),
        ("Solar Rad",       24),
        ("ET",              48),
        ("Dew Point",       24),
        ("Heat Index",      24),
    ]

    # =========================================================
    # Paneles por estación: se generan versiones _EEP y _UES
    # =========================================================
    for est_clave, est_obj, est_sufijo in [
        ("eep", eep, "EEP"),
        ("ues", ues, "UES"),
    ]:
        print(f"\n{'='*60}")
        print(f"  Generando paneles para {est_sufijo}")
        print(f"{'='*60}")

        # 1. Panel mensual por variable (histograma + boxplot mensual)
        print(f"\n1. Paneles de variables — {est_sufijo}")
        graf.panel_todas(
            variables      = VARIABLES_DASHBOARD,
            modo           = "individual",
            estacion       = est_obj,
            carpeta_salida = CARPETA_OUT,
            prefijo        = f"panel_{est_sufijo}",
        )

        # 2. Rosa de vientos
        print(f"\n2. Rosa de vientos — {est_sufijo}")
        fig_rosa = graf.rosa_vientos_mensual(modo="individual",
                                             solo_estacion=est_clave)
        graf.guardar_html(fig_rosa,
                          os.path.join(CARPETA_OUT, f"rosa_vientos_{est_sufijo}.html"))

        # 3. Humedad + Punto de Rocío
        print(f"\n3. Panel Humedad — {est_sufijo}")
        graf.panel_humedad_panning(
            guardar_en=os.path.join(CARPETA_OUT, f"panel_humedad_msn_{est_sufijo}.html"),
            solo_estacion=est_clave)

        # 4. Viento
        print(f"\n4. Panel Viento — {est_sufijo}")
        graf.panel_viento_panning(
            guardar_en=os.path.join(CARPETA_OUT, f"panel_viento_msn_{est_sufijo}.html"),
            solo_estacion=est_clave)

        # 5. Lluvia
        print(f"\n5. Panel Lluvia — {est_sufijo}")
        graf.panel_lluvia_panning(
            guardar_en=os.path.join(CARPETA_OUT, f"panel_lluvia_msn_{est_sufijo}.html"),
            solo_estacion=est_clave)

        # 6. Nubosidad / Solar
        print(f"\n6. Panel Nubosidad — {est_sufijo}")
        graf.panel_nubosidad_panning(
            guardar_en=os.path.join(CARPETA_OUT, f"panel_nubosidad_msn_{est_sufijo}.html"),
            solo_estacion=est_clave)

        # 7. Tendencias anuales
        print(f"\n7. Panel Tendencias — {est_sufijo}")
        graf.panel_trends_msn(
            guardar_en=os.path.join(CARPETA_OUT, f"panel_trends_msn_{est_sufijo}.html"),
            solo_estacion=est_clave)

        # 8. Energía Solar
        print(f"\n8. Panel Energía Solar — {est_sufijo}")
        graf.panel_energia_solar(
            guardar_en=os.path.join(CARPETA_OUT, f"panel_energia_solar_{est_sufijo}.html"),
            solo_estacion=est_clave)

        # 9. Series temporales
        print(f"\n9. Series temporales — {est_sufijo}")
        for var, ventana in VARS_SERIE:
            nombre_archivo = "serie_" + var.lower().replace(" ", "_") + f"_{est_sufijo}.html"
            ruta_serie = os.path.join(CARPETA_OUT, nombre_archivo)
            graf.panel_serie_temporal_panning(
                var, ventana_horas=ventana,
                guardar_en=ruta_serie,
                solo_estacion=est_clave)

    # =========================================================
    # Paneles independientes de estación (comparativos o con
    # selector interno)
    # =========================================================
    print(f"\n{'='*60}")
    print(f"  Paneles comparativos / independientes")
    print(f"{'='*60}")

    # Sol & Luna EEP
    print("\nSol & Luna (EEP)")
    fig_sl_eep = graf.panel_astronomico_mensual(estacion=eep)
    graf.guardar_html(fig_sl_eep, os.path.join(CARPETA_OUT, "panel_sol_luna.html"))

    # Sol & Luna UES (coordenadas propias)
    print("\nSol & Luna (UES)")
    fig_sl_ues = graf.panel_astronomico_mensual(estacion=ues)
    graf.guardar_html(fig_sl_ues, os.path.join(CARPETA_OUT, "panel_sol_luna_UES.html"))

    # Energía Solar comparativa (EEP + UES juntas)
    print("\nPanel Energía Solar (comparativo EEP + UES)")
    graf.panel_energia_solar(
        guardar_en=os.path.join(CARPETA_OUT, "panel_energia_solar.html"))

    # Tendencias anuales comparativa (para pestaña TENDENCIAS del header)
    print("\nPanel Tendencias (comparativo EEP + UES)")
    graf.panel_trends_msn(
        guardar_en=os.path.join(CARPETA_OUT, "panel_trends_msn.html"))

    # Estadística Descriptiva (ambas estaciones, referencia docente)
    print("\nPanel Estadística Descriptiva")
    graf.panel_estadisticas_descriptivas(
        guardar_en=os.path.join(CARPETA_OUT, "panel_estadisticas.html"))

    # Métodos Numéricos (sin datos de estación)
    print("\nPanel Métodos Numéricos")
    graf.panel_metodos_numericos(
        guardar_en=os.path.join(CARPETA_OUT, "panel_metodos_numericos.html"))

    # Histogramas & Boxplots (tiene selector EEP/UES interno)
    print("\nPanel Histogramas & Boxplots")
    graf.panel_histogramas_boxplots(
        guardar_en=os.path.join(CARPETA_OUT, "panel_histogramas_boxplots.html"))

    # Comparación inter-estacional (comparativo por diseño)
    print("\nPanel Comparación inter-estacional")
    graf.panel_comparacion_estaciones(
        guardar_en=os.path.join(CARPETA_OUT, "panel_comparacion.html"))

    # Estadísticas mensuales (tiene selector EEP/UES interno)
    print("\nPanel Estadísticas Mensuales")
    graf.panel_estadisticas_mensuales(
        guardar_en=os.path.join(CARPETA_OUT, "panel_estadisticas_mensuales.html"))

    print(f"\n✅ Generación completada.")
    print(f"   Paneles EEP : {CARPETA_OUT}/panel_EEP_*.html")
    print(f"   Paneles UES : {CARPETA_OUT}/panel_UES_*.html")
    print(f"   Comparativos: {CARPETA_OUT}/panel_comparacion.html")
