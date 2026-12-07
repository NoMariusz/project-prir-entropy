#!/usr/bin/env python3
"""Testy poprawności wszystkich wersji entropy_* względem entropy_seq (tryb full).

Użycie (z katalogu głównego repozytorium, po zbudowaniu programów):
  python3 tools/check.py [--data data] [--out results/testy] [--mpirun "mpirun --oversubscribe"]

Wersje, których program nie istnieje, są pomijane. Wynik: tabela na stdout oraz
results/testy/podsumowanie.csv (wersja, uruchomienia, błędy, największe |ΔH|).
Kod wyjścia 0 – wszystkie testy przeszły, 1 – co najmniej jeden błąd.
"""
import argparse
import csv
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

TOL = 1e-9

FILES = ["stale.bin", "wzorzec16.bin", "losowy.bin", "segmenty.bin", "pusty.bin",
         "nierowny.bin", "lorem_ipsum.txt", "only_text.pdf"]

# (W, S): domyślne, nachodzące okna, wartości niepodzielne przez siebie,
# jedno pełne okno na 64 KiB, plik krótszy od okna (tylko okno niepełne).
WINDOWS = [(4096, 4096), (4096, 1024), (1000, 300), (65536, 65536), (100000, 100000)]

BIN = {
    "seq": "seq/entropy_seq",
    "omp": "omp/entropy_omp",
    "mpi": "mpi/entropy_mpi",
    "gpu": "gpu/entropy_gpu",
}


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def run(cmd, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    r = subprocess.run(cmd + ["--out", out_dir], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode, r.stderr.strip()


def compare(ref_dir, dir_):
    """Zwraca (lista błędów, największe |ΔH|)."""
    errors, max_dh = [], 0.0
    ref, got = read_csv(os.path.join(ref_dir, "entropia.csv")), read_csv(os.path.join(dir_, "entropia.csv"))
    if len(ref) != len(got):
        return [f"liczba okien {len(got)} zamiast {len(ref)}"], max_dh
    for a, b in zip(ref, got):
        for key in ("okno", "poczatek", "dlugosc", "niepelne"):
            if a[key] != b[key]:
                errors.append(f"okno {a['okno']}: {key} = {b[key]} zamiast {a[key]}")
        dh = abs(float(a["entropia"]) - float(b["entropia"]))
        max_dh = max(max_dh, dh)
        if dh > TOL:
            errors.append(f"okno {a['okno']}: |ΔH| = {dh:.3e}")
    pos = lambda d: [r["pozycja"] for r in read_csv(os.path.join(d, "zmiany.csv"))]
    if pos(ref_dir) != pos(dir_):
        errors.append("różne pozycje w zmiany.csv")
    return errors[:5], max_dh


def expected(name, w, rows):
    """Wartości oczekiwane z tabeli generatora (tylko pełne okna)."""
    errors = []
    for r in rows:
        if r["niepelne"] == "1":
            continue
        h = float(r["entropia"])
        if name == "stale.bin" and h != 0.0:
            errors.append(f"stale.bin: H = {h} zamiast 0")
        if name == "wzorzec16.bin" and w % 16 == 0 and abs(h - 4.0) > TOL:
            errors.append(f"wzorzec16.bin: H = {h} zamiast 4")
        if name == "losowy.bin" and w >= 4096 and h < 7.9:
            errors.append(f"losowy.bin: H = {h} < 7.9")
    return errors[:3]


def variants(present, mpirun):
    """(nazwa wersji, opis konfiguracji, polecenie bez --out, czy tryb przyrostowy)."""
    for mode in ("full", "incremental"):
        inc = mode == "incremental"
        if "seq" in present and inc:
            yield "seq", mode, [BIN["seq"], "--mode", mode], inc
        if "omp" in present:
            for t in (1, 2, 3, 8):
                yield "omp", f"{mode} t={t}", [BIN["omp"], "--mode", mode, "--threads", str(t)], inc
        if "mpi" in present:
            for np_ in (1, 3, 8):
                for dist in ("read", "send"):
                    yield ("mpi", f"{mode} np={np_} {dist}",
                           mpirun + ["-np", str(np_), BIN["mpi"], "--mode", mode, "--dist", dist], inc)
        if "gpu" in present:
            for b in (32, 256, 1024):
                yield "gpu", f"{mode} block={b}", [BIN["gpu"], "--mode", mode, "--block", str(b)], inc


def exit_codes(present, mpirun, data):
    """Kody wyjścia: 1 – błędne parametry, 2 – brak pliku."""
    errors = []
    tmp = tempfile.mkdtemp()
    for name in present:
        base = [BIN[name]] if name != "mpi" else mpirun + ["-np", "2", BIN["mpi"]]
        good = os.path.join(data, "losowy.bin")
        cases = [(["--input", good, "--step", "0"], 1),
                 (["--input", good, "--window", "10", "--step", "20"], 1),
                 (["--input", good, "--mode", "fast"], 1),
                 (["--input", good, "--nieznany", "1"], 1),
                 (["--input", os.path.join(data, "nie_ma.bin")], 2)]
        for args, code in cases:
            r = subprocess.run(base + args + ["--out", tmp], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if r.returncode != code:
                errors.append(f"{name} {' '.join(args)}: kod {r.returncode} zamiast {code}")
    shutil.rmtree(tmp, ignore_errors=True)
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results/testy")
    ap.add_argument("--mpirun", default="mpirun --oversubscribe")
    a = ap.parse_args()
    mpirun = shlex.split(a.mpirun)

    if not os.path.exists(os.path.join(a.data, "segmenty.bin")):
        subprocess.run([sys.executable, "tools/gen_data.py", "--out", a.data], check=True)
    present = [n for n, path in BIN.items() if os.access(path, os.X_OK)]
    if "seq" not in present:
        sys.exit("Brak seq/entropy_seq – najpierw make -C seq")
    print("Wersje:", ", ".join(present))

    work = tempfile.mkdtemp(prefix="entropy_check_")
    stats = {}  # wersja -> [uruchomienia, błędy, max |ΔH|]
    failures = []
    for fname in FILES:
        path = os.path.join(a.data, fname)
        for w, s in WINDOWS:
            ref = os.path.join(work, "ref")
            shutil.rmtree(ref, ignore_errors=True)
            common = ["--input", path, "--window", str(w), "--step", str(s)]
            code, err = run([BIN["seq"]] + common, ref)
            if code != 0:
                sys.exit(f"entropy_seq nie działa dla {fname}: {err}")
            exp = expected(fname, w, read_csv(os.path.join(ref, "entropia.csv")))
            failures += [f"seq {fname} W={w} S={s}: {e}" for e in exp]
            for name, desc, cmd, _ in variants(present, mpirun):
                out = os.path.join(work, "run")
                shutil.rmtree(out, ignore_errors=True)
                code, err = run(cmd + common, out)
                st = stats.setdefault(name, [0, 0, 0.0])
                st[0] += 1
                errs = [f"kod wyjścia {code}: {err}"] if code != 0 else []
                if not errs:
                    errs, dh = compare(ref, out)
                    errs += expected(fname, w, read_csv(os.path.join(out, "entropia.csv")))
                    st[2] = max(st[2], dh)
                if errs:
                    st[1] += 1
                    failures += [f"{name} {desc} {fname} W={w} S={s}: {e}" for e in errs]
        print(f"  {fname}: gotowe")

    failures += exit_codes(present, mpirun, a.data)
    shutil.rmtree(work, ignore_errors=True)

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "podsumowanie.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["wersja", "uruchomienia", "bledy", "max_roznica_H"])
        for name, (n, bad, dh) in stats.items():
            wr.writerow([name, n, bad, f"{dh:.3e}"])
    with open(os.path.join(a.out, "bledy.txt"), "w") as f:
        f.write("\n".join(failures) + ("\n" if failures else ""))

    print(f"\n{'wersja':8}{'uruchomienia':>14}{'błędy':>8}{'max |ΔH|':>12}")
    for name, (n, bad, dh) in stats.items():
        print(f"{name:8}{n:>14}{bad:>8}{dh:>12.3e}")
    if failures:
        print(f"\n{len(failures)} błędów, pierwsze:")
        print("\n".join(failures[:20]))
        sys.exit(1)
    print("\nWszystkie testy przeszły.")


if __name__ == "__main__":
    main()
