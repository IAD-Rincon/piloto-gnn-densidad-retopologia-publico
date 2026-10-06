"""Reporte de datos (`analisis/reporte_datos.md`): solo se anexa, nunca se reescribe.

Cada sección termina con un marcador `<!-- fin:<clave> -->`; el contenido nuevo
se inserta justo antes del marcador, de modo que las entradas anteriores quedan intactas.
"""
from __future__ import annotations

import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo

from .io_mallas import RAIZ, entorno

RUTA = RAIZ / "analisis" / "reporte_datos.md"

SECCIONES = {
    "entorno": "## 0. Ficha del entorno",
    "bitacora": "## 1. Bitácora cronológica",
    "fase0": "### Fase 0: Instrumentos",
    "fase1": "### Fase 1: Datos",
    "fase2": "### Fase 2: Etiquetas y mapas",
    "fase3": "### Fase 3: Etapa A",
    "fase4": "### Fase 4: Etapa B",
    "inventario": "## 3. Inventario de archivos",
    "pendientes": "## 4. Pendientes y preguntas abiertas",
}

CAMPOS_BITACORA = [
    ("accion", "Acción"),
    ("unidades", "Unidades/tratamientos"),
    ("equipo", "Equipo y calibración"),
    ("condiciones", "Condiciones"),
    ("procedimiento", "Procedimiento y desviaciones"),
    ("resultados", "Resultados crudos"),
    ("fallos", "Fallos y exclusiones"),
    ("duracion", "Duración"),
    ("operador", "Operador"),
]


def ahora() -> str:
    return datetime.now(ZoneInfo(entorno()["zona_horaria"])).isoformat(timespec="minutes")


def commit_actual() -> str:
    p = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else "sin commits"


def crear_si_falta() -> None:
    if RUTA.exists():
        return
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    partes = ["# Reporte de datos: Piloto de factibilidad GNN-densidad\n"]
    for clave, titulo in SECCIONES.items():
        if clave == "fase0":
            partes.append("## 2. Datos por fase\n")
        partes.append(f"{titulo}\n")
        if clave == "inventario":
            partes.append("| ruta | tipo | fase | descripción | hash SHA-256 |\n|---|---|---|---|---|")
        partes.append(f"<!-- fin:{clave} -->\n")
    RUTA.write_text("\n".join(partes))


def agregar(seccion: str, texto: str) -> None:
    """Anexa `texto` al final de la sección indicada."""
    crear_si_falta()
    marca = f"<!-- fin:{seccion} -->"
    contenido = RUTA.read_text()
    if marca not in contenido:
        raise KeyError(seccion)
    sep = "" if seccion == "inventario" else "\n"
    RUTA.write_text(contenido.replace(marca, f"{texto.rstrip()}\n{sep}{marca}", 1))


def agregar_bitacora(fase: str, titulo: str, **campos) -> None:
    """Entrada cronológica. Campos: accion, unidades, equipo, condiciones,
    procedimiento, resultados, fallos, duracion, operador."""
    campos.setdefault("operador", "Claude Code (sesión)")
    lineas = [f"### [{ahora().replace('T', ' ')}] Fase {fase}: {titulo}"]
    for clave, etiqueta in CAMPOS_BITACORA:
        lineas.append(f"- **{etiqueta}:** {campos.get(clave, 'n/a')}")
    agregar("bitacora", "\n".join(lineas))


def agregar_inventario(filas) -> None:
    """filas: iterable de (ruta, tipo, fase, descripcion, hash)."""
    agregar("inventario", "\n".join(f"| `{r}` | {t} | {f} | {d} | `{h}` |" for r, t, f, d, h in filas))
