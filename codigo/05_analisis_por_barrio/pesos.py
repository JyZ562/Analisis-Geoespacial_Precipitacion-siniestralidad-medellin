"""
Matriz de pesos espaciales W de los barrios (se usa en 05b, 05c y 05d).

Tema del curso: Asociación espacial -> matriz de pesos W, contigüidad.

    - Contigüidad tipo Reina (Queen): dos barrios son vecinos si comparten
      un borde o al menos un vértice.
    - Si algún barrio queda sin vecinos (isla, p. ej. la zona urbana de
      San Antonio de Prado, separada del resto), se le asigna como vecino el
      barrio más cercano (k = 1), para que ningún barrio quede aislado.
    - Estandarizada por filas: los pesos de los vecinos de cada barrio suman 1,
      así el "rezago espacial" (W·y) es el promedio de los vecinos.
"""

from libpysal import weights


def matriz_w(gdf):
    w = weights.Queen.from_dataframe(gdf, use_index=False, silence_warnings=True)
    if w.islands:
        w_knn = weights.KNN.from_dataframe(gdf, k=1, use_index=False, silence_warnings=True)
        w = weights.attach_islands(w, w_knn)
    w.transform = "r"
    return w
