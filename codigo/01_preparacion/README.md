# Paso 1 - Preparación de los datos

Temas del curso: datos espaciales, proyecciones (EPSG), GeoDataFrame, interpolación espacial (IDW).

Los scripts se corren en orden desde la carpeta raíz del repositorio:

```bash
pip install -r codigo/requirements.txt
python codigo/01_preparacion/01a_lluvia_estaciones.py
python codigo/01_preparacion/01b_siniestros_geo.py
python codigo/01_preparacion/01c_lluvia_siniestros_idw.py
python codigo/01_preparacion/01d_barrios.py
python codigo/01_preparacion/01e_mapa_idw.py
```

| Script | Qué hace | Salida en `datos/procesados/` |
|---|---|---|
| `01a_lluvia_estaciones.py` | Lee las 81 series diarias SIATA del ZIP y las coordenadas del Word, y las recorta a 2022–2024 | `lluvia_diaria_estaciones.csv`, `estaciones_siata.gpkg` |
| `01b_siniestros_geo.py` | Convierte los siniestros depurados en puntos (EPSG:3116) y crea `grave` = 1 si hubo heridos o muertos | `siniestros.gpkg` |
| `01c_lluvia_siniestros_idw.py` | Interpola con IDW (6 estaciones más cercanas, p = 2) la lluvia del día en el punto de cada siniestro y marca el día lluvioso (> 1 mm) | `siniestros_lluvia.gpkg` |
| `01d_barrios.py` | Proyecta la capa de barrios y veredas de GeoMedellín (349 polígonos) y le asigna a cada siniestro su barrio con una unión espacial | `barrios.gpkg`, `limite_medellin.gpkg`, `siniestros_preparados.gpkg` |
| `01e_mapa_idw.py` | Mapa de la superficie IDW recortada al límite de Medellín: lluvia media diaria 2022–2024 y el día más lluvioso (16/09/2022) con sus siniestros | `figuras/mapa_idw.png` (en esta carpeta) |
| `01f_pendiente_siniestros.py` | *(pendiente)* Asigna a cada siniestro la pendiente del ráster | — |

## Resultados

- **Estaciones:** las 81 estaciones tienen más del 80 % de los días con dato en 2022–2024. Cada día hay entre 70 y 81 estaciones con dato.
- **Siniestros:** 79.467 puntos, todos dentro de Medellín. El 83,5 % tuvo heridos o muertos.
- **Distancia a la estación más cercana:** mediana de 908 m y máximo de 5,3 km.
- **Días lluviosos:** el 52,1 % de los siniestros ocurrió en un día con más de 1 mm de lluvia.
- **Chequeo del IDW:** los agentes reportan la vía "Húmeda" en el 24,7 % de los siniestros de días lluviosos y en el 2,7 % de los de días secos. La lluvia interpolada coincide con lo observado en campo.
- **Barrios:** los 79.467 siniestros quedaron asignados a un barrio o vereda catastral. 152 caían justo por fuera del límite, sobre vías limítrofes con municipios vecinos, a 111 m como máximo, y se asignaron al barrio más cercano. El 97,1 % está en zona urbana. Solo 12 de los 349 polígonos no tienen siniestros. La mediana es de 173 siniestros por barrio y el máximo, 1.382, está en Perpetuo Socorro.
- **Por qué se usa la geometría y no el código de barrio de la base de Movilidad:** esos códigos coinciden con los de catastro solo en el 72 % de los casos, porque usan formatos como `Inst_8` o `511` en lugar de `0511`.
- **Primer indicio sobre la gravedad:** en días lluviosos sube la proporción de siniestros con solo daños (20,2 % contra 12,6 % en días secos). Se analiza en el paso 3 con regresión logística.

![Mapa IDW](figuras/mapa_idw.png)

## Limitaciones a tener en cuenta

- La lluvia es el **total del día**, así que no indica si llovía a la hora exacta del siniestro.
- El inventario incluye estaciones lejanas, como Samaná y Guatapé. No influyen porque el IDW solo usa las 6 estaciones más cercanas, y para un siniestro en Medellín esas siempre están dentro del valle.
