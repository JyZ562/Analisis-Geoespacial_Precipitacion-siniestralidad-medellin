# Paso 3 - Patrones de puntos

Temas del curso: patrones de puntos, CSR, KDE, vecino más cercano, función K de Ripley y clustering (DBSCAN).

**Datos:** los **64.244 siniestros urbanos con víctimas** (base de análisis, ver `datos/siniestros/depurados/`), en los 267 barrios urbanos (104,9 km²). Los corregimientos son muy grandes y casi vacíos de siniestros, y distorsionarían la comparación con CSR.

```bash
python codigo/03_patrones_de_puntos/03a_kde_seco_lluvioso.py
python codigo/03_patrones_de_puntos/03b_ripley_csr.py
python codigo/03_patrones_de_puntos/03c_dbscan_puntos_criticos.py
```

| Script | Qué hace | Salidas |
|---|---|---|
| `03a_kde_seco_lluvioso.py` | KDE gaussiano (h = 250 m) de los siniestros en días secos y lluviosos, y su diferencia. Por comuna, compara el % observado de siniestros en día lluvioso con el % esperado según cuántos días llovió | `figuras/kde_seco_lluvioso.png`, `comunas_exceso_lluvia.csv`, `datos/procesados/area_urbana.gpkg` |
| `03b_ripley_csr.py` | Índice de vecino más cercano (Clark-Evans) y función L de Ripley contra 99 simulaciones CSR | `figuras/ripley_L.png`, `ripley_L.csv` |
| `03c_dbscan_puntos_criticos.py` | Puntos críticos con DBSCAN (eps = 50 m, mínimo 100 siniestros con víctimas) | `figuras/dbscan_puntos_criticos.png`, `puntos_criticos.csv`, `datos/procesados/puntos_criticos.gpkg` |

## Resultados

### 1. Los siniestros no son aleatorios: están muy agrupados (03b)

- **Vecino más cercano:** la distancia media al siniestro más cercano es de 3,2 m, contra 20,2 m si fueran aleatorios. El índice da **R = 0,16**, muy por debajo de 1, lo que indica un patrón fuertemente agrupado.
- **Coordenadas repetidas:** el 80,7 % de los siniestros comparte coordenada con otro. Se concentran en las mismas intersecciones y direcciones.
- **Función L de Ripley:** las curvas de días secos y lluviosos están por encima de la banda CSR **en todas las distancias, de 50 a 3.000 m**. El agrupamiento es máximo entre 1,7 y 1,9 km, la escala de los corredores viales.
- **Seco contra lluvioso:** las dos curvas son muy parecidas. **La lluvia no cambia el patrón de agrupamiento.**

![Función L](figuras/ripley_L.png)

### 2. Dónde pesa más la lluvia (03a)

- Las superficies KDE de días secos y lluviosos son casi iguales (correlación r = 0,98). La máxima densidad está en Caribe y en la Terminal del Norte.
- El mapa de diferencia muestra el sur y el centro-occidente en rojo. **Ojo:** parte de ese patrón se debe a que allí llueve más días.
- **Comparación.** Una zona donde llueve más días tendrá, por azar, más siniestros en día lluvioso. Por eso se compara el **% de siniestros en día lluvioso** con el **% de días que llovió** (IDW, 2022–2024). Si la lluvia no influyera, los dos serían parecidos.
  - **Zona urbana: el 49,8 % de los siniestros ocurrió en día lluvioso, y llovió el 48,1 % de los días.** El exceso es de **+1,7 puntos**: los días con lluvia tienen algo más de siniestros de lo que les tocaría.
- **Por comuna,** el exceso es mayor en comunas planas y de mucho tráfico, y nulo o negativo en las de ladera:

| Comuna | % siniestros en día lluvioso | % días lluviosos | Exceso (pp) |
|---|---|---|---|
| La América | 51,6 | 46,6 | +5,0 |
| Castilla | 49,1 | 44,5 | +4,6 |
| El Poblado | 54,0 | 50,2 | +3,9 |
| Laureles | 51,3 | 47,4 | +3,8 |
| Guayabal | 52,4 | 48,7 | +3,7 |
| … | | | |
| Popular | 46,6 | 47,0 | −0,4 |
| Villa Hermosa | 47,5 | 48,2 | −0,7 |
| Santa Cruz | 43,9 | 45,3 | −1,5 |

  La tabla completa está en `comunas_exceso_lluvia.csv`. En las comunas de ladera la lluvia no aumenta el número de siniestros. Este patrón se prueba por barrio en el paso 5.

![KDE](figuras/kde_seco_lluvioso.png)

### 3. Puntos críticos (03c)

- **54 puntos críticos** concentran **8.325 siniestros con víctimas, el 13,0 %** de los urbanos.
- En el mapa se ven alineados sobre el corredor norte-sur del río. **33 están en terreno plano**, 17 en ondulado y 4 en montañoso.
- **Comparados con el resto:**
  - Tienen el mismo % de siniestros en día lluvioso (49,8 %).
  - Son **más letales**: el **1,02 %** de sus siniestros tiene muertos, contra **0,68 %** afuera.
- **Los 5 con más siniestros con víctimas:** Caribe (413), Castilla (280), El Chagualo (273), Los Conquistadores (258) y Universidad Nacional (250).

![DBSCAN](figuras/dbscan_puntos_criticos.png)

## Limitaciones

- **"Día lluvioso" es el total del día** en el punto del siniestro, no la lluvia a la hora del siniestro.
- **La función K no tiene corrección de borde.** Por eso la banda CSR baja con la distancia. La prueba sigue siendo válida porque las simulaciones tienen el mismo borde que los datos.
- **El análisis de Ripley usa una muestra de 3.000 siniestros por grupo,** con semilla fija para que sea reproducible.
- **En algunos puntos críticos la vía va en puente o viaducto** (p. ej. El Chagualo, pendiente mediana de 40 %). Ahí la pendiente del DTM es la del terreno de abajo, no la de la vía.
