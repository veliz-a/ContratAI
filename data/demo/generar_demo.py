"""Genera los CSV sintéticos de la demo de ContratAI (reproducible, semilla fija).

    uv run python data/demo/generar_demo.py

Criterios:
- Proveedores con nombres inventados y RUC del rango ficticio 20999xxxxxx,
  para no coincidir con empresas reales.
- Entidades públicas reales, pero contratos y RUC (20888xxxxxx) inventados.
- Mezcla de rubros: tecnológicos (los que filtra ContratAI) y no tecnológicos
  (limpieza, obras, vigilancia...) para que el filtrado tenga sentido.
- Montos con distribución realista: mayoría de procesos pequeños
  (dentro de la capacidad de una MYPE) y algunos grandes.
- Fechas entre 01/2024 y 10/2026, nunca posteriores al corte (30/11/2026).
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(32069)
OUT = Path(__file__).resolve().parent
CORTE = "30/11/2026"
FUENTE = "Dataset sintético ContratAI"

ENTIDADES = [
    ("Ministerio de Cultura", "20888000001"),
    ("Municipalidad de Miraflores", "20888000002"),
    ("Municipalidad Provincial de Lima", "20888000003"),
    ("Gobierno Regional de Arequipa", "20888000004"),
    ("Hospital Nacional Dos de Mayo", "20888000005"),
    ("Instituto Nacional de Salud", "20888000006"),
    ("Universidad Nacional Mayor de San Marcos", "20888000007"),
    ("Gobierno Regional de Cusco", "20888000008"),
    ("Municipalidad Provincial de Trujillo", "20888000009"),
    ("Superintendencia Nacional de Aduanas y Administración Tributaria", "20888000010"),
]

# (nombre, perfil): perfil indica el rango de montos en que suele ganar.
PROVEEDORES_TI = [
    ("Kallpa Tech Demo SAC", "pequeño"),
    ("Inti Sistemas Ficticio EIRL", "pequeño"),
    ("Nube Andina Demo SAC", "mediano"),
    ("Qhapaq Digital Ficticio SAC", "mediano"),
    ("Soporte Wari Demo EIRL", "pequeño"),
    ("Red Pacífico TI Ficticio SAC", "grande"),
    ("Chaski Informática Demo SAC", "mediano"),
    ("Condor Data Ficticio SAC", "grande"),
]
PROVEEDORES_OTROS = [
    ("Limpieza Integral Demo SAC", "limpieza"),
    ("Constructora Ficticia del Sur SAC", "obras"),
    ("Vigilancia Segura Demo SAC", "vigilancia"),
    ("Útiles y Papelería Ficticio EIRL", "utiles"),
]

SERVICIOS_TI = [
    ("Servicio de soporte técnico informático", "Soporte técnico presencial y remoto a usuarios de la entidad.", (8_000, 90_000)),
    ("Servicio de mesa de ayuda y asistencia técnica", "Mesa de ayuda de primer y segundo nivel para incidencias informáticas.", (15_000, 180_000)),
    ("Mantenimiento preventivo y correctivo de equipos de cómputo", "Mantenimiento preventivo y correctivo de computadoras e impresoras.", (6_000, 120_000)),
    ("Instalación y configuración de software", "Instalación, configuración y actualización de software ofimático y de seguridad.", (5_000, 60_000)),
    ("Alquiler de laptops", "Alquiler de laptops con soporte incluido para personal administrativo.", (12_000, 250_000)),
    ("Alquiler de estaciones de trabajo", "Alquiler de estaciones de trabajo para áreas usuarias.", (20_000, 300_000)),
    ("Adquisición de computadoras de escritorio", "Adquisición de equipos de cómputo con garantía.", (60_000, 900_000)),
    ("Implementación de centro de datos", "Implementación y puesta en marcha de infraestructura de centro de datos.", (400_000, 2_500_000)),
]
SERVICIOS_OTROS = {
    "limpieza": ("Servicio de limpieza de oficinas", "Limpieza y desinfección de ambientes.", (30_000, 400_000)),
    "obras": ("Mejoramiento de infraestructura de local institucional", "Obra de mejoramiento de local.", (300_000, 3_000_000)),
    "vigilancia": ("Servicio de seguridad y vigilancia", "Vigilancia privada de sedes.", (50_000, 600_000)),
    "utiles": ("Adquisición de útiles de oficina", "Adquisición de material de escritorio.", (3_000, 40_000)),
}
RANGO_PERFIL = {"pequeño": (0, 70_000), "mediano": (30_000, 250_000), "grande": (150_000, 10**9)}


def ruc_ficticio(i):
    return f"20999{i:06d}"


def fecha():
    d = date(2024, 1, 1) + timedelta(days=random.randint(0, (date(2026, 10, 31) - date(2024, 1, 1)).days))
    return d


def monto(lo, hi):
    # Log-uniforme: más procesos pequeños que grandes.
    import math
    return round(math.exp(random.uniform(math.log(lo), math.log(hi))), 2)


rucs = {n: ruc_ficticio(i + 1) for i, (n, _) in enumerate(PROVEEDORES_TI + PROVEEDORES_OTROS)}
rows = []
for k in range(1, 321):
    entidad, ruc_ent = random.choice(ENTIDADES)
    d = fecha()
    if random.random() < 0.78:
        objeto, desc, (lo, hi) = random.choice(SERVICIOS_TI)
        adj = monto(lo, hi)
        candidatos = [p for p, perf in PROVEEDORES_TI if RANGO_PERFIL[perf][0] <= adj <= RANGO_PERFIL[perf][1]]
        proveedor = random.choice(candidatos or [p for p, _ in PROVEEDORES_TI])
    else:
        proveedor, rubro = random.choice(PROVEEDORES_OTROS)
        objeto, desc, (lo, hi) = SERVICIOS_OTROS[rubro]
        adj = monto(lo, hi)
    referencial = round(adj / random.uniform(0.85, 0.99), 2)
    rows.append({
        "id": f"DEMO-{k:04d}",
        "anio": d.year,
        "entidad": entidad,
        "ruc_entidad": ruc_ent,
        "objeto": objeto,
        "descripcion": f"{desc} Contratación de {entidad}.",
        "proveedor": proveedor,
        "ruc_proveedor": rucs[proveedor],
        "monto_referencial": referencial,
        "monto_adjudicado": adj,
        "fecha_publicacion": d.strftime("%d/%m/%Y"),
        "estado_registro": "Adjudicado" if random.random() < 0.93 else "Consentido",
        "fuente": FUENTE,
        "fecha_corte": CORTE,
    })
rows.sort(key=lambda r: r["id"])

with open(OUT / "adjudicaciones_demo.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

# Sanciones: un registro por proveedor TI, consistente.
SANCIONES = {
    "Condor Data Ficticio SAC": ("Sanción ilustrativa: inhabilitación temporal", "Ejemplo ficticio: presentación de documentación inexacta (3 meses)."),
    "Red Pacífico TI Ficticio SAC": ("Sanción ilustrativa: multa", "Ejemplo ficticio: incumplimiento injustificado de obligaciones contractuales."),
    "Chaski Informática Demo SAC": ("Sanción ilustrativa: inhabilitación temporal", "Ejemplo ficticio: no suscribir contrato tras obtener la buena pro (4 meses)."),
}
sanc = []
for nombre, _ in PROVEEDORES_TI:
    tipo, det = SANCIONES.get(nombre, ("Sin registro en muestra demo", "No figura en la muestra ficticia; no implica ausencia de sanciones reales."))
    sanc.append({
        "proveedor": nombre, "ruc_proveedor": rucs[nombre], "tipo_registro": tipo,
        "detalle": det, "fecha_corte": CORTE, "fuente": FUENTE,
    })
with open(OUT / "sanciones_demo.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(sanc[0]))
    w.writeheader()
    w.writerows(sanc)

print(f"{len(rows)} adjudicaciones y {len(sanc)} registros de sanciones generados.")
