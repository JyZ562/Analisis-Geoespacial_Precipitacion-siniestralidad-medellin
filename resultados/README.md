# Resultados

Todas las figuras del trabajo, en el orden en que aparecen en el análisis. Cada una la genera el script indicado.

| Figura | Qué muestra | Script |
|---|---|---|
| `01_mapa_idw.png` | Lluvia interpolada con IDW a partir de las estaciones del SIATA | `codigo/02_lluvia_y_pendiente/02e_mapa_idw.py` |
| `02_mapa_pendiente.png` | Pendiente del terreno (método de Horn, DTM) | `codigo/02_lluvia_y_pendiente/02f_pendiente_siniestros.py` |
| `03_ripley_L.png` | Función L de Ripley frente a la envolvente de aleatoriedad | `codigo/03_patrones_de_puntos/03b_ripley_csr.py` |
| `04_kde_seco_lluvioso.png` | Densidad kernel de siniestros en días secos y lluviosos | `codigo/03_patrones_de_puntos/03a_kde_seco_lluvioso.py` |
| `05_dbscan_puntos_criticos.png` | Puntos críticos detectados con DBSCAN | `codigo/03_patrones_de_puntos/03c_dbscan_puntos_criticos.py` |
| `06_or_lluvia_por_terreno.png` | Odds ratio de la lluvia por tipo de terreno | `codigo/04_regresion_logistica/04a_logistica_gravedad.py` |
| `07_probabilidad_tipica.png` | Probabilidad de un siniestro típico, seco vs. lluvioso | `codigo/04_regresion_logistica/04a_logistica_gravedad.py` |
| `08_moran_dispersion.png` | Diagrama de dispersión de Moran por barrio | `codigo/05_analisis_por_barrio/05b_moran_lisa.py` |
| `09_lisa_mapas.png` | Agrupamientos LISA por barrio | `codigo/05_analisis_por_barrio/05b_moran_lisa.py` |
| `10_gwr_pendiente.png` | Coeficiente local de la pendiente (GWR) | `codigo/05_analisis_por_barrio/05d_gwr.py` |
| `11_clasificacion_terreno_invias.png` | Clasificación del terreno según el INVÍAS (referencia) | — |

Las copias originales siguen en la carpeta `figuras/` de cada paso.
