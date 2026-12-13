# Paso 2 - Patrones de puntos

Temas del curso: patrones de puntos, CSR, KDE, vecino más cercano, función K de Ripley y clustering (DBSCAN).

**Datos:** los **64.244 siniestros urbanos con víctimas** (base de análisis, ver `datos/siniestros/depurados/`), en los 267 barrios urbanos (104,9 km²). Los corregimientos son muy grandes y casi vacíos de siniestros, y distorsionarían la comparación con CSR.

```bash
python codigo/02_patrones_puntos/02a_kde_seco_lluvioso.py
python codigo/02_patrones_puntos/02b_ripley_csr.py
python codigo/02_patrones_puntos/02c_dbscan_puntos_criticos.py
```

| Script | Qué hace | Salidas |
|---|---|---|
| `02a_kde_seco_lluvioso.py` | KDE gaussiano (h = 250 m) de los siniestros en días secos y lluviosos, y su diferencia. Por comuna, compara el % observado de siniestros en día lluvioso con el % esperado según cuántos días llovió | `figuras/kde_seco_lluvioso.png`, `comunas_exceso_lluvia.csv`, `datos/procesados/area_urbana.gpkg` |
| `02b_ripley_csr.py` | Índice de vecino más cercano (Clark-Evans) y función L de Ripley contra 99 simulaciones CSR | `figuras/ripley_L.png`, `ripley_L.csv` |
| `02c_dbscan_puntos_criticos.py` | Puntos críticos con DBSCAN (eps = 50 m, mínimo 100 siniestros con víctimas) | `figuras/dbscan_puntos_criticos.png`, `puntos_criticos.csv`, `datos/procesados/puntos_criticos.gpkg` |

## Resultados

### 1. Los siniestros no son aleatorios: están muy agrupados (02b)

- **Vecino más cercano:** la distancia media al siniestro más cercano es de 3,2 m, contra 20,2 m si fueran aleatorios. El índice da **R = 0,16**, muy por debajo de 1, lo que indica un patrón fuertemente agrupado.
- **Coordenadas repetidas:** el 80,7 % de los siniestros comparte coordenada con otro. Se concentran en las mismas intersecciones y direcciones.
- **Función L de Ripley:** las curvas de días secos y lluviosos están por encima de la banda CSR **en todas las distancias, de 50 a 3.000 m**. El agrupamiento es máximo entre 1,7 y 1,9 km, la escala de los corredores viales.
- **Seco contra lluvioso:** las dos curvas son muy parecidas. **La lluvia no cambia el patrón de agrupamiento.**

![Función L](figuras/ripley_L.png)

### 2. Dónde pesa más la lluvia (02a)

- Las superficies KDE de días secos y lluviosos son casi iguales (correlación r = 0,98). La máxima densidad está en Caribe y en la Terminal del Norte.
- El mapa de diferencia muestra el sur y el centro-occidente en rojo. **Ojo:** parte de ese patrón se debe a que allí llueve más días.
- **Comparación justa.** Una zona donde llueve más días tendrá, por azar, más siniestros en día lluvioso. Además, 2022 fue mucho más lluvioso que los otros años (60 % de días con lluvia, contra 40 % en 2023 y 44 % en 2024). Por eso el **% esperado** se calcula con el % de días lluviosos de cada comuna en cada año, ponderado por los siniestros de cada año.
  - **Zona urbana: 49,8 % observado contra 47,9 % esperado, un exceso de +1,9 puntos.** Los días con lluvia tienen algo más de siniestros con víctimas de lo que les tocaría.
- **Por comuna,** el exceso es mayor en comunas planas y de mucho tráfico, y nulo o negativo en las de ladera:

| Comuna | Observado (%) | Esperado (%) | Exceso (pp) |
|---|---|---|---|
| La América | 51,6 | 46,7 | +4,9 |
| Castilla | 49,1 | 45,0 | +4,2 |
| Guayabal | 52,4 | 48,9 | +3,5 |
| Laureles | 51,3 | 47,8 | +3,5 |
| El Poblado | 54,0 | 50,7 | +3,4 |
| … | | | |
| Popular | 46,6 | 47,8 | −1,2 |
| Villa Hermosa | 47,5 | 49,0 | −1,6 |
| Santa Cruz | 43,9 | 45,9 | −2,0 |

  La tabla completa está en `comunas_exceso_lluvia.csv`. En las comunas de ladera la lluvia no aumenta el número de siniestros. Este patrón se prueba por barrio en el paso 4.

![KDE](figuras/kde_seco_lluvioso.png)

### 3. Puntos críticos (02c)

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
