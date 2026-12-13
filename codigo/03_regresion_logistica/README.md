# Paso 3 - Regresión logística de la gravedad

Tema del curso: modelos lineales generalizados (regresión logística).

```bash
python codigo/03_regresion_logistica/03a_logistica_gravedad.py
```

## Diseño: por qué hay dos modelos

Al revisar la base aparecieron dos problemas que obligan a separar los análisis:

1. **"Solo daños" solo existe en 2022.** Ese año hay 13.066 registros; en 2023 hay 85 y en 2024 ninguno, porque desde 2023 la base solo trae siniestros con víctimas.
2. **2022 fue mucho más lluvioso:** llovió alrededor del 60 % de los días, contra 40–44 % en 2023 y 2024.

Si se mezclan los años, "día lluvioso" y "solo daños" aparecen juntos solo porque los dos son de 2022. Por eso se ajustan dos modelos, cada uno con los datos donde la comparación es válida:

| Modelo | Pregunta | Datos | n | Eventos |
|---|---|---|---|---|
| **A** | ¿El siniestro tiene víctimas (heridos o muertos) o solo daños? | 2022, solo choques* | 22.968 | 10.009 con víctimas |
| **B** | Entre los siniestros con víctimas, ¿hay muertos? | 2022–2024 (base de análisis) | 66.246 | 483 con muertos |

\* Los atropellos y las caídas de ocupante tienen víctimas por definición: no hay ningún "solo daños" en esas clases. El modelo A es el único análisis que usa los "solo daños" (`BASE_ANALISIS = SOLO DAÑOS` en `datos/siniestros/depurados/`). Los duplicados ya se eliminaron en la depuración.

Cada modelo tiene dos versiones:
- **A1 y B1:** día lluvioso (sí/no) × tipo de terreno INVÍAS. Escarpado se une a Montañoso porque solo tiene 75 siniestros.
- **A2 y B2:** lluvia en mm, como log(1 + mm), × pendiente en %, como variables continuas.

**Controles:**
- en los dos modelos: noche (19:00–05:59), fin de semana y registro sin condiciones de vía;
- solo en B: tipo de siniestro y año.

**Errores estándar agrupados por barrio,** porque los siniestros de un mismo barrio no son independientes (paso 2).

## Resultados

![Odds ratios](figuras/odds_ratios.png)

### Modelo A: ¿hay víctimas? (2022, choques)

| Variable | OR | IC 95 % | p |
|---|---|---|---|
| **Día lluvioso** | **0,84** | 0,77–0,90 | < 0,001 |
| Terreno ondulado | 1,10 | 0,98–1,23 | 0,11 |
| Terreno montañoso | 1,07 | 0,86–1,33 | 0,54 |
| Lluvia × ondulado | 1,03 | 0,91–1,15 | 0,67 |
| Lluvia × montañoso | 1,16 | 0,93–1,46 | 0,19 |
| **Noche** | **1,43** | 1,33–1,54 | < 0,001 |
| **Fin de semana** | **1,10** | 1,03–1,17 | 0,003 |

- **La lluvia reduce la probabilidad de que un choque tenga víctimas** (OR 0,84). En terreno plano baja del 45,0 % al 40,7 %. La versión continua (A2) da lo mismo: OR 0,93 por cada unidad de log(1 + mm).
  - **Interpretación:** cuando llueve aumentan los choques leves (paso 2: hay más siniestros en días lluviosos), probablemente porque se conduce más despacio y hay más congestión. Los choques extra son sobre todo de latas.
- **El terreno no cambia significativamente la probabilidad de víctimas** una vez se controla lo demás.
- **En terreno montañoso la lluvia casi no reduce la gravedad** (46,7 % → 46,0 %), a diferencia de lo plano y lo ondulado. La interacción no es significativa (p = 0,19).

### Modelo B: ¿hay muertos? (2022–2024, con víctimas)

| Variable | OR | IC 95 % | p |
|---|---|---|---|
| Día lluvioso | 1,03 | 0,82–1,30 | 0,82 |
| Terreno ondulado | 1,12 | 0,88–1,42 | 0,37 |
| Terreno montañoso | 0,90 | 0,53–1,53 | 0,69 |
| Lluvia × ondulado | 0,95 | 0,69–1,33 | 0,78 |
| **Lluvia × montañoso** | **1,82** | 0,89–3,70 | 0,10 |
| **Noche** | **2,24** | 1,84–2,72 | < 0,001 |
| **Fin de semana** | **1,28** | 1,06–1,55 | 0,011 |
| Atropello (vs. choque) | 2,38 | 1,95–2,90 | < 0,001 |

- **En terreno plano u ondulado la lluvia no cambia la probabilidad de muerte.**
- **En terreno montañoso la probabilidad predicha de muerte casi se duplica con lluvia** (0,61 % → 1,13 %). Es la señal más interesante para la pregunta de investigación, pero **no es significativa** (p = 0,10) porque en terreno montañoso o escarpado solo hay 36 muertes. Debe presentarse como un indicio, no como una conclusión.
- **Lo que más pesa en la letalidad es la noche** (OR 2,2), seguida del atropello (OR 2,4) y el fin de semana (OR 1,3).

![Probabilidad predicha](figuras/probabilidad_predicha.png)

## Conclusión del paso 3

1. **La lluvia aumenta la frecuencia de siniestros** (paso 2: +2 puntos), **pero baja la proporción con víctimas**: los siniestros adicionales son sobre todo leves.
2. **La pendiente o el tipo de terreno no explica la gravedad por sí sola** cuando se controlan la hora, el día y el tipo de siniestro.
3. **La combinación lluvia + terreno montañoso es la única donde la lluvia apunta a más muertes** (OR 1,8). La evidencia es débil por las pocas muertes, pero es coherente con la hipótesis del proyecto.

## Limitaciones

- **El modelo A solo usa 2022.** Es el único año con registro completo de "solo daños".
- **"Día lluvioso" es la lluvia total del día,** no la lluvia a la hora del siniestro. Eso probablemente atenúa los efectos.
- **Las muertes son pocas (483),** sobre todo en terreno montañoso (36). Los intervalos de B son amplios.
- **Pseudo R² bajo en A (0,02):** la lluvia y el terreno explican poco de la gravedad individual; el tipo de vehículo, la velocidad y el uso del casco, entre otros, no están en la base. Es normal en datos de siniestralidad. El objetivo es medir efectos, no predecir cada siniestro.
- **La dependencia espacial se trata aquí solo con errores agrupados por barrio.** En el paso 4 se modela explícitamente (Moran, SAR/SEM).

## Archivos

- `odds_ratios.csv`: OR, IC 95 % y p de los 4 modelos (A1, A2, B1, B2).
- `resumen_modelos.csv`: n, eventos, AIC y pseudo R² de cada modelo.
- `probabilidades_predichas.csv`: probabilidad predicha por terreno y lluvia (A1 y B1).
