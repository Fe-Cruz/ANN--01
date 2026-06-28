import numpy as np
import matplotlib.pyplot as plt

import math

class Estadistica:
    """
    Clase para análisis estadístico y numérico sin dependencias externas.
    Diseñada con lógica algorítmica pura (Merge Sort, ciclos for/while).
    
    Métodos organizados en el orden del diagrama:
    1. Media
    2. Desviación Estándar (con y sin media)
    3. Varianza
    4. Mínimo y máximo
    5. Percentiles
    6. Buscar valores
    7. Ordenar
    8. Rango
    9. Mediana
    """
    
    def __init__(self, datos=None):
        """
        Inicializa la clase Estadistica con datos flexibles.
        
        Args:
            datos: Puede ser lista, numpy array, objeto Matriz, o None
        """
        if datos is None:
            self.datos = []
        elif hasattr(datos, '__class__') and datos.__class__.__name__ == 'Matriz':
            self.datos = datos.datos.flatten().tolist()
            print(f"✅ Datos cargados desde Matriz ({len(self.datos)} elementos)")
        elif isinstance(datos, np.ndarray):
            self.datos = datos.flatten().tolist()
        elif isinstance(datos, list):
            self.datos = datos
        else:
            try:
                self.datos = list(datos)
            except:
                print("⚠️ Advertencia: No se pudo procesar el tipo de datos. Inicializando vacío.")
                self.datos = []
        
        self.datos_ordenados = []
        self.n = len(self.datos)

    # =========================================================
    # 1. MEDIA
    # =========================================================
    def media(self, arreglo=None):
        """Calcula el promedio aritmético a puro ciclo."""
        datos_usar = arreglo if arreglo is not None else self.datos
        if not datos_usar:
            return 0.0
        
        suma = 0.0
        for val in datos_usar:
            suma += val
        return suma / len(datos_usar)

    # =========================================================
    # 2. DESVIACIÓN ESTÁNDAR (CON Y SIN MEDIA)
    # =========================================================
    def desviacion_estandar(self, muestral=True):
        """
        Desviación estándar clásica (CON media). Es la raíz de la varianza.
        """
        var = self.varianza(muestral)
        return var ** 0.5

    def desviacion_estandar_optimizada(self, muestral=True):
        """
        Desviación estándar usando fórmula OPTIMIZADA (algoritmo del programa C que compartió en la plataforma).
        
        Fórmula equivalente pero más eficiente:
        s = sqrt((Σ(x²) - (Σ(x))²/n) / (n-1))
        
        Ventaja: Evita calcular explícitamente la media (UN SOLO CICLO).
        Equivalente matemáticamente a la clásica pero optimizada.
        
        Este es el método que usa el programa de  Phd. Pocasangre en C:
        ────────────────────────────────────────
        sum2 = Σ(a[i]²)
        sum  = Σ(a[i])
        s = ( sum2 - sum * sum / n ) / (n - 1);
        desv_est = sqrt(s);
        ────────────────────────────────────────
        """
        if not self.datos:
            return 0.0
        
        n = len(self.datos)
        sum_a = 0.0          # sum  en C
        sum2_a = 0.0         # sum2 en C
        
        #UN SOLO CICLO: calcula suma y suma_cuadrados simultáneamente
        for val in self.datos:
            sum_a += val
            sum2_a += val * val
        
        #Fórmula del C, traducida a Python variables
        # s = ( sum2 - sum * sum / n ) / (n - 1);
        numerador = sum2_a - (sum_a * sum_a) / n
        denominador = (n - 1) if muestral else n
        
        if denominador == 0:
            return 0.0
        
        varianza_optimizada = numerador / denominador
        return varianza_optimizada ** 0.5

    def error_estandar_estimado(self, y_reales, y_predichos, grado_polinomio=1):
        """
        Desviación estándar de residuos (Sy/x).
        Calcula la desviación respecto a una curva de regresión, NO respecto a la media.
        Esto es de los métodos numéricos de Chapra.
        """
        if len(y_reales) != len(y_predichos):
            print("❌ Error: Las listas de reales y predichos deben tener el mismo tamaño.")
            return None
        
        n = len(y_reales)
        suma_residuos_cuadrados = 0.0
        
        for i in range(n):
            suma_residuos_cuadrados += (y_reales[i] - y_predichos[i]) ** 2
        
        denominador = n - (grado_polinomio + 1)
        
        if denominador <= 0:
            print("⚠️ Advertencia: Grado de polinomio muy alto para esta cantidad de datos.")
            return None
        
        return (suma_residuos_cuadrados / denominador) ** 0.5

    # =========================================================
    # 3. VARIANZA
    # =========================================================
    def varianza(self, muestral=True):
        """
        Calcula la varianza.
        Si muestral=True divide entre (n-1). Si es False divide entre n.
        """
        if not self.datos:
            return 0.0
        
        promedio = self.media()
        suma_cuadrados = 0.0
        
        for val in self.datos:
            suma_cuadrados += (val - promedio) ** 2
        
        n = len(self.datos)
        denominador = (n - 1) if muestral else n
        
        if denominador == 0:
            return 0.0
        
        return suma_cuadrados / denominador

    # =========================================================
    # 4. MÍNIMO Y MÁXIMO
    # =========================================================
    def minimo_maximo(self):
        """Calcula el mínimo y máximo recorriendo el arreglo con un ciclo for."""
        if not self.datos:
            return None, None
        
        min_val = self.datos[0]
        max_val = self.datos[0]
        
        for val in self.datos:
            if val < min_val:
                min_val = val
            if val > max_val:
                max_val = val
        
        return min_val, max_val

    # =========================================================
    # 5. PERCENTILES
    # =========================================================
    def percentil(self, k):
        """
        Calcula el percentil 'k' (ej. 25, 50, 75).
        Requiere que los datos estén ordenados y usa interpolación lineal.
        """
        if not self.datos_ordenados:
            self.ordenar()
        
        n = len(self.datos_ordenados)
        posicion_real = (k / 100.0) * (n - 1)
        
        idx_inferior = int(posicion_real)
        idx_superior = idx_inferior + 1 if idx_inferior < n - 1 else idx_inferior
        
        fraccion = posicion_real - idx_inferior
        
        valor_inf = self.datos_ordenados[idx_inferior]
        valor_sup = self.datos_ordenados[idx_superior]
        
        return valor_inf + fraccion * (valor_sup - valor_inf)

    def cuartiles(self):
        """Calcula Q1, Q2 (mediana) y Q3 en una sola llamada."""
        if not self.datos_ordenados:
            self.ordenar()
        
        return {
            'Q1': self.percentil(25),
            'Q2': self.percentil(50),
            'Q3': self.percentil(75)
        }

    def rango_intercuartil(self):
        """Calcula el rango intercuartil (IQR = Q3 - Q1)."""
        q = self.cuartiles()
        return q['Q3'] - q['Q1']

    # =========================================================
    # 6. BUSCAR VALORES
    # =========================================================
    def buscar_intervalo(self, limite_inf, limite_sup):
        """
        Busca valores que caigan dentro del intervalo cerrado [limite_inf, limite_sup].
        Retorna una lista de tuplas (indice_original, valor).
        """
        resultados = []
        for i in range(len(self.datos)):
            if limite_inf <= self.datos[i] <= limite_sup:
                resultados.append((i, self.datos[i]))
        return resultados

    # =========================================================
    # 7. ORDENAR (MERGE SORT - O(n log n))
    # =========================================================
    def ordenar(self, verbose=True):
        """
        Inicia el ordenamiento Merge Sort y guarda el resultado en self.datos_ordenados.
        Mantiene self.datos original intacto por si se necesita el orden cronológico.

        Args:
            verbose: Si True imprime progreso. False para uso interno en bucles.

        Para 5 millones de datos:
        - Tiempo: ~5 segundos en Python puro
        - Memoria: ~40 MB
        """
        if not self.datos:
            if verbose:
                print("Advertencia: No hay datos para ordenar")
            return []

        if verbose:
            print(f"⏳ Ordenando {len(self.datos):,} datos mediante Merge Sort...")
        self.datos_ordenados = self._merge_sort(self.datos)
        if verbose:
            print(f" {len(self.datos_ordenados):,} datos ordenados exitosamente")
        return self.datos_ordenados

    def _merge_sort(self, arreglo):
        """Método interno (privado) recursivo que divide el arreglo."""
        if len(arreglo) <= 1:
            return arreglo
        
        medio = len(arreglo) // 2
        mitad_izquierda = self._merge_sort(arreglo[:medio])
        mitad_derecha = self._merge_sort(arreglo[medio:])
        
        return self._mezclar(mitad_izquierda, mitad_derecha)

    def _mezclar(self, izquierda, derecha):
        """Método interno que combina dos arreglos ordenados (lógica pura con while)."""
        resultado = []
        i = 0
        j = 0
        
        while i < len(izquierda) and j < len(derecha):
            if izquierda[i] < derecha[j]:
                resultado.append(izquierda[i])
                i += 1
            else:
                resultado.append(derecha[j])
                j += 1
        
        resultado.extend(izquierda[i:])
        resultado.extend(derecha[j:])
        return resultado
    
    # =========================================================
    # 8. RANGO (INTERVALO)
    # =========================================================
    def rango(self):
        """
        Calcula el rango (intervalo) de los datos: máximo - mínimo.
        Es una medida simple de dispersión.
        """
        if not self.datos:
            return None
        
        min_val, max_val = self.minimo_maximo()
        return max_val - min_val
 
    # =========================================================
    # 9. MEDIANA
    # =========================================================
    def mediana(self):
        """
        Calcula la mediana (valor central) de los datos.
        
        - Si n es impar: elemento del medio
        - Si n es par: promedio de dos elementos centrales
        
        Requiere que los datos estén ordenados.
        """
        if not self.datos:
            return None
        
        if not self.datos_ordenados:
            self.ordenar()
        
        n = len(self.datos_ordenados)
        
        if n % 2 == 1:
            # n es impar: retorna elemento del medio
            return self.datos_ordenados[n // 2]
        else:
            # n es par: promedia los dos elementos centrales
            mid1 = self.datos_ordenados[n // 2 - 1]
            mid2 = self.datos_ordenados[n // 2]
            return (mid1 + mid2) / 2.0
 
    # =========================================================
    # 10. MODA
    # =========================================================
    def moda(self):
        """
        Calcula la moda (valor más frecuente) de los datos.
        
        Retorna:
        - Un valor si hay una única moda
        - Lista de valores si hay múltiples modas
        - None si no hay datos
        """
        if not self.datos:
            return None
        
        # Contar frecuencias con diccionario puro (sin librerías)
        frecuencias = {}
        
        for val in self.datos:
            # Redondear a 1 decimal para variables continuas meteorológicas
            # (criterio del PDF: evitar dispersión infinita en variables continuas)
            val_redondeado = round(val, 1)
            if val_redondeado in frecuencias:
                frecuencias[val_redondeado] += 1
            else:
                frecuencias[val_redondeado] = 1
        
        # Encontrar la frecuencia máxima
        max_freq = 0
        for freq in frecuencias.values():
            if freq > max_freq:
                max_freq = freq
        
        # Encontrar todos los valores con frecuencia máxima
        modas = []
        for val, freq in frecuencias.items():
            if freq == max_freq:
                modas.append(val)
        
        # Retornar un solo valor si hay una moda, lista si hay varias
        if len(modas) == 1:
            return modas[0]
        elif len(modas) > 1:
            return sorted(modas)
        
        return None
 
    # =========================================================
    # 11. COEFICIENTE DE VARIACIÓN
    # =========================================================
    def coeficiente_variacion(self):
        """
        Calcula el coeficiente de variación (CV).
        
        CV = (desviación_estándar / media) × 100%
        
        Mide la dispersión relativa respecto a la media.
        Útil para comparar variabilidad entre conjuntos con diferentes escalas.
        
        Retorna:
        - Valor en porcentaje
        - None si la media es 0 (división por cero)
        """
        if not self.datos:
            return None
        
        media_val = self.media()
        
        if media_val == 0:
            print("⚠️ Advertencia: Media es cero, no se puede calcular CV")
            return None
        
        desv_est = self.desviacion_estandar(muestral=True)
        cv = (desv_est / abs(media_val)) * 100.0
        
        return cv
 
    # =========================================================
    # 12. LIMPIEZA DE DATOS: DETECCIÓN DE OUTLIERS (IQR)
    # =========================================================
    def detectar_outliers_iqr(self, factor=1.5):
        """
        Detecta outliers (valores atípicos) usando el método IQR.
        
        IQR (Rango Intercuartil) = Q3 - Q1
        
        Límites:
        - Inferior = Q1 - factor × IQR
        - Superior = Q3 + factor × IQR
        
        Valores fuera de estos límites son outliers.
        
        Args:
            factor: Multiplicador del IQR (típico: 1.5)
        
        Retorna:
            Lista de tuplas (índice_original, valor, tipo)
            donde tipo es "bajo" o "alto"
        """
        if not self.datos:
            return []
        
        if not self.datos_ordenados:
            self.ordenar()
        
        q = self.cuartiles()
        q1 = q['Q1']
        q3 = q['Q3']
        iqr = q3 - q1
        
        limite_inferior = q1 - factor * iqr
        limite_superior = q3 + factor * iqr
        
        outliers = []
        
        for i, val in enumerate(self.datos):
            if val < limite_inferior:
                outliers.append((i, val, "bajo"))
            elif val > limite_superior:
                outliers.append((i, val, "alto"))
        
        return outliers
 
    def remover_outliers_iqr(self, factor=1.5):
        """
        Remueve outliers detectados por IQR y retorna nuevos datos limpios.
        
        No modifica self.datos, retorna una nueva lista.
        """
        if not self.datos:
            return []
        
        outliers = self.detectar_outliers_iqr(factor)
        indices_outliers = set(idx for idx, _, _ in outliers)
        
        datos_limpios = [val for i, val in enumerate(self.datos) 
                         if i not in indices_outliers]
        
        return datos_limpios
 
    # =========================================================
    # 13. INTERPOLACIÓN - LINEAL (NEWTON)
    # =========================================================
    def interpolar_lineal(self, x_puntos, y_puntos, x_incognita):
        """
        Interpolación Lineal basada en Newton (grado 1).
        
        Fórmula:
        f1(x) = f(x0) + [f(x1) - f(x0)] / (x1 - x0) * (x - x0)
        
        Requiere exactamente 2 puntos para interpolar.
        
        Args:
            x_puntos: Lista con 2 valores x conocidos
            y_puntos: Lista con 2 valores y conocidos
            x_incognita: Valor de x donde queremos estimar y
        
        Retorna:
            Valor interpolado en x_incognita
        """
        if len(x_puntos) != 2 or len(y_puntos) != 2:
            print("❌ Error: Interpolación lineal requiere exactamente 2 puntos")
            return None
        
        x0, x1 = x_puntos[0], x_puntos[1]
        y0, y1 = y_puntos[0], y_puntos[1]
        
        if x0 == x1:
            print("❌ Error: Los valores x no pueden ser iguales")
            return None
        
        # Fórmula de Newton (interpolación lineal)
        pendiente = (y1 - y0) / (x1 - x0)
        y_interpolada = y0 + pendiente * (x_incognita - x0)
        
        return y_interpolada
 
    # =========================================================
    # 14. INTERPOLACIÓN - CUADRÁTICA (NEWTON)
    # =========================================================
    def interpolar_cuadratica(self, x_puntos, y_puntos, x_incognita):
        """
        Interpolación Cuadrática basada en Newton (grado 2).
        
        Fórmula:
        f2(x) = b0 + b1(x - x0) + b2(x - x0)(x - x1)
        
        donde:
        b0 = f(x0)
        b1 = f[x1, x0] = (f(x1) - f(x0)) / (x1 - x0)
        b2 = f[x2, x1, x0] = [(f(x2) - f(x1))/(x2 - x1) - f[x1, x0]] / (x2 - x0)
        
        Requiere exactamente 3 puntos.
        
        Args:
            x_puntos: Lista con 3 valores x conocidos
            y_puntos: Lista con 3 valores y conocidos
            x_incognita: Valor de x donde queremos estimar y
        
        Retorna:
            Valor interpolado en x_incognita
        """
        if len(x_puntos) != 3 or len(y_puntos) != 3:
            print("❌ Error: Interpolación cuadrática requiere exactamente 3 puntos")
            return None
        
        x0, x1, x2 = x_puntos[0], x_puntos[1], x_puntos[2]
        y0, y1, y2 = y_puntos[0], y_puntos[1], y_puntos[2]
        
        # Calcular b0
        b0 = y0
        
        # Calcular b1 (primera diferencia dividida)
        if x1 == x0:
            print("❌ Error: x0 y x1 no pueden ser iguales")
            return None
        b1 = (y1 - y0) / (x1 - x0)
        
        # Calcular b2 (segunda diferencia dividida)
        if x2 == x0:
            print("❌ Error: x0 y x2 no pueden ser iguales")
            return None
        
        # Primera diferencia de segundo nivel
        if x2 == x1:
            print("❌ Error: x1 y x2 no pueden ser iguales")
            return None
        
        primera_diff_2 = (y2 - y1) / (x2 - x1)
        b2 = (primera_diff_2 - b1) / (x2 - x0)
        
        # Evaluar el polinomio en x_incognita
        y_interpolada = b0 + b1 * (x_incognita - x0) + b2 * (x_incognita - x0) * (x_incognita - x1)
        
        return y_interpolada
 
    # =========================================================
    # 15. INTERPOLACIÓN - LAGRANGE (GENERAL)
    # =========================================================
    def interpolar_lagrange(self, x_puntos, y_puntos, x_incognita):
        """
        Interpolación Polinomial de Lagrange (n-ésimo grado).
        
        Fórmula:
        fn(x) = Σ Li(x) * f(xi)  donde i = 0 a n
        
        Li(x) = Π (x - xj) / (xi - xj)  donde j = 0 a n, j ≠ i
        
        Ventaja: Evita calcular diferencias divididas
        
        Args:
            x_puntos: Lista con valores x conocidos (n+1 puntos)
            y_puntos: Lista con valores y conocidos
            x_incognita: Valor de x donde queremos estimar y
        
        Retorna:
            Valor interpolado en x_incognita
        """
        if len(x_puntos) != len(y_puntos):
            print("❌ Error: x_puntos e y_puntos deben tener igual longitud")
            return None
        
        if len(x_puntos) < 2:
            print("❌ Error: Se requieren al menos 2 puntos")
            return None
        
        n = len(x_puntos)
        y_interpolada = 0.0
        
        # Calcular cada término Li(x) * f(xi)
        for i in range(n):
            # Calcular Li(x)
            Li = 1.0
            
            for j in range(n):
                if i != j:
                    if x_puntos[i] == x_puntos[j]:
                        print(f"❌ Error: x_puntos[{i}] y x_puntos[{j}] no pueden ser iguales")
                        return None
                    
                    Li *= (x_incognita - x_puntos[j]) / (x_puntos[i] - x_puntos[j])
            
            # Sumar el término al resultado
            y_interpolada += Li * y_puntos[i]
        
        return y_interpolada
 
    # =========================================================
    # 16. DIAGRAMA DE FRECUENCIAS (CON MATPLOTLIB)
    # =========================================================
    def diagrama_frecuencias(self, bins=20, titulo="Diagrama de Frecuencias", 
                            xlabel="Valor", ylabel="Frecuencia", mostrar=True):
        """
        Genera un histograma (diagrama de frecuencias) usando matplotlib.
        
        Args:
            bins: Número de intervalos (default: 20)
            titulo: Título del gráfico
            xlabel: Etiqueta eje x
            ylabel: Etiqueta eje y
            mostrar: Si True, muestra el gráfico; si False, retorna la figura
        
        Retorna:
            matplotlib.figure.Figure si mostrar=False, None si mostrar=True
        """
        if not self.datos:
            print("⚠️ Advertencia: No hay datos para graficar")
            return None
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Crear histograma
        n, bins_edges, patches = ax.hist(self.datos, bins=bins, edgecolor='black', 
                                         alpha=0.7, color='steelblue')
        
        # Personalizar gráfico
        ax.set_title(titulo, fontsize=14, fontweight='bold')
        ax.set_xlabel(xlabel, fontsize=12)
        ax.set_ylabel(ylabel, fontsize=12)
        ax.grid(axis='y', alpha=0.3)
        
        # Agregar estadísticas en el título
        media_val = self.media()
        mediana_val = self.mediana()
        
        if media_val is not None:
            ax.axvline(media_val, color='red', linestyle='--', linewidth=2, label=f'Media: {media_val:.2f}')
        if mediana_val is not None:
            ax.axvline(mediana_val, color='green', linestyle='--', linewidth=2, label=f'Mediana: {mediana_val:.2f}')
        
        ax.legend()
        
        if mostrar:
            plt.tight_layout()
            plt.show()
            return None
        else:
            return fig
    
    # =========================================================
    # REGLA DE STURGES - Cálculo óptimo de bins para histogramas
    # =========================================================
    # =========================================================
    # 17. RAÍZ CUADRADA ITERATIVA — MÉTODO BABILÓNICO
    # =========================================================
    def raiz_babilonica(self, S: float, tol: float = 1e-12, max_iter: int = 200):
        """
        Calcula √S mediante el Método Babilónico (Herón de Alejandría, ~60 d.C.).

        Estimación inicial: x₀ = S/2
        Fórmula iterativa: x_{n+1} = (x_n + S/x_n) / 2

        La convergencia es cuadrática: el número de dígitos correctos
        se duplica en cada iteración.

        Criterio de parada: |x_{n+1} - x_n| / |x_{n+1}| < tol

        Args:
            S       : Valor cuyo √ se desea calcular (tipicamente la varianza σ²).
            tol     : Tolerancia de convergencia (default: 1e-12).
            max_iter: Máximo de iteraciones permitidas.

        Returns:
            Tupla (raiz, iteraciones) donde:
              raiz       : float — resultado final aproximado de √S
              iteraciones: list[dict] — historial con claves
                           'iter' (nro), 'xn' (aproximación), 'error_rel' (% relativo)
        """
        if S < 0:
            return None, []
        if S == 0:
            return 0.0, [{"iter": 0, "xn": 0.0, "error_rel": 0.0}]

        x = S / 2.0          # estimación inicial Babilónica
        historial = []

        for k in range(1, max_iter + 1):
            x_new = (x + S / x) / 2.0
            err_rel = abs(x_new - x) / abs(x_new) * 100.0
            historial.append({"iter": k, "xn": x_new, "error_rel": err_rel})
            x = x_new
            if err_rel < tol * 100.0:   # convertir tol a %
                break

        return x, historial

    # =========================================================
    # 18. RAÍZ CUADRADA ITERATIVA — NEWTON-RAPHSON
    # =========================================================
    def raiz_newton_raphson(self, S: float, tol: float = 1e-12, max_iter: int = 200):
        """
        Calcula √S mediante Newton-Raphson aplicado a f(x) = x² - S = 0.

        Estimación inicial: x₀ = 1.0  (diferente de Babilónico → trayectoria distinta)
        Derivada:          f'(x) = 2x
        Actualización:     x_{n+1} = x_n - f(x_n)/f'(x_n)
                                    = x_n - (x_n² - S)/(2·x_n)
                                    = (x_n + S/x_n) / 2

        La fórmula es algebraicamente idéntica al Método Babilónico, pero
        se deriva analíticamente desde la linearización de f(x) = x² - S.
        El x₀ diferente produce trayectorias de convergencia distintas para
        σ² grandes (lluvia, radiación solar).

        Args:
            S       : Valor cuyo √ se desea calcular.
            tol     : Tolerancia de convergencia (default: 1e-12).
            max_iter: Máximo de iteraciones permitidas.

        Returns:
            Tupla (raiz, iteraciones) donde iteraciones tiene claves
            'iter', 'xn', 'error_rel', 'fx' (valor de f(xₙ) = xₙ² − S).
        """
        if S < 0:
            return None, []
        if S == 0:
            return 0.0, [{"iter": 0, "xn": 0.0, "error_rel": 0.0, "fx": 0.0}]

        x = 1.0              # estimación inicial Newton-Raphson
        historial = []

        for k in range(1, max_iter + 1):
            fx    = x * x - S
            fpx   = 2.0 * x
            x_new = x - fx / fpx          # x_{n+1} = (x_n + S/x_n) / 2
            err_rel = abs(x_new - x) / abs(x_new) * 100.0
            historial.append({
                "iter":      k,
                "xn":        x_new,
                "fx":        fx,
                "error_rel": err_rel,
            })
            x = x_new
            if err_rel < tol * 100.0:
                break

        return x, historial

    # =========================================================
    # 19. MÉTODOS DE BÚSQUEDA DE RAÍCES GENERALES
    # =========================================================

    @staticmethod
    def biseccion(func, a, b, tol=1e-6, max_iter=100):
        """
        Bisección: divide [a,b] a la mitad en cada iteración.
        Requiere f(a)*f(b) < 0 (Teorema de Bolzano).
        Convergencia: O(log((b-a)/tol)).

        Args:
            func    : f(x) cuya raíz se busca.
            a, b    : Extremos del intervalo (signos opuestos).
            tol     : Tolerancia del semiancho del intervalo.
            max_iter: Límite de iteraciones.

        Returns:
            (raiz, historial, convergio) o None si f(a)*f(b) >= 0.
            historial: lista de tuplas (iteracion, c, error).
        """
        if func(a) * func(b) >= 0:
            print("❌ Bisección: f(a) y f(b) deben tener signos opuestos.")
            return None

        historial = []
        c = a
        convergio = False

        for k in range(1, max_iter + 1):
            c = (a + b) / 2.0
            fc = func(c)
            error = (b - a) / 2.0
            historial.append((k, c, error))

            if error < tol or fc == 0.0:
                convergio = True
                break

            if func(a) * fc < 0:
                b = c
            else:
                a = c

        return c, historial, convergio

    @staticmethod
    def falsa_posicion(func, a, b, tol=1e-6, max_iter=100):
        """
        Falsa posición (Regula Falsi): interpola linealmente entre
        (a, f(a)) y (b, f(b)) para estimar la raíz.
        Converge más rápido que bisección manteniendo garantía de signo.

        Args:
            func    : f(x).
            a, b    : Extremos del intervalo (f(a)*f(b) < 0).
            tol     : Tolerancia del error relativo.
            max_iter: Límite de iteraciones.

        Returns:
            (raiz, historial, convergio) o None si f(a)*f(b) >= 0.
        """
        if func(a) * func(b) >= 0:
            print("❌ Falsa posición: f(a) y f(b) deben tener signos opuestos.")
            return None

        historial = []
        c = a
        c_prev = a
        convergio = False

        for k in range(1, max_iter + 1):
            fa, fb = func(a), func(b)
            c = b - fb * (b - a) / (fb - fa)
            fc = func(c)

            error = abs(c - c_prev) / abs(c) if c != 0 else abs(c - c_prev)
            historial.append((k, c, error))

            if error < tol or fc == 0.0:
                convergio = True
                break

            if fa * fc < 0:
                b = c
            else:
                a = c
            c_prev = c

        return c, historial, convergio

    @staticmethod
    def secante(func, x0, x1, tol=1e-6, max_iter=100):
        """
        Secante: aproxima f'(x) con diferencia finita entre dos puntos.
        No requiere la derivada analítica. Convergencia superlineal (~1.618).

        Fórmula: x_{k+1} = x_k - f(x_k)*(x_k - x_{k-1}) / (f(x_k) - f(x_{k-1}))

        Args:
            func    : f(x).
            x0, x1  : Dos estimaciones iniciales distintas.
            tol     : Tolerancia del error relativo.
            max_iter: Límite de iteraciones.

        Returns:
            (raiz, historial, convergio).
        """
        historial = []
        convergio = False
        x2 = x1

        for k in range(1, max_iter + 1):
            f0, f1 = func(x0), func(x1)
            denominador = f1 - f0

            if abs(denominador) < 1e-14:
                print(f"⚠️ Secante: denominador ≈ 0 en iteración {k}.")
                break

            x2 = x1 - f1 * (x1 - x0) / denominador
            error = abs(x2 - x1) / abs(x2) if x2 != 0 else abs(x2 - x1)
            historial.append((k, x2, error))

            if error < tol:
                convergio = True
                break

            x0, x1 = x1, x2

        return x2, historial, convergio

    @staticmethod
    def punto_fijo(g, x0, tol=1e-6, max_iter=100):
        """
        Punto fijo: reescribe f(x)=0 como x=g(x) e itera x_{k+1} = g(x_k).
        Converge si |g'(x*)| < 1 en la vecindad de la raíz x*.

        Args:
            g       : Función de iteración g(x).
            x0      : Estimación inicial.
            tol     : Tolerancia del error relativo.
            max_iter: Límite de iteraciones.

        Returns:
            (raiz, historial, convergio).
        """
        historial = []
        convergio = False
        x = x0

        for k in range(1, max_iter + 1):
            x_nuevo = g(x)
            error = abs(x_nuevo - x) / abs(x_nuevo) if x_nuevo != 0 else abs(x_nuevo - x)
            historial.append((k, x_nuevo, error))

            if error < tol:
                convergio = True
                x = x_nuevo
                break

            x = x_nuevo

        return x, historial, convergio

    @staticmethod
    def sturges_bins(n):
        """
        Calcula el número óptimo de bins para un histograma
        usando la REGLA DE STURGES.
        
        Fórmula: k = 1 + 3.322 × log₁₀(n)
        
        Args:
            n (int): Número de observaciones
        
        Returns:
            int: Número óptimo de bins
        
        Ejemplo:
            >>> stats = Estadistica(datos)
            >>> k = stats.sturges_bins(len(datos))
            >>> plt.hist(datos, bins=k)
        """
        if n < 1:
            return 1
        
        if n == 1:
            return 1
        
        # Calcular: k = 1 + 3.322 × log₁₀(n)
        log_n = math.log10(n)
        k_real = 1 + 3.322 * log_n
        k = max(1, round(k_real))
        
        return k
    
    @staticmethod
    def sturges_info(n, verbose=True):
        """
        Muestra información detallada del cálculo de Sturges.
        
        Args:
            n (int): Número de observaciones
            verbose (bool): Si True, imprime; si False, retorna dict
        
        Returns:
            dict: Información del cálculo
        """
        if n < 1:
            raise ValueError(f"Error: n debe ser ≥ 1")
        
        log_n = math.log10(n) if n > 1 else 0
        k_real = 1 + 3.322 * log_n
        k = max(1, round(k_real))
        
        info = {
            'n_observaciones': n,
            'log10_n': log_n,
            'k_teorico': k_real,
            'k_final': k
        }
        
        if verbose:
            print(f"\n📊 REGLA DE STURGES")
            print(f"   Observaciones (n):  {n}")
            print(f"   log₁₀(n):           {log_n:.4f}")
            print(f"   k = 1 + 3.322×{log_n:.4f} = {k_real:.2f}")
            print(f"   Bins redondeados:   {k} ✅\n")
        
        return info
        