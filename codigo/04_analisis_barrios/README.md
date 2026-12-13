# Paso 4 - Análisis por barrio: autocorrelación y regresión espacial

Temas del curso: matriz de pesos W, I de Moran, LISA, binomial negativa, OLS, pruebas LM, SAR, SEM y GWR.

```bash
python codigo/04_analisis_barrios/04a_tabla_barrios.py
python codigo/04_analisis_barrios/04b_moran_lisa.py
python codigo/04_analisis_barrios/04c_regresion_espacial.py
python codigo/04_analisis_barrios/04d_gwr.py
```

**Datos:** los 267 barrios urbanos y los 64.244 siniestros urbanos con víctimas (base de análisis, sin duplicados; ver `datos/siniestros/depurados/`).

**Matriz W** (`pesos.py`): contigüidad tipo Reina, estandarizada por filas. Cada barrio tiene 5,5 vecinos en promedio. Dos barrios sin vecinos (Alejandro Echavarría y la Cabecera de San Antonio de Prado) se conectan a su barrio más cercano.

## Variables por barrio (04a)

| Variable | Qué es |
|---|---|
| `densidad` / `log_densidad` | Siniestros con víctimas por km² y año (mediana: 190) |
| `pendiente_media_pct` | Pendiente media del terreno (1,7 % a 61 %) |
| `lluvia_anual_mm` | Lluvia media anual por IDW (1.610 a 2.461 mm) |
| **`z_lluvia`** | **Índice de sensibilidad a la lluvia:** siniestros en día lluvioso observados menos esperados, en puntaje z. El esperado usa el % de días lluviosos de cada año en el barrio. z > 1,96 indica un exceso significativo. |

En 32 barrios hay un exceso significativo de siniestros en días lluviosos; por azar se esperarían unos 7. En 4 barrios hay un defecto significativo. El promedio de z es +0,45: la ciudad, en conjunto, tiene más siniestros cuando llueve.

## 1. Autocorrelación espacial (04b)

| Variable | I de Moran | p (999 perm.) | Alto-Alto | Bajo-Bajo |
|---|---|---|---|---|
| Densidad de siniestros (log) | **0,500** | 0,001 | 48 barrios | 28 barrios |
| Sensibilidad a la lluvia (z) | **0,115** | 0,006 | 13 barrios | 14 barrios |

- **Densidad:**
  - Agrupamiento fuerte, con un I de Moran de 0,50.
  - Los barrios Alto-Alto forman un bloque en el centro y el corredor del río (La Candelaria, Aranjuez, Laureles, Castilla), con pendiente media de 10 %.
  - Los Bajo-Bajo están en El Poblado alto, Manrique y Villa Hermosa, con pendiente media de 30 %.
- **Sensibilidad a la lluvia:**
  - Agrupamiento débil pero significativo.
  - Los Alto-Alto, donde la lluvia aumenta los siniestros, son barrios planos (pendiente de 10,7 %) de Robledo, Laureles, Guayabal y El Poblado bajo.
  - Los Bajo-Bajo son de ladera (pendiente de 29,9 %): Villa Hermosa, Santa Cruz y Manrique.

![LISA](figuras/lisa_mapas.png)
![Moran](figuras/moran_dispersion.png)

## 2. Modelos de regresión (04c)

### Conteo de siniestros: Poisson contra binomial negativa

`n_victimas ~ pendiente + lluvia anual + offset(log área)`

- **Hay una sobredispersión enorme:** la razón chi² de Pearson / gl es 81,4, cuando sin sobredispersión sería 1. Por eso Poisson no sirve y se usa la binomial negativa: el AIC baja de 23.083 a 3.260.
- **Binomial negativa:**
  - Cada +10 % de pendiente reduce la densidad de siniestros en 27 % (IRR 0,73; IC 0,69–0,77).
  - La lluvia anual no es significativa (IRR 0,95; p = 0,13).
- **Los residuos siguen autocorrelacionados** (I de Moran = 0,39, p = 0,001). Hay que pasar a modelos espaciales.

### Regresión espacial

| Respuesta | Moran residuos OLS | LM robusto | Mejor modelo (AIC) | Pendiente (+10 %) |
|---|---|---|---|---|
| log densidad | 0,415 (p < 0,001) | solo error (p < 0,001) | **SEM** (AIC 483, contra OLS 568 y SAR 493), λ = 0,63 | −0,36 (p < 0,001) |
| z lluvia | 0,047 (p = 0,14) | ninguno | **OLS** (los modelos espaciales no mejoran) | **−0,26 (p < 0,001)** |

- **Densidad: el modelo SEM es el mejor.**
  - La dependencia espacial está en lo no observado, sobre todo el tráfico, que no tenemos.
  - Ajustando por eso, cada +10 % de pendiente reduce la densidad un 30 % (exp(−0,36) = 0,70). La lluvia anual no es significativa.
  - En el SAR, el efecto de la pendiente se reparte en un efecto directo (−0,22) y uno indirecto sobre los vecinos (−0,27).
- **Sensibilidad a la lluvia: depende de la pendiente.**
  - Cada +10 % de pendiente reduce el z de exceso con lluvia en 0,26. **La lluvia aumenta los siniestros sobre todo en los barrios planos.**
  - Después de controlar la pendiente no queda dependencia espacial, así que basta con OLS.

## 3. GWR (04d)

| Respuesta | Ancho de banda | R² GWR | R² OLS | Barrios con efecto significativo de la pendiente |
|---|---|---|---|---|
| log densidad | 47 barrios | 0,64 | 0,32 | 144 de 267, todos negativos |
| z lluvia | 259 barrios (≈ todos) | 0,09 | 0,07 | 267, todos negativos |

- **Densidad: el efecto de la pendiente varía mucho según la zona.**
  - Es fuerte en las laderas oriental (Manrique, Villa Hermosa, Buenos Aires) y suroriental (El Poblado), y no significativo en el centro-occidente.
  - La GWR duplica el R², de 0,32 a 0,64.
- **Sensibilidad a la lluvia: el efecto es igual en toda la ciudad.**
  - El ancho de banda óptimo es prácticamente toda la ciudad, así que el modelo global ya basta: la pendiente reduce la sensibilidad a la lluvia de forma homogénea.

![GWR](figuras/gwr_pendiente.png)

## Conclusión del paso 4: ¿en qué zonas es mayor el efecto?

1. **Los siniestros con víctimas se concentran en el valle plano y en el centro.** La densidad cae con la pendiente, y esa caída es más fuerte en las laderas oriental y suroriental. Esto refleja sobre todo dónde hay más tráfico (exposición), no un efecto protector de la pendiente.
2. **La lluvia aumenta los siniestros sobre todo en los barrios planos y de mucho tráfico.** Los clusters se ven en Robledo, Laureles, Guayabal y El Poblado bajo. En las laderas (Villa Hermosa, Santa Cruz, Manrique) la lluvia casi no cambia la frecuencia de siniestros.
3. **Junto con el paso 3:** en lo plano, la lluvia trae más siniestros, pero más leves. En lo montañoso, la lluvia no trae más siniestros, pero hay un indicio no significativo de que los hace más letales.

## Limitaciones

- **No hay datos de tráfico ni de longitud de vías por barrio.** Por eso la densidad de siniestros mezcla riesgo y exposición, y la parte no observada queda absorbida en el λ del SEM.
- **El índice `z_lluvia` usa la lluvia total del día** en el punto del siniestro.
- **El análisis por barrio tiene el problema de la unidad de área modificable (MAUP):** con otra división, como comunas o una grilla, los números cambiarían. También aplica la falacia ecológica: un efecto por barrio no implica el mismo efecto en cada siniestro.

## Archivos

- `barrios_analisis.csv`, también en `datos/procesados/barrios_analisis.gpkg`: tabla por barrio con LISA y coeficientes de la GWR.
- `moran_global.csv`, `conteo_poisson_nb.csv`, `regresion_espacial.csv`, `regresion_espacial_comparacion.csv`, `regresion_espacial_resumen.txt` y `gwr_resumen.csv`.
