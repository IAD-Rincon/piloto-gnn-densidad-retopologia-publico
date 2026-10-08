"""E-006: descarga de fuentes con quads conservados (Poly Haven, Human Base Meshes, lote de Objaverse-XL/GitHub).

Escribe originales/{polyhaven,human_base_meshes,objaverse_xl_github}/ y grupos/fuentes_quads_manifiesto.csv
(id, fuente, ruta, sha256, bytes, licencia, autor, url). Los originales quedan en solo lectura.
"""
import json
import os
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from piloto.io_mallas import RAIZ, cargar_yaml, rel, sha256

CFG = cargar_yaml("config/fase1_fuentes_quads.yaml")
ORIG = RAIZ / "originales"


def bajar(url, destino, agente="piloto-tesis-upchiapas/0.1", bytes_max=None):
    if destino.exists():
        return "ya presente"
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".tmp")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": agente})
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
            n = 0
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                n += len(b)
                if bytes_max and n > bytes_max:
                    raise ValueError("supera bytes_max")
                f.write(b)
        os.replace(tmp, destino)
        os.chmod(destino, 0o444)
        return "ok"
    except Exception as e:
        if tmp.exists():
            tmp.unlink()
        return f"fallo: {e!r}"[:200]


def polyhaven():
    c = CFG["polyhaven"]

    def api(ruta):
        req = urllib.request.Request(c["api"] + ruta, headers={"User-Agent": c["agente"]})
        return json.loads(urllib.request.urlopen(req, timeout=60).read())

    activos = api("/assets?type=models")
    (ORIG / "polyhaven").mkdir(parents=True, exist_ok=True)
    (ORIG / "polyhaven/assets_api.json").write_text(json.dumps(activos, indent=1))

    def uno(aid):
        info = activos[aid]
        fila = {"id": f"ph_{aid}", "fuente": "polyhaven", "licencia": "CC0", "autor": "; ".join(info.get("authors", {})),
                "url": f"https://polyhaven.com/a/{aid}", "categorias": ";".join(info.get("categories", [])),
                "caras_meta": info.get("polycount")}
        try:
            b = api(f"/files/{aid}")["blend"][c["resolucion"]]["blend"]
            destino = ORIG / "polyhaven" / f"{aid}.blend"
            fila["estado"] = bajar(b["url"], destino, c["agente"], c["bytes_max"])
            if destino.exists():
                fila.update({"ruta": rel(destino), "sha256": sha256(destino), "bytes": destino.stat().st_size})
        except Exception as e:
            fila["estado"] = f"fallo: {e!r}"[:200]
        return fila

    with ThreadPoolExecutor(6) as ex:
        return list(ex.map(uno, sorted(activos)))


def human_base_meshes():
    c = CFG["human_base_meshes"]
    d = ORIG / "human_base_meshes"
    z = d / os.path.basename(c["url"])
    estado = bajar(c["url"], z)
    fila = {"id": "hbm", "fuente": "human_base_meshes", "licencia": "CC0", "autor": "Blender Studio y comunidad",
            "url": c["url"], "estado": estado}
    if z.exists():
        with zipfile.ZipFile(z) as zf:
            blends = [n for n in zf.namelist() if n.endswith(".blend")]
            for n in blends:
                if not (d / n).exists():
                    zf.extract(n, d)
        b = d / blends[0]
        fila.update({"ruta": rel(b), "sha256": sha256(b), "bytes": b.stat().st_size, "sha256_zip": sha256(z)})
    return [fila]


def objaverse_xl():
    import objaverse.xl as oxl

    c = CFG["objaverse_xl_github"]
    ann = oxl.get_annotations(download_dir=str(ORIG / "objaverse_xl"))
    pool = ann[(ann["source"] == "github") & ann["fileType"].isin(c["tipos"]) & ann["license"].isin(c["licencias"])]
    conteo = {"github_total": int((ann["source"] == "github").sum()),
              "github_tipos": int(((ann["source"] == "github") & ann["fileType"].isin(c["tipos"])).sum()),
              "github_tipos_licencia": len(pool),
              "por_licencia": pool["license"].value_counts().to_dict(), "por_tipo": pool["fileType"].value_counts().to_dict()}
    (RAIZ / "metricas/fase1_xl_embudo.json").write_text(json.dumps(conteo, indent=1))
    lote = pool.sort_values("sha256").sample(n=c["n_lote"], random_state=c["semilla"])

    def uno(r):
        partes = r.fileIdentifier.replace("https://github.com/", "").split("/")
        usuario, repo, commit, ruta = partes[0], partes[1], partes[3], "/".join(partes[4:])
        url = f"https://raw.githubusercontent.com/{usuario}/{repo}/{commit}/" + urllib.parse.quote(ruta)
        destino = ORIG / "objaverse_xl_github" / f"{r.sha256}.{r.fileType}"
        fila = {"id": f"xl_{r.sha256[:12]}", "fuente": "objaverse_xl_github", "licencia": r.license,
                "autor": usuario, "url": r.fileIdentifier, "tipo": r.fileType, "sha256_anotado": r.sha256,
                "estado": bajar(url, destino, bytes_max=c["bytes_max"])}
        if destino.exists():
            h = sha256(destino)
            fila.update({"ruta": rel(destino), "sha256": h, "bytes": destino.stat().st_size,
                         "hash_coincide": h == r.sha256})
        return fila

    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(uno, lote.itertuples()))


if __name__ == "__main__":
    t = {}
    filas = []
    for nombre, fn in (("polyhaven", polyhaven), ("human_base_meshes", human_base_meshes), ("objaverse_xl_github", objaverse_xl)):
        t0 = time.perf_counter()
        filas += fn()
        t[nombre] = time.perf_counter() - t0
    df = pd.DataFrame(filas)
    df.to_csv(RAIZ / "grupos/fuentes_quads_manifiesto.csv", index=False)
    (RAIZ / "metricas/fase1_fuentes_descarga_tiempos.json").write_text(json.dumps(t, indent=1))
    print(t)
    print(df.groupby("fuente").agg(n=("id", "size"), con_archivo=("ruta", "count"), MB=("bytes", lambda x: x.sum() / 1e6)).to_string())
    print(df[~df["estado"].isin(["ok", "ya presente"])][["id", "estado"]].to_string())
    print(json.dumps(json.load(open(RAIZ / "metricas/fase1_xl_embudo.json")), indent=1))
    x = df[df.fuente == "objaverse_xl_github"]
    print(x["hash_coincide"].value_counts(dropna=False).to_dict(), x["licencia"].value_counts().to_dict(), x["tipo"].value_counts().to_dict())
