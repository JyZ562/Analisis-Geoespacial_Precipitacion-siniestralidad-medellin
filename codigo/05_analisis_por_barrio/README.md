# Paso 5 - Análisis por barrio: autocorrelación y regresión espacial

Temas del curso: matriz de pesos W, I de Moran, LISA, GLM (binomial negativa y logística), OLS, SAR, SEM, comparación con AIC y GWR.

```bash
python codigo/05_analisis_por_barrio/05a_tabla_barrios.py
python codigo/05_analisis_por_barrio/05b_moran_lisa.py
python codigo/05_analisis_por_barrio/05c_regresion_espacial.py
python codigo/05_analisis_por_barrio/05d_gwr.py
```

**Datos:** los 267 barrios urbanos y los 64.244 siniestros urbanos con víctimas (base de análisis, sin duplicados; ver `datos/siniestros/depurados/`).

**Matriz W** (`pesos.py`): contigüidad tipo Reina, estandarizada por filas. Cada barrio tiene 5,5 vecinos en promedio. Los barrios sin vecinos (la Cabecera de San Antonio de Prado y Alejandro Echavarría) se conectan a su barrio más cercano.

## Variables por barrio (05a)

| Variable | Qué es |
|---|---|
| `densidad` / `log_densidad` | Siniestros con víctimas por km² y año (mediana: 190) |
| `pendiente_media_pct` | Pendiente media del terreno (1,7 % a 61 %) |
| `lluvia_anual_mm` | Lluvia media anual por IDW (1.610 a 2.461 mm) |
| `pct_dias_lluviosos` | % de los días 2022–2024 con más de 1 mm en el barrio (42 % a 57 %) |
| `pct_siniestros_lluvioso` | % de los siniestros del barrio que ocurrió en día lluvioso |
| **`exceso_pp`** | **Exceso con lluvia = % de siniestros en día lluvioso − % de días lluviosos.** Si es positivo, el barrio tiene más siniestros en días de lluvia de lo que le tocaría por cuántos días llueve. |

**El exceso solo se analiza en los 251 barrios con al menos 30 siniestros.** En barrios con menos, el porcentaje varía mucho por azar: con 5 siniestros, uno más en día lluvioso son 20 puntos. En esos 251 barrios, el exceso promedio es de **+2,0 puntos** y en 162 de ellos (65 %) es positivo.

## 1. Autocorrelación espacial (05b)

| Variable | Barrios | I de Moran | p (999 perm.) | Alto-Alto | Bajo-Bajo |
|---|---|---|---|---|---|
| Densidad de siniestros (log) | 267 | **0,500** | **0,001** | 48 | 28 |
| Exceso con lluvia | 251 | 0,035 | 0,175 | 9 | 10 |

- **La densidad está fuertemente agrupada.**
  - Los barrios Alto-Alto forman un bloque en el centro y el corredor del río (La Candelaria, Aranjuez, Laureles, Castilla), con pendiente media de 10 %.
  - Los Bajo-Bajo están en las laderas de El Poblado, Manrique y Villa Hermosa, con pendiente media de 30 %.
- **El exceso con lluvia no está agrupado** (I de Moran no significativo). No hay "manchas" de barrios vecinos donde la lluvia pese más. Por eso los pocos clusters LISA del exceso (9 Alto-Alto y 10 Bajo-Bajo) no deben sobreinterpretarse. Lo que sí importa es la **pendiente de cada barrio**, como muestra la regresión.

![LISA](figuras/lisa_mapas.png)
![Moran](figuras/moran_dispersion.png)

## 2. Regresión (05c)

### ¿Cuántos siniestros hay? Densidad (267 barrios)

**Poisson contra binomial negativa** (`n_victimas ~ pendiente + lluvia anual + offset(log área)`):
- **Hay una sobredispersión enorme:** la razón chi² de Pearson / gl es 81,4, cuando sin sobredispersión sería 1. Por eso se usa la binomial negativa: el AIC baja de 23.083 a 3.260.
- **Binomial negativa:**
  - Cada +10 % de pendiente reduce la densidad un 27 % (IRR 0,73; IC 0,69–0,77).
  - La lluvia anual no es significativa (p = 0,13).
- **Los residuos siguen agrupados** (I de Moran = 0,39, p = 0,001), así que se pasa a los modelos espaciales.

**OLS, SAR y SEM** (`log_densidad ~ pendiente + lluvia anual`):

| Modelo | AIC | Parámetro espacial | Pendiente (+10 %) |
|---|---|---|---|
| OLS | 568,2 | — (I de Moran de residuos = 0,415, p = 0,001) | −0,33 (p < 0,001) |
| SAR | 493,1 | ρ = 0,60 | −0,20 (p < 0,001) |
| **SEM** | **482,7** (el menor) | λ = 0,63 | **−0,36 (p < 0,001)** |

- **El SEM es el mejor modelo por AIC.** La dependencia espacial está en lo no observado, sobre todo el tráfico, que no tenemos.
- **Cada +10 % de pendiente reduce la densidad un 30 %** (exp(−0,36) = 0,70).
- **En el SAR, el efecto de la pendiente se reparte** en un efecto directo (−0,22) y uno indirecto sobre los vecinos (−0,27).

### ¿Dónde aumenta la lluvia los siniestros? Regresión logística por barrio (251 barrios)

`n_lluvioso / n_victimas ~ pendiente + % de días lluviosos` (GLM binomial, es decir, una regresión logística con los conteos de cada barrio)

| Variable | OR | IC 95 % | p |
|---|---|---|---|
| **Pendiente media (+10 %)** | **0,977** | 0,963–0,992 | **0,002** |
| % de días lluviosos (+1 punto) | 1,039 | 1,031–1,046 | < 0,001 |

- **En los barrios más empinados, una parte menor de los siniestros ocurre en días lluviosos.** Con el % de días lluviosos promedio, el modelo predice que el 50,3 % de los siniestros de un barrio con 5 % de pendiente ocurre en día lluvioso, contra el 48,3 % en un barrio con 40 % de pendiente. **La lluvia aumenta la frecuencia de siniestros sobre todo en lo plano.**
- El % de días lluviosos tiene el efecto esperado: donde llueve más días, más siniestros caen en días lluviosos. Por eso se controla.
- **Los residuos no tienen autocorrelación** (I de Moran = 0,054, p = 0,07), así que no hace falta un modelo espacial para esta pregunta.

## 3. GWR (05d)

| Respuesta | Barrios | Ancho de banda | R² GWR | R² OLS | Barrios con efecto significativo de la pendiente (\|t\| > 1,96) |
|---|---|---|---|---|---|
| log densidad | 267 | 47 barrios | 0,64 | 0,32 | 212, todos negativos |
| Exceso con lluvia | 251 | 247 barrios (≈ todos) | 0,05 | 0,03 | 127, todos negativos |

- **Densidad: el efecto de la pendiente varía según la zona.**
  - Es más fuerte en las laderas suroriental (El Poblado) y nororiental (Manrique, Villa Hermosa).
  - La GWR duplica el R², de 0,32 a 0,64.
- **Exceso con lluvia: el efecto es casi igual en toda la ciudad,** porque el ancho de banda abarca casi todos los barrios. Es significativo en la mitad occidental (Robledo, Belén, Castilla, Laureles, San Javier, La América).

![GWR](figuras/gwr_pendiente.png)

## Conclusión del paso 5: ¿en qué zonas es mayor el efecto?

1. **Los siniestros con víctimas se concentran en el valle plano y en el centro** (I de Moran = 0,50). La densidad cae con la pendiente, sobre todo en las laderas oriental y suroriental. Esto refleja principalmente dónde hay más tráfico (exposición), no que la pendiente proteja.
2. **La lluvia aumenta los siniestros sobre todo en los barrios planos** (OR de la pendiente 0,977 por cada +10 %, p = 0,002). El efecto es parecido en toda la ciudad: no hay zonas concretas que lo concentren, sino que depende de la pendiente de cada barrio.
3. **Junto con el paso 4:** en lo plano, la lluvia trae más siniestros, pero más leves. En lo montañoso no trae más siniestros, pero los que ocurren son más letales (OR de muerte 2,16).

## Limitaciones

- **No hay datos de tráfico ni de longitud de vías por barrio.** Por eso la densidad mezcla riesgo y exposición, y la parte no observada queda en el λ del SEM.
- **El exceso solo se calcula para barrios con al menos 30 siniestros** (251 de 267).
- **"Día lluvioso" es la lluvia total del día.**
- **MAUP y falacia ecológica:** con otra división del territorio (comunas o una grilla) los números cambiarían, y un efecto medido por barrio no implica el mismo efecto en cada siniestro.

## Archivos

- `barrios_analisis.csv`, también en `datos/procesados/barrios_analisis.gpkg`: tabla por barrio con LISA y coeficientes de la GWR.
- `moran_global.csv`, `conteo_poisson_nb.csv`, `regresion_densidad.csv`, `regresion_densidad_aic.csv`, `logistica_barrios.csv`, `regresion_espacial_resumen.txt` y `gwr_resumen.csv`.
