
import re
import pandas as pd

from .config import DATA


PROFILE = {
    "nombre": "NovaTec Soluciones SAC (empresa ficticia de demostración)",
    "ubicacion": "Lima, Perú",
    "tipo": "MYPE tecnológica",
    "experiencia": "Entre 1 y 3 años",
    "capacidad_maxima": 100000,
    "servicios": [
        "soporte técnico",
        "mantenimiento preventivo y correctivo",
        "instalación y configuración de software",
        "alquiler de laptops y estaciones de trabajo"
    ]
}

KEYWORDS = [
    "soporte", "mantenimiento", "laptop", "estacion",
    "estación", "software", "informát", "comput",
    "equipo de computo", "equipo informatico"
]


OECE_COLUMNS = {
    "ENTIDAD": "entidad",
    "ENTIDAD_RUC": "ruc_entidad",
    "DESCRIPCION_PROCESO": "objeto",
    "DESCRIPCION_ITEM": "descripcion",
    "PROVEEDOR": "proveedor",
    "RUC PROVEEDOR": "ruc_proveedor",
    "MONTO_REFERENCIAL_ITEM_SOLES": "monto_referencial",
    "MONTO_ADJUDICADO_ITEM_SOLES": "monto_adjudicado",
    "FECHA_CONVOCATORIA": "fecha_publicacion",
    "ESTADO_ITEM": "estado_registro",
    "OBJETOCONTRACTUAL": "objeto_contractual",
}

SOURCE = {
    "dataset": "adjudicaciones_demo.csv",
    "naturaleza": "SINTÉTICO / FICTICIO",
    "fecha_corte": "30/11/2026",
    "oficial": False,
}


def find_oece_file():
    files = sorted((DATA / "raw").glob("CONOSCE_ADJUDICACIONES*.xlsx"))
    return files[-1] if files else None


_AWARDS = None


def load_awards():
    """Usa el Excel oficial del OECE si está en data/raw/; si no, el CSV demo."""
    global _AWARDS
    if _AWARDS is not None:
        return _AWARDS.copy()

    oece = find_oece_file()
    if oece is not None:
        df = pd.read_excel(oece).rename(columns=OECE_COLUMNS)
        SOURCE.update({
            "dataset": oece.name,
            "naturaleza": "OFICIAL - Portal de Datos Abiertos del OECE",
            "fecha_corte": "Según publicación del OECE (actualización mensual)",
            "oficial": True,
        })
    else:
        df = pd.read_csv(DATA / "demo" / "adjudicaciones_demo.csv")

    required = ["entidad", "objeto", "monto_adjudicado", "proveedor"]
    missing = [column for column in required if column not in df.columns]

    if missing:
        raise ValueError(
            f"Faltan columnas en {SOURCE['dataset']}: " + ", ".join(missing)
        )

    for column in ["objeto", "descripcion", "entidad", "proveedor"]:
        if column in df.columns:
            df[column] = df[column].fillna("").astype(str)

    df["monto_adjudicado"] = pd.to_numeric(
        df["monto_adjudicado"], errors="coerce"
    )

    _AWARDS = df
    return df.copy()


def matching(df):
    text_columns = [
        column for column in ["objeto", "descripcion"]
        if column in df.columns
    ]

    if not text_columns:
        return df.iloc[0:0].copy()

    pattern = "|".join(re.escape(word) for word in KEYWORDS)

    mask = pd.Series(False, index=df.index)

    for column in text_columns:
        mask |= df[column].str.contains(
            pattern, case=False, na=False, regex=True
        )

    return df[mask].copy()


def base_metadata(df, hit):
    return {
        "dataset": SOURCE["dataset"],
        "naturaleza": SOURCE["naturaleza"],
        "fecha_corte": SOURCE["fecha_corte"],
        "filas_total": int(len(df)),
        "coincidencias_tecnologicas": int(len(hit)),
        "capacidad_maxima_mype": PROFILE["capacidad_maxima"],
        "moneda": "Soles peruanos (S/)",
        "advertencia": (
            ("Registros oficiales de adjudicaciones históricas. "
             if SOURCE["oficial"] else
             "Los registros son sintéticos y se utilizan únicamente "
             "para demostrar el funcionamiento del sistema. ")
            + "No representan convocatorias vigentes."
        )
    }


def available_records(df, columns, limit=10):
    selected = [column for column in columns if column in df.columns]
    if not selected:
        return []

    result = df[selected].head(limit).copy()
    return result.where(pd.notna(result), None).to_dict("records")


def service_match_reason(row):
    text = " ".join([
        str(row.get("objeto", "")),
        str(row.get("descripcion", ""))
    ]).lower()

    reasons = []

    if any(word in text for word in ["soporte", "asistencia técnica"]):
        reasons.append("Relacionado con soporte técnico")

    if any(word in text for word in ["mantenimiento", "preventivo", "correctivo"]):
        reasons.append("Relacionado con mantenimiento de equipos")

    if any(word in text for word in ["laptop", "estación de trabajo", "computadora"]):
        reasons.append("Relacionado con equipos informáticos")

    if any(word in text for word in ["software", "instalación", "configuración"]):
        reasons.append("Relacionado con instalación o configuración de software")

    return reasons or ["Coincidencia con el rubro tecnológico"]


def analyze_opportunities(df, hit, out):
    limit = PROFILE["capacidad_maxima"]

    affordable = hit[
        hit["monto_adjudicado"].notna()
        & (hit["monto_adjudicado"] > 0)
        & (hit["monto_adjudicado"] <= limit)
    ].copy()

    affordable = affordable.sort_values(
        "monto_adjudicado", ascending=True
    )

    records = []

    for _, row in affordable.head(12).iterrows():
        record = {
            "id": str(row.get("id", "")),
            "entidad": str(row.get("entidad", "")),
            "objeto": str(row.get("objeto", "")),
            "monto_adjudicado": round(
                float(row["monto_adjudicado"]), 2
            ),
            "proveedor_historico": str(row.get("proveedor", "")),
            "motivos_compatibilidad": service_match_reason(row),
            "clasificacion": "Dentro de la capacidad económica"
        }

        if "descripcion" in row.index:
            record["descripcion"] = str(row["descripcion"])

        records.append(record)

    out.update({
        "tipo_consulta": "oportunidades",
        "total_procesos_compatibles": int(len(hit)),
        "procesos_dentro_capacidad": int(len(affordable)),
        "procesos_fuera_capacidad": int(
            (
                hit["monto_adjudicado"].notna()
                & (hit["monto_adjudicado"] > limit)
            ).sum()
        ),
        "monto_minimo_historico": (
            round(float(affordable["monto_adjudicado"].min()), 2)
            if not affordable.empty else None
        ),
        "monto_maximo_dentro_capacidad": (
            round(float(affordable["monto_adjudicado"].max()), 2)
            if not affordable.empty else None
        ),
        "oportunidades_compatibles": records
    })

    return out


def analyze_entities(hit, out):
    if hit.empty:
        out["entidades"] = []
        return out

    grouped = (
        hit.groupby("entidad")
        .agg(
            contratos_historicos=("id", "count")
            if "id" in hit.columns
            else ("objeto", "count"),
            monto_total=("monto_adjudicado", "sum"),
            monto_promedio=("monto_adjudicado", "mean")
        )
        .sort_values("contratos_historicos", ascending=False)
        .head(10)
        .reset_index()
    )

    grouped[["monto_total", "monto_promedio"]] = (
        grouped[["monto_total", "monto_promedio"]].round(2)
    )

    out["tipo_consulta"] = "entidades"
    out["entidades"] = grouped.to_dict("records")

    return out


def analyze_competitors(hit, out):
    if hit.empty:
        out["competidores"] = []
        return out

    grouped = (
        hit.groupby("proveedor")
        .agg(
            adjudicaciones=("objeto", "count"),
            monto_total=("monto_adjudicado", "sum"),
            monto_promedio=("monto_adjudicado", "mean")
        )
        .sort_values("adjudicaciones", ascending=False)
        .head(10)
        .reset_index()
    )

    grouped[["monto_total", "monto_promedio"]] = (
        grouped[["monto_total", "monto_promedio"]].round(2)
    )

    out["tipo_consulta"] = "competidores"
    out["competidores"] = grouped.to_dict("records")
    out["nota_competencia"] = (
        "La participación se calcula a partir de adjudicaciones "
        "históricas de la muestra. No representa la totalidad "
        "del mercado ni demuestra capacidad actual del proveedor."
    )

    return out


def analyze_growth(hit, out):
    limit = PROFILE["capacidad_maxima"]

    valid = hit[
        hit["monto_adjudicado"].notna()
        & (hit["monto_adjudicado"] > 0)
    ].copy()

    within = valid[valid["monto_adjudicado"] <= limit]
    above = valid[valid["monto_adjudicado"] > limit]

    larger_contracts = above.sort_values(
        "monto_adjudicado", ascending=True
    )

    out["tipo_consulta"] = "crecimiento"
    out["capacidad_actual_mype"] = limit
    out["contratos_dentro_capacidad"] = int(len(within))
    out["contratos_superiores_capacidad"] = int(len(above))

    out["contratos_mayor_valor"] = available_records(
        larger_contracts,
        [
            "id", "entidad", "objeto", "monto_adjudicado",
            "proveedor"
        ],
        limit=10
    )

    out["monto_maximo_muestra"] = (
        round(float(valid["monto_adjudicado"].max()), 2)
        if not valid.empty else None
    )

    out["orientacion"] = [
        "Consolidar experiencia en contratos compatibles con la capacidad actual.",
        "Documentar contratos ejecutados y conformidades de servicio.",
        "Fortalecer la capacidad operativa y disponibilidad de equipos.",
        "Evaluar contratos de mayor monto de forma gradual.",
        "Revisar los requisitos de cada procedimiento antes de participar."
    ]

    return out


def analyze(question):
    df = load_awards()
    hit = matching(df)
    q = question.lower()

    out = base_metadata(df, hit)

    if any(word in q for word in [
        "entidad", "instituci", "quién contrata", "quienes contratan"
    ]):
        return analyze_entities(hit, out)

    if any(word in q for word in [
        "competidor", "proveedor", "quién ganó", "quienes ganaron"
    ]):
        return analyze_competitors(hit, out)

    if any(word in q for word in [
        "crecer", "mayor valor", "contrato de mayor",
        "fortalecer", "contratos mayores"
    ]):
        return analyze_growth(hit, out)

    return analyze_opportunities(df, hit, out)


def sanctions_lookup(question):
    path = DATA / "demo" / "sanciones_demo.csv"
    df = pd.read_csv(path)

    records = (
        df.fillna("")
        .head(15)
        .astype(str)
        .to_dict("records")
    )

    return {
        "tipo_consulta": "sanciones",
        "dataset": "sanciones_demo.csv",
        "naturaleza": "SINTÉTICO / FICTICIO",
        "fecha_corte": "30/11/2026",
        "registros_consultados": int(len(df)),
        "columnas_disponibles": list(df.columns),
        "registros_muestra": records,
        "recomendaciones_generales": [
            "Cumplir las obligaciones contractuales.",
            "Presentar documentación auténtica y verificable.",
            "No presentar información falsa o inexacta.",
            "Revisar las bases y requisitos antes de ofertar.",
            "Cumplir los plazos y condiciones del contrato.",
            "Verificar la situación del proveedor en las fuentes oficiales."
        ],
        "limitacion": (
            "La muestra es ficticia. No permite afirmar la situación "
            "real de ningún proveedor ni identificar todas las "
            "infracciones o sanciones aplicables. No se ha cargado "
            "el registro oficial del Tribunal de Contrataciones Públicas."
        )
    }
