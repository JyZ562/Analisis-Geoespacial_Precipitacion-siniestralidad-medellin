# Paso 1 - Depuración de las bases de siniestros

Toma las bases originales de la Secretaría de Movilidad (`datos/siniestros/`) y guarda las bases depuradas en [`datos/siniestros/depurados/`](../../datos/siniestros/depurados/).

```bash
python codigo/01_depuracion/01a_depuracion_coordenadas.py
```

## Qué se depuró

| Filtro | Siniestralidad | Mortalidad |
|---|---|---|
| Registros originales | 85.793 | 836 |
| 1. Sin coordenadas (latitud o longitud vacía) | −6.326 | −41 |
| 2. Fecha vacía, ilegible o fuera de 2022–2024 | 0 | 0 |
| 3. Duplicados: el mismo siniestro cargado dos veces | −72 | 0 |
| **Registros depurados** | **79.395** | **795** |

- **Duplicado en siniestralidad:** coinciden fecha, hora, latitud, longitud, clase y gravedad.
- **Duplicado en mortalidad:** coinciden fecha, hora, latitud, longitud, sexo, edad y condición.
- Cada registro eliminado queda en `datos/siniestros/depurados/registros_eliminados.csv` con su motivo.

## Base de análisis

La columna `BASE_ANALISIS` marca los **66.252 siniestros con víctimas** (heridos o muertos), que son la base de todos los análisis. Los de "solo daños" solo están completos en 2022, por eso solo se usan en el modelo A del paso 4.

Más detalle en el [README de los datos depurados](../../datos/siniestros/depurados/README.md).
