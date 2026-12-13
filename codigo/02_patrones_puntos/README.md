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
- **Comparación justa:** en toda la zona urbana, el **52,1 % de los siniestros** ocurrió en día lluvioso, pero solo llovió el **48,1 % de los días**. **Llueve el 48 % de los días y ahí se concentra el 52 % de los siniestros.**
- **Por comuna,** el exceso (% de siniestros en día lluvioso − % de días lluviosos) es mayor en comunas planas y de mucho tráfico:

| Comuna | % siniestros en día lluvioso | % días lluviosos | Exceso (pp) |
|---|---|---|---|
| La América | 53,8 | 46,6 | +7,2 |
| Castilla | 51,5 | 44,5 | +7,0 |
| El Poblado | 56,8 | 50,2 | +6,6 |
| Laureles | 53,7 | 47,4 | +6,3 |
| Guayabal | 54,4 | 48,7 | +5,6 |
| … | | | |
| Popular | 47,9 | 47,0 | +0,9 |
| Villa Hermosa | 48,5 | 48,2 | +0,3 |
| Santa Cruz | 44,9 | 45,3 | −0,4 |

  Las comunas de ladera (Popular, Santa Cruz, Villa Hermosa) casi no tienen exceso. Una explicación posible: allí la lluvia no aumenta tanto la exposición, porque circulan menos carros y motos a alta velocidad. Además, **la pendiente pesa más en la gravedad (paso 1g) que en la frecuencia**.

![KDE](figuras/kde_seco_lluvioso.png)

### 3. Puntos críticos (02c)

- **79 puntos críticos** que concentran **13.224 siniestros, el 17 %** de los urbanos.
- Casi todos están sobre los grandes corredores: la Autopista Sur/Norte, la Regional y la avenida del Ferrocarril. **53 están en terreno plano**, 21 en ondulado y 5 en montañoso.
- **Comparados con el resto,** tienen un poco más de siniestros en día lluvioso (52,9 % contra 51,9 %) y menos graves (80,6 % contra 83,9 %): allí son más frecuentes los choques leves.
- **Los 5 con más siniestros:** Caribe (496), Los Conquistadores (338), El Chagualo (326), Castilla (324) y Terminal de Transporte (317).

![DBSCAN](figuras/dbscan_puntos_criticos.png)

## Limitaciones

- **"Día lluvioso" es el total del día** en el punto del siniestro, no la lluvia a la hora del siniestro.
- **La función K no tiene corrección de borde.** Por eso la banda CSR baja con la distancia. La prueba sigue siendo válida porque las simulaciones tienen el mismo borde que los datos.
- **El análisis de Ripley usa una muestra de 3.000 siniestros por grupo,** con semilla fija para que sea reproducible.
- **En algunos puntos críticos (p. ej. El Chagualo, pendiente mediana de 40 %) la vía va en puente o viaducto.** La pendiente del DTM es la del terreno de abajo, no la de la vía.
