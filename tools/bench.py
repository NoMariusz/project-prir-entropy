#!/usr/bin/env python3
"""Pomiary czasu wszystkich wersji entropy_*.

Użycie (z katalogu głównego repozytorium, po zbudowaniu programów):
  python3 tools/bench.py [--data data] [--out results] [--repeats 5] [--sizes 100M,500M,1G]
                         [--only skalowanie,gpu,przyrostowy,dokladnosc]

Każda konfiguracja: jedno uruchomienie na rozgrzewkę, potem --repeats pomiarów.
Surowe czasy etapów trafiają do <out>/pomiary.csv (format długi: jeden wiersz na etap
jednego uruchomienia), konfiguracja sprzętu do <out>/system.txt, a wyniki programu dla
plików segmenty.bin do <out>/dokladnosc/. Wykresy tworzy tools/plots.py.

Duże pliki (losowy_N.bin z tools/gen_data.py oraz stale_N.bin i wzorzec16_N.bin
o tej samej budowie co małe pliki testowe) są tworzone w --data, jeśli ich brakuje.
Dla miarodajnego odczytu --data powinno leżeć na dysku Linuksa (w WSL: nie /mnt/c).
"""
import argparse
import csv
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

BIN = {"seq": "seq/entropy_seq", "omp": "omp/entropy_omp",
       "mpi": "mpi/entropy_mpi", "gpu": "gpu/entropy_gpu"}
UNITS = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}
FIELDS = ["eksperyment", "wersja", "plik", "rozmiar_B", "okno", "krok", "tryb", "watki",
          "procesy", "dist", "blok", "powtorzenie", "etap", "czas_s"]


def parse_size(s):
    return int(s[:-1]) * UNITS[s[-1]] if s[-1] in UNITS else int(s)


def size_label(n):
    for u in ("G", "M", "K"):
        if n % UNITS[u] == 0:
            return f"{n // UNITS[u]}{u}"
    return str(n)


def make_file(data, kind, size):
    path = os.path.join(data, f"{kind}_{size_label(size)}.bin")
    if os.path.exists(path) and os.path.getsize(path) == size:
        return path
    print(f"  tworzę {path}")
    if kind == "losowy":
        subprocess.run([sys.executable, "tools/gen_data.py", "--out", data, "--size", str(size)],
                       check=True, stdout=subprocess.DEVNULL)
        os.replace(os.path.join(data, f"losowy_{size}.bin"), path)
        return path
    chunk = bytes(1024 * 1024) if kind == "stale" else bytes(range(16)) * (1024 * 1024 // 16)
    with open(path, "wb") as f:
        left = size
        while left > 0:
            n = min(len(chunk), left)
            f.write(chunk[:n])
            left -= n
    return path


def system_info(out):
    cmds = ["uname -a", "lscpu", "free -h", "nproc", "g++ --version", "mpirun --version",
            "nvcc --version", "nvidia-smi"]
    with open(os.path.join(out, "system.txt"), "w") as f:
        for c in cmds:
            r = subprocess.run(c, shell=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            f.write(f"$ {c}\n{r.stdout}{r.stderr}\n")


class Bench:
    def __init__(self, out, repeats, mpirun):
        self.repeats, self.mpirun = repeats, mpirun
        self.tmp = tempfile.mkdtemp(prefix="entropy_bench_")
        path = os.path.join(out, "pomiary.csv")
        new = not os.path.exists(path)
        self.f = open(path, "a", newline="")
        self.w = csv.DictWriter(self.f, FIELDS)
        if new:
            self.w.writeheader()

    def run(self, exp, version, path, window=4096, step=4096, mode="full",
            threads="", procs="", dist="", block=""):
        cmd = [BIN[version], "--input", path, "--window", str(window), "--step", str(step),
               "--mode", mode, "--out", self.tmp]
        if version == "omp":
            cmd += ["--threads", str(threads)]
        if version == "mpi":
            cmd = self.mpirun + ["-np", str(procs)] + cmd + ["--dist", dist]
        if version == "gpu":
            cmd += ["--block", str(block)]
        desc = f"{version} {os.path.basename(path)} W={window} S={step} {mode} " \
               f"t={threads} np={procs} {dist} b={block}"
        print(" ", desc, flush=True)
        for rep in range(self.repeats + 1):  # rep 0 = rozgrzewka, nie zapisujemy
            r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if r.returncode != 0:
                print(f"    błąd ({r.returncode}): {r.stderr.strip()}")
                return
            if rep == 0:
                continue
            with open(os.path.join(self.tmp, "czasy.csv")) as f:
                for row in csv.DictReader(f):
                    self.w.writerow({"eksperyment": exp, "wersja": version,
                                     "plik": os.path.basename(path),
                                     "rozmiar_B": os.path.getsize(path), "okno": window,
                                     "krok": step, "tryb": mode, "watki": threads,
                                     "procesy": procs, "dist": dist, "blok": block,
                                     "powtorzenie": rep, "etap": row["etap"],
                                     "czas_s": row["czas_s"]})
        self.f.flush()

    def close(self):
        self.f.close()
        shutil.rmtree(self.tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--sizes", default="100M,500M,1G")
    ap.add_argument("--counts", default="1,2,4,8", help="liczby wątków OpenMP i procesów MPI")
    ap.add_argument("--blocks", default="32,64,128,256,512,1024")
    ap.add_argument("--mpirun", default="mpirun --oversubscribe")
    ap.add_argument("--only", default="skalowanie,gpu,przyrostowy,dokladnosc")
    a = ap.parse_args()

    present = {n for n, p in BIN.items() if os.access(p, os.X_OK)}
    print("Wersje:", ", ".join(sorted(present)))
    sizes = [parse_size(s) for s in a.sizes.split(",")]
    counts = [int(c) for c in a.counts.split(",")]
    blocks = [int(b) for b in a.blocks.split(",")]
    only = set(a.only.split(","))
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.data, exist_ok=True)
    system_info(a.out)
    b = Bench(a.out, a.repeats, shlex.split(a.mpirun))

    if "skalowanie" in only:
        print("Skalowanie: seq, OpenMP, MPI, GPU (blok 256) dla plików losowych")
        for size in sizes:
            path = make_file(a.data, "losowy", size)
            if "seq" in present:
                b.run("skalowanie", "seq", path)
            for c in counts:
                if "omp" in present:
                    b.run("skalowanie", "omp", path, threads=c)
                if "mpi" in present:
                    for dist in ("read", "send"):
                        b.run("skalowanie", "mpi", path, procs=c, dist=dist)
            if "gpu" in present:
                b.run("skalowanie", "gpu", path, block=256)

    if "gpu" in only and "gpu" in present:
        print("GPU: rozmiar bloku i zawartość pliku")
        for size in sizes:
            for kind in ("losowy", "stale", "wzorzec16"):
                path = make_file(a.data, kind, size)
                for blk in blocks:
                    b.run("gpu", "gpu", path, block=blk)

    if "przyrostowy" in only:
        print("Tryb przyrostowy: W = 4096, różne kroki, plik 100M")
        path = make_file(a.data, "losowy", sizes[0])
        par = max(counts)
        for step in (4096, 1024, 256, 64):
            for mode in ("full", "incremental"):
                if "seq" in present:
                    b.run("przyrostowy", "seq", path, step=step, mode=mode)
                if "omp" in present:
                    b.run("przyrostowy", "omp", path, step=step, mode=mode, threads=par)
                if "mpi" in present:
                    b.run("przyrostowy", "mpi", path, step=step, mode=mode, procs=par, dist="read")
                if "gpu" in present:
                    b.run("przyrostowy", "gpu", path, step=step, mode=mode, block=256)
    b.close()

    if "dokladnosc" in only:
        print("Dokładność lokalizacji granic w segmenty.bin")
        if not os.path.exists(os.path.join(a.data, "segmenty.bin")):
            subprocess.run([sys.executable, "tools/gen_data.py", "--out", a.data], check=True)
        dst = os.path.join(a.out, "dokladnosc")
        shutil.copy(os.path.join(a.data, "segmenty_granice.csv"), os.path.join(a.out, "segmenty_granice.csv"))
        for w, s in ((4096, 4096), (4096, 1024), (1024, 1024), (1024, 256), (256, 64)):
            out = os.path.join(dst, f"W{w}_S{s}")
            subprocess.run([BIN["seq"], "--input", os.path.join(a.data, "segmenty.bin"),
                            "--window", str(w), "--step", str(s), "--out", out], check=True)
    print("Gotowe. Wykresy: python3 tools/plots.py")


if __name__ == "__main__":
    main()
