#!/usr/bin/env python3
"""Roda src/modelo.py em todas as instancias e gera resultados/solver/resumo.csv.

Uso:
    python3 src/rodar_solver.py [--tempo 1800] [--paralelo 6] [--saida DIR]
                                [--inicial-dir DIR] [instancias...]

Com --inicial-dir, se existir DIR/X.txt ele e passado como solucao inicial
(--inicial) do modelo para a instancia X (warm start).

Para cada instancia X grava em --saida (default resultados/solver/):
    X.log  log completo do HiGHS
    X.sol  melhor solucao (um setor por linha)
    X.txt  resumo impresso pelo modelo (stderr)
"""

import argparse
import csv
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BKV = {
    "jifc01": 88063, "jifc02": 136257, "jifc03": 186418, "jifc04": 209722,
    "jifc05": 62273, "jifc06": 103748, "jifc07": 118878, "jifc08": 141621,
    "jifc09": 45345, "jifc10": 59368, "jifc11": 76498, "jifc12": 88180,
}
LINE = re.compile(
    r"valor=(?P<valor>\d+) limitante=(?P<limitante>[\d.einf+-]+) gap=(?P<gap>[\d.inf]+)% "
    r"tempo=(?P<tempo>[\d.]+)s"
)


def run(inst, tempo, outdir, inicial_dir):
    name = inst.stem
    cmd = [sys.executable, str(ROOT / "src" / "modelo.py"), str(outdir / f"{name}.sol"),
           "--tempo", str(tempo), "--log", str(outdir / f"{name}.log")]
    if inicial_dir and (inicial_dir / f"{name}.txt").exists():
        cmd += ["--inicial", str(inicial_dir / f"{name}.txt")]
    with open(inst) as stdin, open(outdir / f"{name}.txt", "w") as err:
        subprocess.run(cmd, stdin=stdin, stdout=subprocess.DEVNULL, stderr=err, check=False)
    text = (outdir / f"{name}.txt").read_text()
    m = LINE.search(text)
    status = re.search(r"status=(.*?) valido=(\w+)", text)
    row = {"instancia": name, "bkv": BKV.get(name, "")}
    if m:
        row.update(m.groupdict())
    if status:
        row["status"], row["valido"] = status.group(1), status.group(2)
    print(f"{name}: {row}", flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("instancias", nargs="*", type=Path,
                        default=sorted((ROOT / "instances").glob("*.dat")))
    parser.add_argument("--tempo", type=float, default=1800.0,
                        help="limite de tempo por instancia em segundos (default: 1800)")
    parser.add_argument("--paralelo", type=int, default=6,
                        help="instancias rodando ao mesmo tempo (default: 6)")
    parser.add_argument("--saida", type=Path, default=ROOT / "resultados" / "solver",
                        help="diretorio de saida (default: resultados/solver)")
    parser.add_argument("--inicial-dir", type=Path,
                        help="diretorio com solucoes iniciais X.txt (warm start)")
    args = parser.parse_args()

    outdir = args.saida
    outdir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.paralelo) as pool:
        rows = list(pool.map(lambda i: run(i, args.tempo, outdir, args.inicial_dir),
                             args.instancias))

    fields = ["instancia", "bkv", "valor", "limitante", "gap", "tempo", "status", "valido"]
    with open(outdir / "resumo.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"resumo em {outdir / 'resumo.csv'}")


if __name__ == "__main__":
    main()
