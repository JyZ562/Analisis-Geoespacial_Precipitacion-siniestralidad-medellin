# Paso 4 - Regresión logística de la gravedad

Tema del curso: modelos lineales generalizados (regresión logística).

```bash
python codigo/04_regresion_logistica/04a_logistica_gravedad.py
```

## Dos preguntas, cada una con los datos donde la comparación es válida

Los siniestros de "solo daños" solo existen en 2022 (ver `datos/siniestros/depurados/`). Por eso hay dos modelos:

| Modelo | Pregunta | Datos | n | Eventos |
|---|---|---|---|---|
| **A** | ¿El choque tiene víctimas (heridos o muertos) o solo daños? | 2022, solo choques* | 22.968 | 10.009 con víctimas |
| **B** | ¿El siniestro con víctimas tiene muertos? | 2022–2024, base de análisis | 66.246 | 483 con muertos |

\* Los atropellos y las caídas de ocupante siempre tienen víctimas. El modelo A es el único análisis que usa los "solo daños".

**Cómo se mide el efecto de la lluvia según el terreno.** Primero se ajusta un **modelo general** con todos los siniestros: lluvia + terreno + controles. Después se ajusta **un modelo por cada tipo de terreno** (plano, ondulado, montañoso), con lluvia + controles, y se compara el **odds ratio (OR) de la lluvia** entre terrenos.

**Controles:**
- en los dos modelos: noche (19:00–05:59), fin de semana y registro sin condiciones de vía;
- solo en B: tipo de siniestro y año.

**Probabilidad para un siniestro típico.** Se calcula con la fórmula logística **p = 1 / (1 + e^−(b0 + b_lluvia·lluvia))**, usando el modelo de cada terreno. El siniestro típico es un choque, de día, entre semana y con registro completo; en el modelo B, del año 2024.

## Resultados

![OR de la lluvia por terreno](figuras/or_lluvia_por_terreno.png)

### OR de la lluvia en cada modelo

| | A: ¿tiene víctimas? | | B: ¿tiene muertos? | |
|---|---|---|---|---|
| **Modelo** | **OR (IC 95 %)** | **p** | **OR (IC 95 %)** | **p** |
| General (todos) | **0,85** (0,81–0,90) | < 0,001 | 1,05 (0,88–1,26) | 0,59 |
| Terreno plano | **0,83** (0,78–0,90) | < 0,001 | 1,04 (0,80–1,36) | 0,77 |
| Terreno ondulado | **0,86** (0,79–0,94) | 0,001 | 0,95 (0,72–1,26) | 0,73 |
| Terreno montañoso | 0,97 (0,77–1,23) | 0,83 | **2,16** (1,07–4,38) | **0,03** |

### Probabilidad para el siniestro típico

| Terreno | A: % con víctimas, seco → lluvioso | B: % con muertos, seco → lluvioso |
|---|---|---|
| Plano | 40,5 → 36,2 | 0,57 → 0,59 |
| Ondulado | 43,0 → 39,3 | 0,69 → 0,66 |
| Montañoso | 39,6 → 39,0 | **0,25 → 0,53** |

![Probabilidad típica](figuras/probabilidad_tipica.png)

### Otras variables del modelo general

- **A:**
  - Noche: OR 1,43.
  - Fin de semana: OR 1,10.
  - Terreno ondulado: OR 1,11 (1,05–1,18) y montañoso: OR 1,18 (1,05–1,33), ambos frente a plano. En terreno con pendiente es algo más probable que un choque tenga víctimas.
- **B:**
  - Noche: OR 2,23.
  - Atropello frente a choque: OR 2,37.
  - Fin de semana: OR 1,28.
  - El terreno solo, sin lluvia, no es significativo.

## Interpretación

1. **En lo plano y lo ondulado, la lluvia hace que los choques tengan menos víctimas** (OR 0,83–0,86). Junto con el paso 3, donde hay más siniestros en días lluviosos, lo que se ve es que cuando llueve aumentan los choques leves, probablemente por más congestión y menor velocidad.
2. **En lo montañoso, la lluvia no reduce las víctimas** (OR 0,97) **y duplica los odds de muerte** (OR 2,16, p = 0,03). Para un siniestro típico, la probabilidad de muerte pasa de 0,25 % a 0,53 %. **Es el resultado que mejor apoya la hipótesis del proyecto:** lluvia y pendiente juntas hacen los siniestros más letales.
3. **Hay que presentarlo con cautela:** en terreno montañoso solo hay 36 siniestros con muertos, así que el intervalo es muy amplio (1,07 a 4,38).

## Limitaciones

- **El modelo A solo usa 2022,** el único año con registro de "solo daños".
- **"Día lluvioso" es la lluvia total del día,** no la de la hora del siniestro.
- **Muertes:** son pocas (483), sobre todo en terreno montañoso (36).
- **Pseudo R² bajo:** la lluvia y el terreno explican poco de la gravedad de cada siniestro individual (velocidad, tipo de vehículo y casco, entre otros, no están en la base). El objetivo es medir efectos, no predecir.
- **Dependencia espacial:** los siniestros de un mismo barrio no son del todo independientes. Eso se trata en el paso 5 con la matriz W y los modelos espaciales.

## Archivos

- `or_lluvia.csv`: OR de la lluvia en los 8 modelos (A y B: general, plano, ondulado y montañoso).
- `odds_ratios.csv`: todos los OR de todos los modelos.
- `resumen_modelos.csv`: n, eventos, AIC y pseudo R².
- `probabilidades_tipicas.csv`: probabilidad para el siniestro típico.
