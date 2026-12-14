# Bases depuradas

Las genera el paso 1, [`codigo/01_depuracion/01a_depuracion_coordenadas.py`](../../../codigo/01_depuracion/01a_depuracion_coordenadas.py), a partir de las bases originales de la Secretaría de Movilidad, que están en `datos/siniestros/`.

```bash
python codigo/01_depuracion/01a_depuracion_coordenadas.py
```

## Qué se depuró

| Filtro | Siniestralidad | Mortalidad |
|---|---|---|
| Registros originales | 85.793 | 836 |
| 1. Sin coordenadas (latitud o longitud vacía) | −6.326 | −41 |
| 2. Fecha vacía, ilegible o fuera de 2022–2024 | 0 | 0 |
| 3. **Duplicados**: el mismo siniestro cargado dos veces | **−72** | 0 |
| **Registros depurados** | **79.395** | **795** |

**Criterio de duplicado:**
- **Siniestralidad:** coinciden fecha, hora, latitud, longitud, clase y gravedad.
- **Mortalidad:** coinciden fecha, hora, latitud, longitud, sexo, edad y condición.

En los dos casos se conserva el primer registro.

**Cada registro eliminado** quedó en `registros_eliminados.csv`, con la base, el motivo, la fecha, la hora, las coordenadas, la clase, la gravedad y la dirección, para que se pueda revisar uno por uno.

## Marca de la base de análisis

La base de siniestralidad depurada tiene una columna nueva, **`BASE_ANALISIS`**:

| Valor | Registros | Uso |
|---|---|---|
| `CON VICTIMAS` (heridos o muertos) | 66.252 | **Base de todos los análisis** (pasos 1 a 4) |
| `SOLO DAÑOS` | 13.143 | Solo para el modelo A del paso 4 (año 2022) |

**Por qué:** los siniestros de "solo daños" solo están completos en 2022 (13.058). En 2023 hay 85 y en 2024 ninguno, porque desde 2023 la base solo trae siniestros con víctimas. Si se mezclaran, los tres años no serían comparables.

| Año | Heridos | Muertos | Solo daños | Total |
|---|---|---|---|---|
| 2022 | 23.664 | 206 | 13.058 | 36.928 |
| 2023 | 22.894 | 146 | 85 | 23.125 |
| 2024 | 19.211 | 131 | 0 | 19.342 |
| **Total** | **65.769** | **483** | **13.143** | **79.395** |

## Archivos

- `BD_2022-2024_siniestralidad_depurados.csv` / `.xlsx`: con la columna `BASE_ANALISIS`.
- `BD_2022-2024_mortalidad_depurados.csv` / `.xlsx`.
- `registros_eliminados.csv`: los 6.439 registros quitados y su motivo.
- El script que hace todo lo anterior está en [`codigo/01_depuracion/`](../../../codigo/01_depuracion/).
