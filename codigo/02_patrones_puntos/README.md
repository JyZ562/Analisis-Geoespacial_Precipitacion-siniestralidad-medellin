# Paso 2 - Patrones de puntos

Temas del curso: patrones de puntos, CSR, KDE, vecino más cercano, función K de Ripley, clustering (DBSCAN).

**Área de estudio:** zona urbana de Medellín (267 barrios, 104,9 km², 77.198 siniestros, el 97 % del total). Los corregimientos son muy grandes y casi vacíos de siniestros, y distorsionarían la comparación con CSR.

```bash
python codigo/02_patrones_puntos/02a_kde_seco_lluvioso.py
python codigo/02_patrones_puntos/02b_ripley_csr.py
python codigo/02_patrones_puntos/02c_dbscan_puntos_criticos.py
```

| Script | Qué hace | Salidas |
|---|---|---|
| `02a_kde_seco_lluvioso.py` | KDE gaussiano (h = 250 m) de los siniestros en días secos y en días lluviosos, y su diferencia. Por comuna, compara el % de siniestros en día lluvioso con el % de días que llovió | `figuras/kde_seco_lluvioso.png`, `comunas_exceso_lluvia.csv`, `datos/procesados/area_urbana.gpkg` |
| `02b_ripley_csr.py` | Índice de vecino más cercano (Clark-Evans) y función L de Ripley contra 99 simulaciones CSR | `figuras/ripley_L.png`, `ripley_L.csv` |
| `02c_dbscan_puntos_criticos.py` | Puntos críticos con DBSCAN (eps = 50 m, mínimo 100 siniestros) y sus características | `figuras/dbscan_puntos_criticos.png`, `puntos_criticos.csv`, `datos/procesados/puntos_criticos.gpkg` |

## Resultados

### 1. Los siniestros no son aleatorios: están muy agrupados (02b)

- **Vecino más cercano:** la distancia media al siniestro más cercano es de 2,6 m, contra 18,4 m si fueran aleatorios. El índice da **R = 0,14**, muy por debajo de 1, lo que indica un patrón fuertemente agrupado.
- **Coordenadas repetidas:** el 83 % de los siniestros comparte coordenada con otro. Se concentran en las mismas intersecciones y direcciones.
- **Función L de Ripley:** la curva de los días secos y la de los lluviosos quedan por encima de la banda CSR **en todas las distancias de 50 a 3.000 m**. El agrupamiento es máximo hacia los 1,9 km, la escala de los corredores viales.
- **Seco contra lluvioso:** las dos curvas casi coinciden. **La lluvia no cambia el patrón de agrupamiento**: los siniestros siguen ocurriendo en los mismos corredores.

![Función L](figuras/ripley_L.png)

### 2. Dónde pesa más la lluvia (02a)

- Las superficies KDE de días secos y lluviosos son casi iguales (correlación r = 0,98). La máxima densidad está en Caribe y en la Terminal del Norte.
- El mapa de diferencia muestra el sur y el centro-occidente en rojo y el nororiente en azul. **Ojo:** parte de ese patrón se debe a que en el sur y el occidente llueve más días.
- **Comparación justa.** Una zona donde llueve más días tendrá, por azar, más siniestros en día lluvioso. Además, 2022 fue mucho más lluvioso (60 % de días con lluvia, contra 40 % en 2023 y 44 % en 2024) y es el año con más registros, porque es el único que incluye los "solo daños". Por eso se compara el **% observado** de siniestros en día lluvioso con el **% esperado**: el % de días lluviosos de cada comuna en cada año, ponderado por los siniestros de cada año.
  - Todos los siniestros urbanos: **52,1 % observado contra 49,8 % esperado, un exceso de +2,3 puntos.**
  - Solo los siniestros con víctimas, que son comparables entre años: **49,8 % contra 47,9 %, un exceso de +1,9 puntos.**
  - **Interpretación:** los días con lluvia tienen algo más de siniestros de lo que les tocaría. El efecto es pequeño pero sistemático.
- **Por comuna** (siniestros con víctimas), el exceso es mayor en comunas planas y de mucho tráfico, y nulo o negativo en las de ladera:

| Comuna | Observado (%) | Esperado (%) | Exceso (pp) |
|---|---|---|---|
| La América | 51,6 | 46,7 | +4,9 |
| Castilla | 49,1 | 45,0 | +4,1 |
| Guayabal | 52,4 | 48,9 | +3,5 |
| Laureles | 51,3 | 47,8 | +3,5 |
| El Poblado | 54,1 | 50,7 | +3,4 |
| … | | | |
| Popular | 46,6 | 47,8 | −1,2 |
| Villa Hermosa | 47,5 | 49,0 | −1,6 |
| Santa Cruz | 43,9 | 45,9 | −2,0 |

  La tabla completa, con todos los siniestros y con solo los que tienen víctimas, está en `comunas_exceso_lluvia.csv`. En las comunas de ladera la lluvia no aumenta el número de siniestros. Una explicación posible es que allí circulan menos vehículos a alta velocidad, pero con estos datos no se puede comprobar.

![KDE](figuras/kde_seco_lluvioso.png)

### 3. Puntos críticos (02c)

- **79 puntos críticos** que concentran **13.224 siniestros, el 17 %** de los urbanos.
- En el mapa se ven alineados sobre el corredor norte-sur del río. **53 están en terreno plano**, 21 en ondulado y 5 en montañoso.
- **Comparados con el resto,** tienen un poco más de siniestros en día lluvioso (52,9 % contra 51,9 %) y una proporción algo menor de graves (80,6 % contra 83,9 %). Esta última comparación mezcla años con distinto registro de "solo daños"; ver el paso 3.
- **Los 5 con más siniestros:** Caribe (496), Los Conquistadores (338), El Chagualo (326), Castilla (324) y Terminal de Transporte (317).

![DBSCAN](figuras/dbscan_puntos_criticos.png)

## Limitaciones

- **"Día lluvioso" es el total del día** en el punto del siniestro, no la lluvia a la hora del siniestro.
- **La función K no tiene corrección de borde.** Por eso la banda CSR baja con la distancia. La prueba sigue siendo válida porque las simulaciones tienen el mismo borde que los datos.
- **El análisis de Ripley usa una muestra de 3.000 siniestros por grupo,** con semilla fija para que sea reproducible.
- **En algunos puntos críticos (p. ej. El Chagualo, pendiente mediana de 40 %) la vía va en puente o viaducto.** La pendiente del DTM es la del terreno de abajo, no la de la vía.
