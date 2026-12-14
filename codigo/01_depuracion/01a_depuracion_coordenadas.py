"""
Paso 1a - Depuración de las bases de siniestralidad vial y mortalidad de Medellín (2022–2024).

Filtros que aplica, en este orden:
    1. Coordenadas: quita los registros sin Latitud o Longitud.
    2. Fecha: quita los registros sin fecha, con fecha que no se pueda leer
       o con fecha por fuera del periodo 2022-01-01 a 2024-12-31.
    3. Duplicados: quita los registros repetidos (el mismo siniestro cargado
       más de una vez). Se considera duplicado si coinciden:
           siniestralidad -> fecha, hora, latitud, longitud, clase y gravedad
           mortalidad     -> fecha, hora, latitud, longitud, sexo, edad y condición
       Se conserva el primer registro de cada grupo.

Marca que agrega (solo siniestralidad):
    BASE_ANALISIS
        "CON VICTIMAS"  heridos o muertos -> base de todos los análisis
        "SOLO DAÑOS"    solo se usa en el modelo A del paso 4 (año 2022)
    Motivo: los siniestros de "SOLO DAÑOS" solo están completos en 2022.
    En 2023 hay 85 y en 2024 ninguno, porque desde 2023 la base de la
    Secretaría solo trae siniestros con víctimas. Si se mezclaran, los años
    no serían comparables.

Registro de lo eliminado:
    registros_eliminados.csv: cada registro quitado, con la base de origen,
    el motivo (sin coordenadas / fecha no válida / duplicado) y su fecha,
    hora, coordenadas, clase y gravedad, para poder revisarlo.

Columna de fecha usada en cada base:
    siniestralidad -> FECHA_INCIDENTE   (CSV: "01/ene/2022"; Excel: fecha)
    mortalidad     -> Fecha Ocurrencia  (CSV: número serial de Excel; Excel: fecha)

Entradas (carpeta datos/siniestros/):
    BD_2022-2024_siniestralidad.csv / .xlsx
    BD_2022-2024_mortalidad.csv / .xlsx

Salidas (carpeta datos/siniestros/depurados/):
    BD_2022-2024_siniestralidad_depurados.csv / .xlsx
    BD_2022-2024_mortalidad_depurados.csv / .xlsx
    registros_eliminados.csv

Uso:
    pip install pandas openpyxl
    python codigo/01_depuracion/01a_depuracion_coordenadas.py
"""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]            # raíz del repositorio
CARPETA_ENTRADA = RAIZ / "datos" / "siniestros"       # datos/siniestros
CARPETA_SALIDA = CARPETA_ENTRADA / "depurados"        # datos/siniestros/depurados

FECHA_INICIO = pd.Timestamp("2022-01-01")
FECHA_FIN = pd.Timestamp("2024-12-31")

# nombre de la base -> (hoja del Excel original, columna de fecha, columnas que definen un duplicado)
BASES = {
    "siniestralidad": ("Hoja1", "FECHA_INCIDENTE",
                       ["FECHA_INCIDENTE", "HORA_INCIDENTE", "Latitud", "Longitud",
                        "CLASE_INCIDENTE", "GRAVEDAD_INCIDENTE"]),
    "mortalidad": ("BD", "Fecha Ocurrencia",
                   ["Fecha Ocurrencia", "Hora Ocurrencia", "Latitud", "Longitud",
                    "Sexo", "Edad", "Condición"]),
}

MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
         "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}

# columnas que se copian al registro de eliminados para identificar cada fila
COLS_REGISTRO = {
    "siniestralidad": ["FECHA_INCIDENTE", "HORA_INCIDENTE", "Latitud", "Longitud",
                       "CLASE_INCIDENTE", "GRAVEDAD_INCIDENTE", "DIRECCION_LUGAR"],
    "mortalidad": ["Fecha Ocurrencia", "Hora Ocurrencia", "Latitud", "Longitud",
                   "Clase", "Condición", "Direccion Ocurrencia"],
}


# ---------------------------------------------------------------- filtros ---

def no_vacia(col: pd.Series) -> pd.Series:
    """True para las celdas con algún valor."""
    return col.notna() & (col.astype(str).str.strip() != "")


def tiene_coordenadas(df: pd.DataFrame) -> pd.Series:
    """True para las filas con Latitud y Longitud no vacías."""
    return no_vacia(df["Latitud"]) & no_vacia(df["Longitud"])


def leer_fecha(valor) -> pd.Timestamp:
    """Convierte una fecha en cualquiera de los formatos de las bases a Timestamp.

    Acepta: fecha de Excel ya leída, número serial de Excel (p. ej. 44562),
    "01/ene/2022" y "01/01/2022". Devuelve NaT si no se puede leer.
    """
    if isinstance(valor, pd.Timestamp):
        return valor
    texto = str(valor).strip()
    if texto in {"", "nan", "NaT", "None", "-"}:
        return pd.NaT
    try:
        # número serial de Excel (días desde 1899-12-30)
        serial = float(texto.replace(",", "."))
        return pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(serial))
    except ValueError:
        pass
    try:
        dia, mes, anio = texto.split()[0].split("/")
        mes = MESES[mes.lower()[:3]] if not mes.isdigit() else int(mes)
        return pd.Timestamp(int(anio), mes, int(dia))
    except (ValueError, KeyError):
        return pd.NaT


def tiene_fecha_valida(df: pd.DataFrame, columna: str) -> pd.Series:
    """True para las filas con fecha legible dentro del periodo 2022–2024."""
    fechas = df[columna].map(leer_fecha)
    return fechas.notna() & (fechas >= FECHA_INICIO) & (fechas <= FECHA_FIN)


def depurar(df, columna_fecha, claves_dup, etiqueta, nombre_base):
    """Aplica los filtros, imprime cuántos registros quita cada uno y
    devuelve (base depurada, registros eliminados con su motivo)."""
    n_inicial = len(df)
    eliminados = []

    def quitar(df, mascara_conservar, motivo):
        fuera = df[~mascara_conservar]
        if len(fuera):
            reg = fuera[[c for c in COLS_REGISTRO[nombre_base] if c in fuera.columns]].copy()
            reg.insert(0, "motivo", motivo)
            reg.insert(0, "base", nombre_base)
            eliminados.append(reg)
        return df[mascara_conservar]

    df = quitar(df, tiene_coordenadas(df), "sin coordenadas")
    n_coord = len(df)
    df = quitar(df, tiene_fecha_valida(df, columna_fecha), "fecha no válida o fuera de 2022-2024")
    n_fecha = len(df)
    df = quitar(df, ~df.duplicated(claves_dup, keep="first"), "duplicado")
    n_dup = len(df)

    print(f"{etiqueta}")
    print(f"    registros originales:        {n_inicial:>7,}")
    print(f"    quitados sin coordenadas:    {n_inicial - n_coord:>7,}")
    print(f"    quitados sin fecha válida:   {n_coord - n_fecha:>7,}")
    print(f"    quitados por duplicados:     {n_fecha - n_dup:>7,}")
    print(f"    registros depurados:         {n_dup:>7,}")
    elim = pd.concat(eliminados) if eliminados else pd.DataFrame()
    return df, elim


def marcar_base(df: pd.DataFrame, nombre: str) -> pd.DataFrame:
    """Agrega la columna BASE_ANALISIS a la base de siniestralidad."""
    if nombre == "siniestralidad":
        df = df.copy()
        df["BASE_ANALISIS"] = (df["GRAVEDAD_INCIDENTE"].astype(str).str.strip().str.upper()
                               .map(lambda g: "SOLO DAÑOS" if g == "SOLO DAÑOS" else "CON VICTIMAS"))
    return df


# ------------------------------------------------------------- archivos ---

def depurar_csv(nombre, columna_fecha, claves_dup):
    entrada = CARPETA_ENTRADA / f"BD_2022-2024_{nombre}.csv"
    salida = CARPETA_SALIDA / f"BD_2022-2024_{nombre}_depurados.csv"

    # Se lee todo como texto para no alterar el formato original de los valores
    df = pd.read_csv(entrada, sep=";", encoding="latin1", dtype=str, keep_default_na=False)
    depurado, eliminados = depurar(df, columna_fecha, claves_dup, entrada.name, nombre)
    depurado = marcar_base(depurado, nombre)
    depurado.to_csv(salida, sep=";", encoding="latin1", index=False, lineterminator="\r\n")
    if "BASE_ANALISIS" in depurado:
        print("    base de análisis:", depurado["BASE_ANALISIS"].value_counts().to_dict())
    return eliminados


def depurar_excel(nombre, hoja, columna_fecha, claves_dup):
    entrada = CARPETA_ENTRADA / f"BD_2022-2024_{nombre}.xlsx"
    salida = CARPETA_SALIDA / f"BD_2022-2024_{nombre}_depurados.xlsx"

    df = pd.read_excel(entrada, sheet_name=hoja).dropna(how="all")
    depurado, _ = depurar(df, columna_fecha, claves_dup, f"{entrada.name} [{hoja}]", nombre)
    marcar_base(depurado, nombre).to_excel(salida, sheet_name=hoja, index=False)


if __name__ == "__main__":
    registro = []
    for nombre, (hoja, columna_fecha, claves_dup) in BASES.items():
        registro.append(depurar_csv(nombre, columna_fecha, claves_dup))
        depurar_excel(nombre, hoja, columna_fecha, claves_dup)

    registro = pd.concat(registro, ignore_index=True)
    registro.to_csv(CARPETA_SALIDA / "registros_eliminados.csv", sep=";",
                    encoding="latin1", index=False, lineterminator="\r\n")
    print("\nRegistros eliminados (registros_eliminados.csv):")
    print(registro.groupby(["base", "motivo"]).size().to_string())
