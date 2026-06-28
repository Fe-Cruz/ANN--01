#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Clase_Meteo_WeatherLink.py
==========================
Clase principal para carga, limpieza, interpolación y análisis de datos
meteorológicos exportados por estaciones Davis Vantage Pro2 / Vantage Vue
a través de la plataforma WeatherLink (formato CSV v2).

Hereda de MatrizPV → Matriz, por lo que tiene acceso a todos los métodos
de lectura, escritura y limpieza base ya programados.

Estaciones objetivo:
  - 7GT-EEP : San Luis Talpa       (13.4739°N, 89.0960°W) — intervalo 5 min
  - 7GT-UES : Univ. El Salvador    (13.7179°N, 89.2018°W) — intervalo 15 min

Autor  : Proyecto ANN — Métodos Numéricos
Versión: 1.0 (Fase 0 / Fase I)
"""

import math
import os
from datetime import datetime

import numpy as np

# Clases propias del proyecto
from Clase_Matriz_PV import MatrizPV
from Estadistica import Estadistica
from Ajuste_de_Curvas import AjusteDeCurvas

# =============================================================================
# CONSTANTES GLOBALES — RANGOS FÍSICOS POR VARIABLE
# =============================================================================
# Cada variable meteorológica tiene límites físicos reales. Si un valor
# está fuera de estos rangos es imposible físicamente → se marca como NaN.
# Fuente: especificaciones Davis Vantage Pro2 + criterios meteorológicos NOAA.

RANGOS_FISICOS = {
    # --- Temperaturas (°C) ---
    # El Salvador: mínima histórica ~10°C, máxima extrema ~42°C.
    # Ampliamos ligeramente para no descartar lecturas válidas de sensores interiores.
    "Inside Temp":           (-10.0, 60.0),
    "High Inside Temp":      (-10.0, 60.0),
    "Low Inside Temp":       (-10.0, 60.0),
    "Inside Dew Point":      (-20.0, 50.0),
    "Inside Wet Bulb":       (-10.0, 55.0),
    "Inside Heat Index":     (-10.0, 65.0),
    "Inside High Heat Index":(-10.0, 65.0),
    "Temp":                  (-10.0, 60.0),
    "High Temp":             (-10.0, 60.0),
    "Low Temp":              (-10.0, 60.0),
    "Dew Point":             (-20.0, 50.0),
    "High Dew Point":        (-20.0, 50.0),
    "Low Dew Point":         (-20.0, 50.0),
    "Wet Bulb":              (-10.0, 55.0),
    "High Wet Bulb":         (-10.0, 55.0),
    "Low Wet Bulb":          (-10.0, 55.0),
    "Wind Chill":            (-10.0, 60.0),
    "Low Wind Chill":        (-10.0, 60.0),
    "Heat Index":            (-10.0, 65.0),
    "High Heat Index":       (-10.0, 65.0),
    "Thw Index":             (-10.0, 65.0),
    "High Thw Index":        (-10.0, 65.0),
    "Low Thw Index":         (-10.0, 65.0),
    "Thsw Index":            (-10.0, 70.0),
    "High Thsw Index":       (-10.0, 70.0),
    "Low Thsw Index":        (-10.0, 70.0),

    # --- Humedad relativa (%) ---
    "Inside Hum":            (0.0, 100.0),
    "High Inside Hum":       (0.0, 100.0),
    "Low Inside Hum":        (0.0, 100.0),
    "Hum":                   (0.0, 100.0),
    "High Hum":              (0.0, 100.0),
    "Low Hum":               (0.0, 100.0),

    # --- Presión barométrica (mb / hPa) ---
    # Rango típico en El Salvador: ~1008–1020 mb (nivel del mar).
    # La presión absoluta en UES (ciudad universitaria, ~700 m snm) es ~930 mb.
    "Barometer":             (850.0, 1100.0),
    "High Bar":              (850.0, 1100.0),
    "Low Bar":               (850.0, 1100.0),
    "Absolute Pressure":     (850.0, 1100.0),

    # --- Viento ---
    "Avg Wind Speed":        (0.0, 200.0),   # km/h
    "Wind Run":              (0.0, 500.0),   # km acumulado en el intervalo
    "High Wind Speed":       (0.0, 200.0),
    "Avg Wind Dir":          (0.0, 360.0),   # grados azimutales

    # --- Lluvia y evapotranspiración ---
    "Rain":                  (0.0, 500.0),   # mm acumulado en 5/15 min
    "High Rain Rate":        (0.0, 500.0),   # mm/h de tasa máxima
    "ET":                    (0.0, 20.0),    # mm de evapotranspiración

    # --- Radiación solar ---
    "Solar Rad":             (0.0, 1600.0),  # W/m² (límite teórico ~1361 W/m²)
    "High Solar Rad":        (0.0, 1600.0),
    "Solar Energy":          (0.0, 100.0),   # Langleys

    # --- Índice UV ---
    "UV Index":              (0.0, 20.0),    # Escala UV internacional
    "High UV Index":         (0.0, 20.0),
    "UV Dose":               (0.0, 50.0),    # MEDs (dosis biológicamente efectiva)

    # --- Grados-día ---
    "Heating Degree Days":   (0.0, 50.0),
    "Cooling Degree Days":   (0.0, 50.0),
}

# =============================================================================
# AGRUPACIÓN DE VARIABLES POR ESTRATEGIA DE INTERPOLACIÓN
# =============================================================================
# Cada grupo define qué método de interpolación se aplica cuando hay huecos.
# La estrategia correcta depende del comportamiento físico de la variable.

# Spline cúbico si hueco ≥ 3 puntos, lineal si ≤ 2.
# Variables con variación suave y continua en el tiempo.
VARS_SPLINE_O_LINEAL = [
    "Inside Temp", "High Inside Temp", "Low Inside Temp",
    "Inside Dew Point", "Inside Wet Bulb", "Inside Heat Index", "Inside High Heat Index",
    "Inside Hum", "High Inside Hum", "Low Inside Hum",
    "Temp", "High Temp", "Low Temp",
    "Hum", "High Hum", "Low Hum",
    "Dew Point", "High Dew Point", "Low Dew Point",
    "Wet Bulb", "High Wet Bulb", "Low Wet Bulb",
    "Wind Chill", "Low Wind Chill",
    "Heat Index", "High Heat Index",
    "Thw Index", "High Thw Index", "Low Thw Index",
    "Thsw Index", "High Thsw Index", "Low Thsw Index",
    "Heating Degree Days", "Cooling Degree Days",
]

# Siempre lineal. La presión varía muy lentamente; el spline no añade precisión.
VARS_SIEMPRE_LINEAL = [
    "Barometer", "High Bar", "Low Bar", "Absolute Pressure",
    "Avg Wind Speed", "High Wind Speed", "Wind Run",
]

# Lluvia: si vecinos son 0 → rellenar con 0 (no llovió).
# Si vecinos > 0 → interpolación lineal (el sensor falló durante lluvia).
VARS_LLUVIA = [
    "Rain", "High Rain Rate", "ET",
]

# Irradiancia: lógica horaria (noche → 0, pico → spline, fuera de pico → lineal).
VARS_IRRADIANCIA = [
    "Solar Rad", "High Solar Rad", "Solar Energy",
    "UV Index", "High UV Index", "UV Dose",
]

# Dirección del viento en grados: interpolación lineal circular (maneja wrap 0°/360°).
# NOTA: En los CSV de WeatherLink exportados por estas estaciones, "Avg Wind Dir"
# también viene como texto cardinal (SSW, N, etc.) y no como grados decimales,
# a pesar de lo que indica el PDF de la tarea. Se trata igual que las demás
# direcciones de texto. Si en el futuro el formato cambia a grados, mover aquí.
VARS_ANGULO = []

# Variables categóricas de texto: forward-fill (usar el valor previo más reciente).
# Incluye "Avg Wind Dir" porque el CSV lo exporta como texto cardinal, no grados.
VARS_FORWARD_FILL = [
    "Prevailing Wind Dir", "Avg Wind Dir", "High Wind Direction",
]

# Horas pico solar para El Salvador (irradiancia alta, curva en forma de campana).
HORA_PICO_SOLAR_INICIO = 10.0
HORA_PICO_SOLAR_FIN    = 14.0

# Tabla de rangos horarios de luz solar por mes para El Salvador (~13.6°N).
RANGO_SOLAR_EL_SALVADOR = {
     1: (6.0,  17.75),
     2: (6.0,  18.0 ),
     3: (5.75, 18.25),
     4: (5.5,  18.25),
     5: (5.5,  18.5 ),
     6: (5.5,  18.5 ),
     7: (5.5,  18.5 ),
     8: (5.5,  18.25),
     9: (5.75, 18.0 ),
    10: (5.75, 17.75),
    11: (6.0,  17.5 ),
    12: (6.0,  17.5 ),
}


# =============================================================================
# CLASE PRINCIPAL
# =============================================================================

class MeteoWeatherLink(MatrizPV):
    """
    Clase para cargar, limpiar, interpolar y analizar datos meteorológicos
    exportados por estaciones Davis Vantage Pro2 en formato WeatherLink CSV v2.

    Hereda de MatrizPV (→ Matriz), por lo que reutiliza:
      - leer_csv()         : lectura de archivos CSV con salto de filas
      - escribir_csv()     : escritura de CSV
      - NaNKillerSoft()    : limpieza celda a celda (versión base)
      - trazador_cubico()  : spline cúbico (via AjusteDeCurvas internamente)

    Añade:
      - Limpieza con rangos físicos por variable meteorológica
      - Interpolación inteligente según el tipo de variable
      - Agrupación temporal por día y por mes
      - Estadísticas delegadas a la clase Estadistica existente
      - Datos para rosa de vientos (16 rumbos)
    """

    # =========================================================
    # CONSTRUCTOR
    # =========================================================
    def __init__(self, nombre_estacion: str, lat: float, lon: float,
                 intervalo_minutos: int = 0):
        """
        Inicializa la estación meteorológica con sus metadatos geográficos.

        Args:
            nombre_estacion   : Identificador textual (ej. "7GT-EEP")
            lat               : Latitud decimal en grados (positivo = Norte)
            lon               : Longitud decimal en grados (negativo = Oeste)
            intervalo_minutos : Resolución temporal en minutos (5 o 15).
                                0 = detectar automáticamente tras la primera carga.
        """
        super().__init__()

        self.nombre_estacion    = nombre_estacion
        self.lat                = lat
        self.lon                = lon
        self.intervalo_minutos  = intervalo_minutos

        # Timestamps parseados en paralelo con self.datos
        # Cada posición i corresponde a la fila i de self.datos
        self.timestamps: list = []

        # Mapa nombre de columna → índice (se construye al cargar el primer CSV)
        self.mapa_columnas: dict = {}

        # Nombre de la columna de fecha (siempre la primera)
        self.col_fecha = "Date & Time"

        print(f"✅ Estación '{self.nombre_estacion}' inicializada "
              f"| Lat: {self.lat}° Lon: {self.lon}° "
              f"| Intervalo: {self.intervalo_minutos} min")

    # =========================================================
    # CARGA DE CSV
    # =========================================================
    def cargar_csv(self, ruta_csv: str) -> bool:
        """
        Carga un único archivo CSV de WeatherLink.

        El formato de WeatherLink tiene 5 filas de metadatos antes del header:
          Fila 0 : ID de estación
          Fila 1 : Rango de fechas exportado
          Fila 2 : Nombre de la estación por columna
          Fila 3 : Módulo sensor por columna
          Fila 4 : Vacía
          Fila 5 : Nombres de columnas (HEADER REAL)
          Fila 6+: Datos con formato "M/D/YY H:MM AM/PM"

        Args:
            ruta_csv : Ruta absoluta o relativa al archivo .csv

        Returns:
            True si la carga fue exitosa, False en caso de error.
        """
        if not os.path.exists(ruta_csv):
            print(f"❌ Archivo no encontrado: {ruta_csv}")
            return False

        print(f"\n⏳ Cargando CSV: {os.path.basename(ruta_csv)} ...")

        try:
            filas_datos = []
            nombres_columnas = []

            with open(ruta_csv, 'r', encoding='utf-8', errors='replace') as f:
                lineas = f.readlines()

            # La fila 5 (índice 5) contiene los nombres de columnas reales.
            # Las filas 0-4 son metadatos de WeatherLink que descartamos.
            linea_header = lineas[5]
            nombres_columnas = self._parsear_linea_csv(linea_header)

            # Construir el mapa nombre→índice si aún no existe
            if not self.mapa_columnas:
                self._construir_mapa_columnas(nombres_columnas)

            # Leer filas de datos (desde línea 6 en adelante)
            for num_linea, linea in enumerate(lineas[6:], start=6):
                linea = linea.strip()
                if not linea:
                    continue  # Saltar líneas vacías

                celdas = self._parsear_linea_csv(linea)
                if len(celdas) < 2:
                    continue  # Saltar filas con datos insuficientes

                filas_datos.append(celdas)

            if not filas_datos:
                print(f"⚠️ El archivo no contiene filas de datos válidas.")
                return False

            # Si ya hay datos cargados (de un CSV anterior), concatenamos
            if self.filas > 0 and len(self.datos) > 0:
                self._concatenar_filas(filas_datos, len(nombres_columnas))
            else:
                # Primera carga: inicializar la matriz
                self.columnas = len(nombres_columnas)
                self.filas    = len(filas_datos)
                # Guardamos como lista de listas (strings sin convertir aún)
                # La conversión a float se hace en limpiar_datos()
                self.datos = filas_datos

            print(f"   ✅ {len(filas_datos):,} filas leídas | "
                  f"{len(nombres_columnas)} columnas")

            # Parsear timestamps de la columna 0 para esta carga
            self._parsear_todos_los_timestamps()

            return True

        except Exception as e:
            print(f"❌ Error al cargar {ruta_csv}: {e}")
            return False

    def cargar_csv_procesado(self, ruta_csv: str) -> bool:
        """
        Carga un CSV ya procesado (_limpio o _interpolado) que tiene
        UNA sola fila de encabezado (formato de guardar_csv_limpio /
        guardar_csv_interpolado), en lugar de las 5 filas de WeatherLink.

        Args:
            ruta_csv : Ruta al archivo CSV procesado.

        Returns:
            True si la carga fue exitosa.
        """
        if not os.path.exists(ruta_csv):
            print(f"❌ Archivo no encontrado: {ruta_csv}")
            return False

        print(f"\n⏳ Cargando CSV procesado: {os.path.basename(ruta_csv)} ...")

        try:
            filas_datos = []
            nombres_columnas = []

            with open(ruta_csv, 'r', encoding='utf-8', errors='replace') as f:
                lineas = f.readlines()

            # Fila 0 = encabezado, filas 1+ = datos
            nombres_columnas = self._parsear_linea_csv(lineas[0])
            if not self.mapa_columnas:
                self._construir_mapa_columnas(nombres_columnas)

            for linea in lineas[1:]:
                linea = linea.strip()
                if not linea:
                    continue
                celdas = self._parsear_linea_csv(linea)
                filas_datos.append(celdas)

            if not filas_datos:
                print("⚠️ Sin datos.")
                return False

            self.columnas = len(nombres_columnas)
            self.filas    = len(filas_datos)
            self.datos    = filas_datos

            self._parsear_todos_los_timestamps()
            print(f"   ✅ {self.filas:,} filas leídas | {self.columnas} columnas")
            return True

        except Exception as e:
            print(f"❌ Error: {e}")
            return False

    def cargar_multiples_csv(self, lista_rutas: list) -> bool:
        """
        Carga y concatena múltiples archivos CSV de la misma estación
        (por ejemplo, el CSV de 2025 y el de 2026) y los ordena
        cronológicamente por timestamp.

        Args:
            lista_rutas : Lista de rutas a archivos CSV de la misma estación.

        Returns:
            True si al menos un archivo se cargó exitosamente.
        """
        print(f"\n{'='*60}")
        print(f"📂 Cargando {len(lista_rutas)} archivos para '{self.nombre_estacion}'")
        print(f"{'='*60}")

        exito = False
        for ruta in lista_rutas:
            if self.cargar_csv(ruta):
                exito = True

        if exito:
            # Ordenar cronológicamente tras la concatenación
            self._ordenar_por_fecha()
            # Auto-detectar frecuencia si no fue especificada por el usuario
            if self.intervalo_minutos == 0:
                self.intervalo_minutos = self._detectar_frecuencia_muestreo()
                print(f"🔍 Frecuencia detectada automáticamente: {self.intervalo_minutos} min")
            print(f"\n✅ Total filas cargadas y ordenadas: {self.filas:,}")

        return exito

    # =========================================================
    # LIMPIEZA — NaNKillerSoft METEOROLÓGICO
    # =========================================================
    def limpiar_datos(self) -> dict:
        """
        Aplica NaNKillerSoft con rangos físicos por variable.

        A diferencia del NaNKillerSoft base (que solo rechaza negativos para
        irradiancia), este método conoce el rango válido de CADA variable
        meteorológica y rechaza cualquier valor fuera de ese rango físico.

        También convierte los strings "--" y equivalentes a float('nan').
        Las variables de texto (dirección del viento) se preservan como str.

        Returns:
            dict con reporte {nombre_columna: cantidad_NaN_generados}
        """
        if not self.datos or self.filas == 0:
            print("⚠️ No hay datos cargados para limpiar.")
            return {}

        print(f"\n⏳ Limpiando datos de '{self.nombre_estacion}'...")

        TOKENS_INVALIDOS = {'--', '-', '', 'nan', 'none', 'null', 'n/a', 'na', '#n/a',
                            '****', '---', 'nd', 'n.d.', 'missing', 'error'}
        reporte = {}

        for col_idx, nombre_col in self.mapa_columnas.items():
            if nombre_col == self.col_fecha:
                continue  # La columna de fecha no se toca

            es_categorica = self._es_variable_categorica(nombre_col)
            rango = RANGOS_FISICOS.get(nombre_col, None)
            nan_count = 0

            for fila_idx in range(self.filas):
                # Protección de índice: las dos estaciones tienen distinto
                # número de columnas (54 EEP vs 51 UES)
                fila = self.datos[fila_idx]
                if col_idx >= len(fila):
                    continue

                valor = fila[col_idx]

                if es_categorica:
                    # Variables de texto: solo limpiar tokens inválidos
                    if isinstance(valor, str):
                        if valor.strip().lower() in TOKENS_INVALIDOS:
                            self.datos[fila_idx][col_idx] = float('nan')
                            nan_count += 1
                    continue

                # --- Variables numéricas ---
                es_nan = False

                if isinstance(valor, float) and math.isnan(valor):
                    es_nan = True

                elif isinstance(valor, str):
                    valor_limpio = valor.strip()
                    if valor_limpio.lower() in TOKENS_INVALIDOS:
                        es_nan = True
                    else:
                        # Intentar convertir a número
                        try:
                            valor_num = float(valor_limpio)
                            # Verificar rango físico si existe para esta columna
                            if rango is not None:
                                v_min, v_max = rango
                                if valor_num < v_min or valor_num > v_max:
                                    es_nan = True
                                else:
                                    # Guardar ya como float limpio
                                    self.datos[fila_idx][col_idx] = valor_num
                            else:
                                self.datos[fila_idx][col_idx] = valor_num
                        except ValueError:
                            es_nan = True

                elif isinstance(valor, (int, float)):
                    # Ya es número: solo verificar rango físico
                    if rango is not None:
                        v_min, v_max = rango
                        if valor < v_min or valor > v_max:
                            es_nan = True
                        else:
                            # Asegurar que queda como float
                            self.datos[fila_idx][col_idx] = float(valor)

                if es_nan:
                    self.datos[fila_idx][col_idx] = float('nan')
                    nan_count += 1

            if nan_count > 0:
                reporte[nombre_col] = nan_count

        # Imprimir resumen de limpieza
        total_nan = sum(reporte.values())
        print(f"\n🔍 [Limpieza] Resultados para '{self.nombre_estacion}':")
        if total_nan == 0:
            print("   ✨ Sin valores inválidos detectados.")
        else:
            for col, cnt in sorted(reporte.items(), key=lambda x: -x[1])[:10]:
                print(f"   ⚠️  {col}: {cnt:,} celdas marcadas como NaN")
            if len(reporte) > 10:
                print(f"   ... y {len(reporte)-10} columnas más")
            print(f"   Total: {total_nan:,} celdas convertidas a NaN")

        return reporte

    def guardar_csv_limpio(self, ruta_salida: str) -> str:
        """
        Guarda el estado actual (tras limpiar_datos) en un nuevo CSV.
        El archivo original NUNCA se modifica.

        Args:
            ruta_salida : Ruta completa del archivo de salida.

        Returns:
            Ruta del archivo guardado.
        """
        self._guardar_csv_con_header(ruta_salida)
        print(f"💾 CSV limpio guardado: {os.path.basename(ruta_salida)}")
        return ruta_salida

    # =========================================================
    # INTERPOLACIÓN — ESTRATEGIA POR TIPO DE VARIABLE
    # =========================================================
    def interpolar_datos(self) -> dict:
        """
        Aplica la estrategia de interpolación correcta a cada variable
        según su comportamiento físico. Después de limpiar_datos(), los
        valores faltantes son float('nan'); este método los rellena.

        Estrategias:
          - Temperatura/Humedad/etc. → spline si hueco ≥ 3, lineal si ≤ 2
          - Presión/Viento velocidad  → siempre lineal
          - Lluvia/ET                 → 0 si vecinos son 0, lineal si llueve
          - Solar/UV                  → noche→0, pico→spline, fuera→lineal
          - Wind Dir (grados)         → lineal circular
          - Wind Dir (texto)          → forward-fill

        Returns:
            dict con reporte {nombre_columna: puntos_interpolados}
        """
        if not self.datos or self.filas == 0:
            print("⚠️ No hay datos para interpolar.")
            return {}

        print(f"\n⏳ Interpolando datos de '{self.nombre_estacion}'...")
        reporte = {}

        for col_idx, nombre_col in self.mapa_columnas.items():
            if nombre_col == self.col_fecha:
                continue

            puntos = 0

            if nombre_col in VARS_FORWARD_FILL:
                puntos = self._interpolar_forward_fill(col_idx)

            elif nombre_col in VARS_ANGULO:
                puntos = self._interpolar_angulo_circular(col_idx)

            elif nombre_col in VARS_LLUVIA:
                puntos = self._interpolar_lluvia(col_idx)

            elif nombre_col in VARS_IRRADIANCIA:
                mes = self._mes_predominante()
                puntos = self._interpolar_irradiancia(col_idx, mes)

            elif nombre_col in VARS_SIEMPRE_LINEAL:
                puntos = self._interpolar_lineal_columna(col_idx)

            elif nombre_col in VARS_SPLINE_O_LINEAL:
                puntos = self._interpolar_spline_o_lineal(col_idx)

            if puntos > 0:
                reporte[nombre_col] = puntos

        total = sum(reporte.values())
        print(f"✅ Interpolación completada: {total:,} puntos rellenados en "
              f"{len(reporte)} columnas.")
        return reporte

    def guardar_csv_interpolado(self, ruta_salida: str) -> str:
        """
        Guarda el estado actual (tras interpolar_datos) en un nuevo CSV.

        Args:
            ruta_salida : Ruta completa del archivo de salida.

        Returns:
            Ruta del archivo guardado.
        """
        self._guardar_csv_con_header(ruta_salida)
        print(f"💾 CSV interpolado guardado: {os.path.basename(ruta_salida)}")
        return ruta_salida

    # =========================================================
    # EXTRACCIÓN DE COLUMNAS
    # =========================================================
    def obtener_columna(self, nombre_columna: str) -> list:
        """
        Extrae una columna completa como lista de floats, omitiendo NaN.
        Útil para pasarla directamente a la clase Estadistica.

        Args:
            nombre_columna : Nombre exacto de la columna (ej. "Temp - °C")

        Returns:
            Lista de floats sin NaN. Lista vacía si la columna no existe.
        """
        col_idx = self._buscar_columna(nombre_columna)
        if col_idx is None:
            return []

        resultado = []
        for fila in self.datos:
            if col_idx < len(fila):
                val = fila[col_idx]
                if isinstance(val, float):
                    if not math.isnan(val):
                        resultado.append(val)
                elif isinstance(val, int):
                    resultado.append(float(val))
                elif isinstance(val, str):
                    # Cuando se carga desde CSV procesado los valores son strings
                    v = val.strip()
                    if v and v.lower() not in ('nan', '--', '', 'none'):
                        try:
                            resultado.append(float(v))
                        except ValueError:
                            pass
        return resultado

    def obtener_columna_con_fechas(self, nombre_columna: str) -> list:
        """
        Extrae una columna como lista de tuplas (datetime, float).
        Preserva la dimensión temporal para graficación en Plotly.

        Args:
            nombre_columna : Nombre de la columna.

        Returns:
            Lista de tuplas (datetime, float) excluyendo NaN.
        """
        col_idx = self._buscar_columna(nombre_columna)
        if col_idx is None:
            return []

        resultado = []
        for i, fila in enumerate(self.datos):
            if col_idx < len(fila):
                val = fila[col_idx]
                ts  = self.timestamps[i] if i < len(self.timestamps) else None
                if not ts:
                    continue
                if isinstance(val, float) and not math.isnan(val):
                    resultado.append((ts, val))
                elif isinstance(val, int):
                    resultado.append((ts, float(val)))
                elif isinstance(val, str):
                    v = val.strip()
                    if v and v.lower() not in ('nan', '--', '', 'none'):
                        try:
                            resultado.append((ts, float(v)))
                        except ValueError:
                            pass
        return resultado

    def obtener_columna_por_dia(self, nombre_columna: str) -> dict:
        """
        Agrupa los valores de una columna por fecha (día calendario).
        Retorna un diccionario para pasarlo columna a columna a Estadistica
        y calcular estadísticas diarias.

        Args:
            nombre_columna : Nombre de la columna.

        Returns:
            dict { datetime.date: [float, float, ...] }
        """
        pares = self.obtener_columna_con_fechas(nombre_columna)
        por_dia = {}
        for ts, val in pares:
            dia = ts.date()
            if dia not in por_dia:
                por_dia[dia] = []
            por_dia[dia].append(val)
        return por_dia

    def obtener_columna_por_mes(self, nombre_columna: str) -> dict:
        """
        Agrupa los valores de una columna por mes (año, mes).

        Args:
            nombre_columna : Nombre de la columna.

        Returns:
            dict { (año, mes): [float, float, ...] }
        """
        pares = self.obtener_columna_con_fechas(nombre_columna)
        por_mes = {}
        for ts, val in pares:
            clave = (ts.year, ts.month)
            if clave not in por_mes:
                por_mes[clave] = []
            por_mes[clave].append(val)
        return por_mes

    # =========================================================
    # ESTADÍSTICAS — DELEGAN A LA CLASE Estadistica
    # =========================================================
    def estadisticas_columna(self, nombre_columna: str) -> dict:
        """
        Calcula el resumen estadístico completo de una columna usando
        la clase Estadistica ya programada.

        Incluye: media, desv. estándar, varianza, min, max,
                 mediana, P25, P75, moda, coef. de variación,
                 y cantidad de bins por regla de Sturges.

        Args:
            nombre_columna : Nombre de la columna.

        Returns:
            dict con todos los estadísticos calculados.
        """
        datos = self.obtener_columna(nombre_columna)
        if not datos:
            print(f"⚠️ Sin datos para '{nombre_columna}'")
            return {}

        est = Estadistica(datos)
        est.ordenar()  # Necesario para percentiles y mediana

        min_v, max_v = est.minimo_maximo()
        q = est.cuartiles()

        return {
            'columna'          : nombre_columna,
            'n'                : len(datos),
            'media'            : est.media(),
            'desv_estandar'    : est.desviacion_estandar_optimizada(),
            'varianza'         : est.varianza(),
            'minimo'           : min_v,
            'maximo'           : max_v,
            'mediana'          : est.mediana(),
            'P25'              : q['Q1'],
            'P75'              : q['Q3'],
            'IQR'              : est.rango_intercuartil(),
            'moda'             : est.moda(),
            'coef_variacion'   : est.coeficiente_variacion(),
            'bins_sturges'     : Estadistica.sturges_bins(len(datos)),
        }

    def estadisticas_por_mes(self, nombre_columna: str) -> dict:
        """
        Calcula estadísticas descriptivas agrupadas por mes.
        Cada mes retorna el mismo dict que estadisticas_columna().

        Args:
            nombre_columna : Nombre de la columna.

        Returns:
            dict { (año, mes): dict_estadisticas }
        """
        por_mes = self.obtener_columna_por_mes(nombre_columna)
        resultado = {}
        for clave_mes, valores in sorted(por_mes.items()):
            if not valores:
                continue
            est = Estadistica(valores)
            est.ordenar()
            min_v, max_v = est.minimo_maximo()
            q = est.cuartiles()
            resultado[clave_mes] = {
                'n'             : len(valores),
                'media'         : est.media(),
                'desv_estandar' : est.desviacion_estandar_optimizada(),
                'varianza'      : est.varianza(),
                'minimo'        : min_v,
                'maximo'        : max_v,
                'mediana'       : est.mediana(),
                'P25'           : q['Q1'],
                'P75'           : q['Q3'],
                'IQR'           : est.rango_intercuartil(),
                'moda'          : est.moda(),
            }
        return resultado

    # =========================================================
    # ROSA DE VIENTOS
    # =========================================================
    def datos_rosa_vientos(self) -> dict:
        """
        Calcula las frecuencias de dirección del viento para la rosa de
        vientos de 16 rumbos (cada sector de 22.5°).

        Convierte las cadenas de texto de 'Prevailing Wind Dir' a ángulos
        y los agrupa en 16 sectores equidistantes.

        Returns:
            dict {rumbo_texto: frecuencia_absoluta}
            Ordenado en sentido horario desde el Norte.
        """
        # Los 16 rumbos cardinales y sus ángulos centrales (en grados)
        RUMBOS = [
            ('N',   0.0),  ('NNE', 22.5),  ('NE',  45.0),  ('ENE', 67.5),
            ('E',   90.0), ('ESE', 112.5), ('SE',  135.0), ('SSE', 157.5),
            ('S',   180.0),('SSW', 202.5), ('SW',  225.0), ('WSW', 247.5),
            ('W',   270.0),('WNW', 292.5), ('NW',  315.0), ('NNW', 337.5),
        ]

        # Mapa texto → ángulo para conversión rápida
        TEXTO_A_ANGULO = {nombre: angulo for nombre, angulo in RUMBOS}

        # Inicializar contadores
        frecuencias = {nombre: 0 for nombre, _ in RUMBOS}

        col_idx = self._buscar_columna("Prevailing Wind Dir")
        if col_idx is None:
            print("⚠️ Columna 'Prevailing Wind Dir' no encontrada.")
            return frecuencias

        for fila in self.datos:
            if col_idx >= len(fila):
                continue
            val = fila[col_idx]
            if not isinstance(val, str):
                continue
            rumbo = val.strip().upper()
            if rumbo in frecuencias:
                frecuencias[rumbo] += 1

        total = sum(frecuencias.values())
        if total > 0:
            print(f"🌬️  Rosa de vientos: {total:,} lecturas válidas procesadas.")
        return frecuencias

    # =========================================================
    # HELPERS INTERNOS — CARGA Y PARSEO
    # =========================================================
    def _parsear_linea_csv(self, linea: str) -> list:
        """
        Parsea una línea CSV respetando los campos entre comillas.
        WeatherLink encierra todos los campos entre comillas dobles.

        Args:
            linea : Línea de texto del CSV.

        Returns:
            Lista de strings con el contenido de cada campo.
        """
        campos = []
        campo_actual = ""
        dentro_comillas = False

        for char in linea:
            if char == '"':
                dentro_comillas = not dentro_comillas
            elif char == ',' and not dentro_comillas:
                campos.append(campo_actual.strip())
                campo_actual = ""
            elif char not in ('\n', '\r'):
                campo_actual += char

        campos.append(campo_actual.strip())
        return campos

    def _construir_mapa_columnas(self, nombres: list):
        """
        Construye el diccionario {índice: nombre_columna} a partir de la
        lista de nombres del header del CSV.

        Normaliza los nombres eliminando unidades y caracteres especiales
        para que coincidan con las claves de RANGOS_FISICOS.

        Args:
            nombres : Lista de strings con los nombres crudos del CSV.
        """
        self.mapa_columnas = {}
        self.nombres_columnas_originales = nombres

        for idx, nombre in enumerate(nombres):
            # Limpiar caracteres de encoding roto (°C aparece como "°C" o similar)
            nombre_limpio = nombre.strip()

            # Normalizar: quitar unidades entre " - " para buscar en RANGOS_FISICOS
            # Ej: "Temp - °C" → "Temp"  |  "Rain - mm" → "Rain"
            if ' - ' in nombre_limpio:
                nombre_clave = nombre_limpio.split(' - ')[0].strip()
            elif ' - ' in nombre_limpio:
                nombre_clave = nombre_limpio.split(' - ')[0].strip()
            else:
                nombre_clave = nombre_limpio

            # Guardar el nombre normalizado en el mapa
            self.mapa_columnas[idx] = nombre_clave

    def _parsear_fecha(self, texto: str):
        """
        Convierte el formato de fecha de WeatherLink a objeto datetime.

        Formatos conocidos del CSV:
          "2/25/25 1:00 PM"  → M/D/YY H:MM AM/PM
          "12/31/25 11:55 PM"

        Args:
            texto : String de fecha del CSV.

        Returns:
            datetime o None si no se puede parsear.
        """
        if not texto or not isinstance(texto, str):
            return None
        texto = texto.strip()
        formatos = [
            "%m/%d/%y %I:%M %p",   # 2/25/25 1:00 PM
            "%m/%d/%Y %I:%M %p",   # 2/25/2025 1:00 PM
            "%d/%m/%y %I:%M %p",   # 25/2/25 1:00 PM (por si acaso)
        ]
        for fmt in formatos:
            try:
                return datetime.strptime(texto, fmt)
            except ValueError:
                continue
        return None

    def _parsear_todos_los_timestamps(self):
        """
        Recorre todas las filas de self.datos y parsea la columna 0
        (Date & Time) para construir self.timestamps.
        Se llama cada vez que se carga un CSV nuevo.
        """
        self.timestamps = []
        for fila in self.datos:
            if fila:
                ts = self._parsear_fecha(str(fila[0]))
                self.timestamps.append(ts)
            else:
                self.timestamps.append(None)

    def _concatenar_filas(self, nuevas_filas: list, n_cols: int):
        """
        Agrega filas nuevas a self.datos (concatenación de CSV).

        Args:
            nuevas_filas : Lista de listas con los datos nuevos.
            n_cols       : Número de columnas esperado.
        """
        self.datos.extend(nuevas_filas)
        self.filas = len(self.datos)

    def _ordenar_por_fecha(self):
        """
        Ordena self.datos cronológicamente por timestamp (columna 0).
        Se llama después de concatenar múltiples CSV para garantizar
        que el histórico quede en orden temporal correcto.
        """
        print("⏳ Ordenando filas cronológicamente...")

        # Crear lista de tuplas (datetime, fila) para ordenar
        pares = []
        for fila in self.datos:
            ts = self._parsear_fecha(str(fila[0])) if fila else None
            pares.append((ts, fila))

        # Ordenar: filas sin fecha válida van al final
        pares.sort(key=lambda x: x[0] if x[0] else datetime.max)

        self.datos      = [fila for _, fila in pares]
        self.timestamps = [ts   for ts, _   in pares]
        self.filas      = len(self.datos)
        print(f"✅ {self.filas:,} filas ordenadas cronológicamente.")

    def _buscar_columna(self, nombre_columna: str):
        """
        Busca el índice de una columna por nombre (normalizado).

        Args:
            nombre_columna : Nombre a buscar (puede incluir unidades o no).

        Returns:
            Índice entero o None si no se encuentra.
        """
        # Búsqueda exacta primero
        for idx, nombre in self.mapa_columnas.items():
            if nombre == nombre_columna:
                return idx

        # Búsqueda parcial (por si el usuario pasa el nombre con unidades)
        nombre_base = nombre_columna.split(' - ')[0].strip() if ' - ' in nombre_columna else nombre_columna
        for idx, nombre in self.mapa_columnas.items():
            if nombre == nombre_base:
                return idx

        print(f"⚠️ Columna '{nombre_columna}' no encontrada en {self.nombre_estacion}.")
        return None

    def _es_variable_categorica(self, nombre_col: str) -> bool:
        """
        Indica si una columna contiene datos de texto categórico
        (direcciones cardinales del viento) en lugar de valores numéricos.

        Args:
            nombre_col : Nombre normalizado de la columna.

        Returns:
            True si es categórica, False si es numérica.
        """
        return nombre_col in VARS_FORWARD_FILL

    def _detectar_frecuencia_muestreo(self) -> int:
        """
        Detecta la frecuencia de muestreo analizando diferencias entre timestamps
        consecutivos. Retorna el intervalo más frecuente (moda) en minutos.
        Soporta 5, 15 y 30 min. Fallback: 5 min.
        """
        if len(self.timestamps) < 2:
            return 5

        conteo = {}
        for i in range(1, len(self.timestamps)):
            ts_ant = self.timestamps[i - 1]
            ts_act = self.timestamps[i]
            if ts_ant is None or ts_act is None:
                continue
            delta = int(round((ts_act - ts_ant).total_seconds() / 60))
            if 1 <= delta <= 60:  # solo intervalos físicamente razonables
                conteo[delta] = conteo.get(delta, 0) + 1

        if not conteo:
            return 5

        return max(conteo, key=conteo.get)

    def _mes_predominante(self) -> int:
        """
        Determina el mes más frecuente en los timestamps cargados.
        Se usa para seleccionar el rango solar correcto al interpolar
        irradiancia cuando los datos abarcan varios meses.

        Returns:
            Número de mes (1-12) más frecuente, o 6 (junio) por defecto.
        """
        conteo = {}
        for ts in self.timestamps:
            if ts:
                mes = ts.month
                conteo[mes] = conteo.get(mes, 0) + 1
        if not conteo:
            return 6
        return max(conteo, key=conteo.get)

    def _hora_decimal(self, ts) -> float:
        """
        Convierte un datetime a hora decimal.
        Ejemplo: 13:30 → 13.5

        Args:
            ts : datetime object.

        Returns:
            float con la hora decimal, o -1 si ts es None.
        """
        if ts is None:
            return -1.0
        return ts.hour + ts.minute / 60.0

    # =========================================================
    # HELPERS INTERNOS — INTERPOLACIÓN
    # =========================================================
    def _extraer_columna_numerica(self, col_idx: int) -> list:
        """
        Extrae los valores de una columna como lista de floats/NaN.
        Los strings inválidos ya debieron convertirse a NaN en limpiar_datos().

        Args:
            col_idx : Índice de columna.

        Returns:
            Lista de floats (puede contener float('nan')).
        """
        resultado = []
        for fila in self.datos:
            if col_idx < len(fila):
                val = fila[col_idx]
                if isinstance(val, float):
                    resultado.append(val)
                elif isinstance(val, int):
                    resultado.append(float(val))
                else:
                    resultado.append(float('nan'))
            else:
                resultado.append(float('nan'))
        return resultado

    def _escribir_columna(self, col_idx: int, valores: list):
        """
        Escribe una lista de valores de vuelta a self.datos en la columna dada.

        Args:
            col_idx : Índice de columna.
            valores : Lista de valores (misma longitud que self.filas).
        """
        for i in range(min(len(valores), self.filas)):
            if col_idx < len(self.datos[i]):
                self.datos[i][col_idx] = valores[i]

    def _interpolar_spline_o_lineal(self, col_idx: int) -> int:
        """
        Rellena huecos NaN con spline cúbico si el hueco tiene ≥ 3 puntos
        consecutivos, o con interpolación lineal si tiene ≤ 2 puntos.

        Esta estrategia es apropiada para variables con variación suave
        y continua en el tiempo (temperatura, humedad, dew point, etc.).

        Args:
            col_idx : Índice de la columna a interpolar.

        Returns:
            Cantidad de puntos rellenados.
        """
        valores = self._extraer_columna_numerica(col_idx)
        horas   = [self._hora_decimal(ts) for ts in self.timestamps]
        total_interpolados = 0
        i = 0

        while i < len(valores):
            if not math.isnan(valores[i]):
                i += 1
                continue

            # Encontrar el extent del hueco
            fin = i
            while fin < len(valores) and math.isnan(valores[fin]):
                fin += 1

            tamanio = fin - i
            idx_izq = i - 1
            idx_der = fin  # primer índice válido a la derecha

            tiene_izq = (idx_izq >= 0 and not math.isnan(valores[idx_izq]))
            tiene_der = (idx_der < len(valores) and not math.isnan(valores[idx_der]))

            stat = Estadistica([])

            if not tiene_izq and not tiene_der:
                # Sin contexto: no se puede interpolar, dejar como NaN
                i = fin
                continue

            if tamanio <= 2 or not tiene_izq or not tiene_der:
                # Interpolación lineal para huecos pequeños o bordes
                for k in range(i, fin):
                    h_k = horas[k] if horas[k] >= 0 else 12.0
                    if tiene_izq and tiene_der:
                        x_pts = [horas[idx_izq], horas[idx_der]]
                        y_pts = [valores[idx_izq], valores[idx_der]]
                    elif tiene_izq:
                        x_pts = [horas[idx_izq] - 0.25, horas[idx_izq]]
                        y_pts = [valores[idx_izq], valores[idx_izq]]
                    else:
                        x_pts = [horas[idx_der], horas[idx_der] + 0.25]
                        y_pts = [valores[idx_der], valores[idx_der]]

                    v = self._interpolar_lineal_seguro(stat, x_pts[0], y_pts[0], x_pts[1], y_pts[1], h_k)
                    valores[k] = v if v is not None else valores[idx_izq if tiene_izq else idx_der]
                    total_interpolados += 1
            else:
                # Spline cúbico para huecos grandes con contexto en ambos lados
                ctx_izq = self._recoger_vecinos_numericos(valores, horas, idx_izq, 'izq', 4)
                ctx_der = self._recoger_vecinos_numericos(valores, horas, idx_der, 'der', 4)
                ctx = ctx_izq + ctx_der

                if len(ctx) < 3:
                    # Fallback a lineal si no hay suficiente contexto
                    for k in range(i, fin):
                        h_k = horas[k] if horas[k] >= 0 else 12.0
                        v = self._interpolar_lineal_seguro(
                            stat, horas[idx_izq], valores[idx_izq],
                            horas[idx_der], valores[idx_der], h_k)
                        valores[k] = v if v is not None else valores[idx_izq]
                        total_interpolados += 1
                else:
                    x_ctx = [p[0] for p in ctx]
                    y_ctx = [p[1] for p in ctx]
                    ajuste = AjusteDeCurvas(x_ctx, y_ctx)
                    for k in range(i, fin):
                        h_k = horas[k] if horas[k] >= 0 else 12.0
                        try:
                            v = ajuste.trazador_cubico(h_k)
                        except Exception:
                            v = None
                        if v is None:
                            # Fallback lineal (seguro contra x0==x1)
                            v = self._interpolar_lineal_seguro(
                                stat, horas[idx_izq], valores[idx_izq],
                                horas[idx_der], valores[idx_der], h_k)
                        valores[k] = v if v is not None else valores[idx_izq]
                        total_interpolados += 1

            i = fin

        self._escribir_columna(col_idx, valores)
        return total_interpolados

    def _interpolar_lineal_columna(self, col_idx: int) -> int:
        """
        Rellena huecos NaN con interpolación lineal simple usando el índice
        de fila como eje X (siempre único, evita el error x0==x1 que ocurre
        cuando dos timestamps tienen la misma hora decimal del día).

        Args:
            col_idx : Índice de la columna.

        Returns:
            Cantidad de puntos rellenados.
        """
        valores = self._extraer_columna_numerica(col_idx)
        total   = 0
        i = 0

        while i < len(valores):
            if not math.isnan(valores[i]):
                i += 1
                continue

            fin     = i
            while fin < len(valores) and math.isnan(valores[fin]):
                fin += 1

            idx_izq = i - 1
            idx_der = fin
            tiene_izq = idx_izq >= 0 and not math.isnan(valores[idx_izq])
            tiene_der = idx_der < len(valores) and not math.isnan(valores[idx_der])

            for k in range(i, fin):
                if tiene_izq and tiene_der:
                    # Interpolación lineal usando índice como eje X (siempre único,
                    # evita el error x0==x1 de timestamps con misma hora decimal)
                    rango = idx_der - idx_izq
                    fraccion = (k - idx_izq) / rango if rango > 0 else 0.5
                    v = valores[idx_izq] + fraccion * (valores[idx_der] - valores[idx_izq])
                elif tiene_izq:
                    v = valores[idx_izq]
                elif tiene_der:
                    v = valores[idx_der]
                else:
                    v = None
                if v is not None:
                    # Bug fix: el viento no puede ser negativo (velocidad es escalar).
                    # El spline o la extrapolación lineal puede generar valores negativos
                    # en bordes de hueco. Se aplica max(0, v) como cota física inferior.
                    valores[k] = max(0.0, v)
                    total += 1
            i = fin

        self._escribir_columna(col_idx, valores)
        return total

    def _interpolar_lluvia(self, col_idx: int) -> int:
        """
        Interpola lluvia, rain rate y evapotranspiración.

        Criterio meteorológico:
          - Si los vecinos del hueco son 0 → no llovió, rellenar con 0.
          - Si los vecinos del hueco son > 0 → el sensor falló durante lluvia,
            aplicar interpolación lineal.

        Args:
            col_idx : Índice de la columna.

        Returns:
            Cantidad de puntos rellenados.
        """
        valores = self._extraer_columna_numerica(col_idx)
        horas   = [self._hora_decimal(ts) for ts in self.timestamps]
        total   = 0
        i = 0

        while i < len(valores):
            if not math.isnan(valores[i]):
                i += 1
                continue

            fin     = i
            while fin < len(valores) and math.isnan(valores[fin]):
                fin += 1

            idx_izq = i - 1
            idx_der = fin
            val_izq = valores[idx_izq] if idx_izq >= 0 and not math.isnan(valores[idx_izq]) else 0.0
            val_der = valores[idx_der] if idx_der < len(valores) and not math.isnan(valores[idx_der]) else 0.0

            stat = Estadistica([])
            for k in range(i, fin):
                if val_izq == 0.0 and val_der == 0.0:
                    # No hay lluvia activa → rellenar con 0
                    valores[k] = 0.0
                else:
                    # Lluvia activa → interpolación lineal
                    h_k = horas[k] if horas[k] >= 0 else 12.0
                    v = self._interpolar_lineal_seguro(
                        stat,
                        horas[max(idx_izq, 0)], val_izq,
                        horas[min(idx_der, len(horas)-1)], val_der,
                        h_k)
                    valores[k] = max(0.0, v) if v is not None else 0.0
                total += 1
            i = fin

        self._escribir_columna(col_idx, valores)
        return total

    def _interpolar_irradiancia(self, col_idx: int, mes: int) -> int:
        """
        Interpola irradiancia solar y UV con lógica horaria inteligente:
          - Fuera del horario solar → 0 (es de noche)
          - Hueco ≤ 2 puntos        → lineal
          - Hueco ≥ 3 en horas pico → spline cúbico
          - Hueco ≥ 3 fuera pico    → lineal

        Reutiliza la lógica de MatrizPV adaptada a la nueva estructura.

        Args:
            col_idx : Índice de la columna.
            mes     : Mes predominante para determinar horario solar.

        Returns:
            Cantidad de puntos rellenados.
        """
        hora_amanecer, hora_anochecer = RANGO_SOLAR_EL_SALVADOR.get(mes, (6.0, 18.0))
        valores = self._extraer_columna_numerica(col_idx)
        horas   = [self._hora_decimal(ts) for ts in self.timestamps]
        total   = 0
        i = 0

        while i < len(valores):
            if not math.isnan(valores[i]):
                i += 1
                continue

            fin = i
            while fin < len(valores) and math.isnan(valores[fin]):
                fin += 1

            tamanio   = fin - i
            horas_hueco = [horas[k] for k in range(i, fin) if horas[k] >= 0]
            hora_media  = sum(horas_hueco) / len(horas_hueco) if horas_hueco else 0.0

            # Noche → 0 directo (no hay sol)
            if hora_media < hora_amanecer or hora_media > hora_anochecer:
                for k in range(i, fin):
                    valores[k] = 0.0
                total += tamanio
                i = fin
                continue

            idx_izq   = i - 1
            idx_der   = fin
            tiene_izq = idx_izq >= 0 and not math.isnan(valores[idx_izq])
            tiene_der = idx_der < len(valores) and not math.isnan(valores[idx_der])

            if not tiene_izq and not tiene_der:
                for k in range(i, fin):
                    valores[k] = 0.0
                i = fin
                continue

            en_pico = HORA_PICO_SOLAR_INICIO <= hora_media <= HORA_PICO_SOLAR_FIN
            stat    = Estadistica([])

            if tamanio <= 2 or not en_pico:
                # Lineal para huecos pequeños o fuera de pico
                for k in range(i, fin):
                    h_k = horas[k] if horas[k] >= 0 else hora_media
                    if tiene_izq and tiene_der:
                        v = self._interpolar_lineal_seguro(
                            stat, horas[idx_izq], valores[idx_izq],
                            horas[idx_der], valores[idx_der], h_k)
                    elif tiene_izq:
                        v = valores[idx_izq]
                    else:
                        v = valores[idx_der]
                    valores[k] = max(0.0, v) if v is not None else 0.0
                    total += 1
            else:
                # Spline cúbico para horas pico con hueco grande
                ctx_izq = self._recoger_vecinos_numericos(valores, horas, idx_izq, 'izq', 4)
                ctx_der = self._recoger_vecinos_numericos(valores, horas, idx_der, 'der', 4)
                ctx = ctx_izq + ctx_der

                if len(ctx) < 3:
                    for k in range(i, fin):
                        h_k = horas[k] if horas[k] >= 0 else hora_media
                        if tiene_izq and tiene_der:
                            v = self._interpolar_lineal_seguro(
                                stat, horas[idx_izq], valores[idx_izq],
                                horas[idx_der], valores[idx_der], h_k)
                        else:
                            v = 0.0
                        valores[k] = max(0.0, v) if v is not None else 0.0
                        total += 1
                else:
                    ajuste = AjusteDeCurvas([p[0] for p in ctx], [p[1] for p in ctx])
                    for k in range(i, fin):
                        h_k = horas[k] if horas[k] >= 0 else hora_media
                        try:
                            v = ajuste.trazador_cubico(h_k)
                        except Exception:
                            v = None
                        if v is None:
                            v = self._interpolar_lineal_seguro(
                                stat, horas[idx_izq], valores[idx_izq],
                                horas[idx_der], valores[idx_der], h_k) if tiene_izq and tiene_der else 0.0
                        valores[k] = max(0.0, v) if v is not None else 0.0
                        total += 1

            i = fin

        # Bug fix: clamping físico superior para irradiancia solar.
        # El spline cúbico puede generar overshoot superando la constante solar.
        # Se limita a 1600 W/m² (margen sobre los ~1361 W/m² de la constante solar).
        for j in range(len(valores)):
            val = valores[j]
            if isinstance(val, (int, float)) and not math.isnan(val):
                valores[j] = min(1600.0, max(0.0, val))

        self._escribir_columna(col_idx, valores)
        return total

    def _interpolar_angulo_circular(self, col_idx: int) -> int:
        """
        Interpola la dirección promedio del viento en grados considerando
        el wrap circular (0° = 360°).

        Ejemplo: Si el viento gira de 350° a 10°, la interpolación correcta
        pasa por 0°/360°, no por 180°. Sin corrección circular daría valores
        erróneos alrededor de 180° (sur cuando debería pasar por norte).

        Args:
            col_idx : Índice de la columna "Avg Wind Dir".

        Returns:
            Cantidad de puntos rellenados.
        """
        valores = self._extraer_columna_numerica(col_idx)
        horas   = [self._hora_decimal(ts) for ts in self.timestamps]
        total   = 0
        i = 0

        while i < len(valores):
            if not math.isnan(valores[i]):
                i += 1
                continue

            fin     = i
            while fin < len(valores) and math.isnan(valores[fin]):
                fin += 1

            idx_izq = i - 1
            idx_der = fin
            tiene_izq = idx_izq >= 0 and not math.isnan(valores[idx_izq])
            tiene_der = idx_der < len(valores) and not math.isnan(valores[idx_der])

            for k in range(i, fin):
                if tiene_izq and tiene_der:
                    a1 = valores[idx_izq]
                    a2 = valores[idx_der]
                    # Corrección circular: ajustar diferencia al camino más corto
                    diff = a2 - a1
                    if diff > 180.0:
                        diff -= 360.0
                    elif diff < -180.0:
                        diff += 360.0
                    # Fracción de interpolación (posición relativa dentro del hueco)
                    n_hueco = fin - i
                    fraccion = (k - i + 1) / (n_hueco + 1)
                    valor_interp = (a1 + fraccion * diff) % 360.0
                    valores[k] = valor_interp
                elif tiene_izq:
                    valores[k] = valores[idx_izq]
                elif tiene_der:
                    valores[k] = valores[idx_der]
                total += 1

            i = fin

        self._escribir_columna(col_idx, valores)
        return total

    def _interpolar_forward_fill(self, col_idx: int) -> int:
        """
        Rellena huecos de variables categóricas (texto de dirección del viento)
        con el último valor válido conocido (forward-fill).

        Esto es apropiado porque la dirección predominante del viento en un
        intervalo sin lectura probablemente era igual al intervalo anterior.

        Args:
            col_idx : Índice de columna categórica.

        Returns:
            Cantidad de puntos rellenados.
        """
        ultimo_valido = None
        total = 0

        for i in range(self.filas):
            if col_idx >= len(self.datos[i]):
                continue
            val = self.datos[i][col_idx]

            # Detectar si el valor es "NaN" o inválido para texto
            es_invalido = (
                (isinstance(val, float) and math.isnan(val)) or
                (isinstance(val, str) and val.strip().lower() in
                 {'--', '-', '', 'nan', 'none'})
            )

            if es_invalido:
                if ultimo_valido is not None:
                    self.datos[i][col_idx] = ultimo_valido
                    total += 1
            else:
                if isinstance(val, str) and val.strip():
                    ultimo_valido = val.strip()

        return total

    def _interpolar_lineal_seguro(self, stat, x0, y0, x1, y1, x_k):
        """
        Wrapper seguro de interpolar_lineal que maneja el caso x0 == x1.
        Cuando los dos puntos de soporte tienen la misma coordenada x
        (timestamps con igual hora decimal), retorna el promedio de y0 e y1
        en lugar de fallar con división por cero.
        """
        if x0 == x1:
            return (y0 + y1) / 2.0
        return stat.interpolar_lineal([x0, x1], [y0, y1], x_k)

    def _recoger_vecinos_numericos(self, valores: list, horas: list,
                                    idx_inicio: int, direccion: str,
                                    n: int) -> list:
        """
        Recoge hasta n puntos válidos (no NaN) en la dirección indicada
        para usar como contexto del spline cúbico.

        Args:
            valores     : Lista de floats de la columna.
            horas       : Lista de horas decimales.
            idx_inicio  : Índice desde donde empezar a buscar.
            direccion   : 'izq' (hacia atrás) o 'der' (hacia adelante).
            n           : Máximo de puntos a recoger.

        Returns:
            Lista de tuplas (hora_decimal, valor) ordenadas por hora.
        """
        puntos = []
        idx    = idx_inicio
        paso   = -1 if direccion == 'izq' else 1

        while 0 <= idx < len(valores) and len(puntos) < n:
            if not math.isnan(valores[idx]) and horas[idx] >= 0:
                puntos.append((horas[idx], valores[idx]))
            idx += paso

        return sorted(puntos, key=lambda p: p[0])

    # =========================================================
    # HELPER — GUARDADO DE CSV CON HEADER
    # =========================================================
    def _guardar_csv_con_header(self, ruta_salida: str):
        """
        Escribe self.datos en un CSV con el header de nombres de columnas
        en la primera fila. No incluye los 5 bloques de metadatos originales
        de WeatherLink (ya no son necesarios para el análisis posterior).

        Args:
            ruta_salida : Ruta del archivo de salida.
        """
        try:
            # Reconstruir la lista de nombres en orden de índice
            nombres_ordenados = [
                self.mapa_columnas.get(i, f"Col_{i}")
                for i in range(self.columnas)
            ]

            with open(ruta_salida, 'w', encoding='utf-8') as f:
                # Escribir header
                f.write(','.join(f'"{n}"' for n in nombres_ordenados) + '\n')
                # Escribir filas de datos
                for fila in self.datos:
                    celdas = []
                    for val in fila:
                        if isinstance(val, float) and math.isnan(val):
                            celdas.append('""')
                        else:
                            celdas.append(f'"{val}"')
                    f.write(','.join(celdas) + '\n')

        except Exception as e:
            print(f"❌ Error al guardar {ruta_salida}: {e}")


# =============================================================================
# BLOQUE DE PRUEBA
# =============================================================================
if __name__ == '__main__':
    import os

    # ---------------------------------------------------------
    # CONFIGURACIÓN — ajusta las rutas a tu entorno
    # ---------------------------------------------------------
    CARPETA = os.path.dirname(os.path.abspath(__file__))

    # Archivos CSV de cada estación (2025 + 2026)
    CSV_EEP = [
        os.path.join(CARPETA, "7GT-EEP_1-1-25_12-00_AM_1_Year_1779324867_v2.csv"),
        os.path.join(CARPETA, "7GT-EEP_1-1-26_12-00_AM_1_Year_1779324876_v2.csv"),
    ]
    CSV_UES = [
        os.path.join(CARPETA, "7GT-UES_1-1-25_12-00_AM_1_Year_1779324630_v2.csv"),
        os.path.join(CARPETA, "7GT-UES_1-1-26_12-00_AM_1_Year_1779324751_v2.csv"),
    ]

    # ---------------------------------------------------------
    # ESTACIÓN EEP — San Luis Talpa (costa Pacífico)
    # ---------------------------------------------------------
    print("\n" + "="*65)
    print("  ESTACIÓN 7GT-EEP — SAN LUIS TALPA")
    print("="*65)

    eep = MeteoWeatherLink(
        nombre_estacion   = "7GT-EEP",
        lat               = 13.4739,
        lon               = -89.0960,
        intervalo_minutos = 5
    )
    eep.cargar_multiples_csv(CSV_EEP)
    eep.limpiar_datos()
    eep.guardar_csv_limpio(os.path.join(CARPETA, "7GT-EEP_limpio.csv"))
    eep.interpolar_datos()
    eep.guardar_csv_interpolado(os.path.join(CARPETA, "7GT-EEP_interpolado.csv"))

    # Estadísticas de temperatura exterior
    stats_temp_eep = eep.estadisticas_columna("Temp")
    print(f"\n📊 Estadísticas Temperatura EEP:")
    print(f"   n      = {stats_temp_eep.get('n', 0):,}")
    print(f"   Media  = {stats_temp_eep.get('media', 0):.2f} °C")
    print(f"   Mín    = {stats_temp_eep.get('minimo', 0):.1f} °C")
    print(f"   Máx    = {stats_temp_eep.get('maximo', 0):.1f} °C")
    print(f"   P25/P75= {stats_temp_eep.get('P25', 0):.1f} / {stats_temp_eep.get('P75', 0):.1f} °C")

    # Rosa de vientos EEP
    rosa_eep = eep.datos_rosa_vientos()
    top_rumbos = sorted(rosa_eep.items(), key=lambda x: -x[1])[:3]
    print(f"\n🌬️  Top 3 rumbos EEP: {top_rumbos}")

    # ---------------------------------------------------------
    # ESTACIÓN UES — Universidad de El Salvador
    # ---------------------------------------------------------
    print("\n" + "="*65)
    print("  ESTACIÓN 7GT-UES — UNIVERSIDAD DE EL SALVADOR")
    print("="*65)

    ues = MeteoWeatherLink(
        nombre_estacion   = "7GT-UES",
        lat               = 13.7179,
        lon               = -89.2018,
        intervalo_minutos = 15
    )
    ues.cargar_multiples_csv(CSV_UES)
    ues.limpiar_datos()
    ues.guardar_csv_limpio(os.path.join(CARPETA, "7GT-UES_limpio.csv"))
    ues.interpolar_datos()
    ues.guardar_csv_interpolado(os.path.join(CARPETA, "7GT-UES_interpolado.csv"))

    stats_temp_ues = ues.estadisticas_columna("Temp")
    print(f"\n📊 Estadísticas Temperatura UES:")
    print(f"   n      = {stats_temp_ues.get('n', 0):,}")
    print(f"   Media  = {stats_temp_ues.get('media', 0):.2f} °C")
    print(f"   Mín    = {stats_temp_ues.get('minimo', 0):.1f} °C")
    print(f"   Máx    = {stats_temp_ues.get('maximo', 0):.1f} °C")

    print("\n✅ Fase 0 / Fase I completada exitosamente.")
