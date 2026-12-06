#!/usr/bin/env python3
"""Wykresy i tabele do sprawozdania z surowych wyników tools/bench.py.

Użycie:
  python3 tools/plots.py [--results results]

Wejście:  results/pomiary.csv, results/dokladnosc/*, results/segmenty_granice.csv
Wyjście:  results/wykresy/*.png oraz tabele CSV w results/tabele/:
  mediany.csv      – mediana, min i max każdego etapu każdej konfiguracji
  skalowanie.csv   – czas, przyspieszenie S(p) i efektywność E(p) OpenMP i MPI
  gpu.csv          – czasy etapów GPU i przepustowość GB/s
  przyrostowy.csv  – tryb full a incremental dla różnych kroków
  zestawienie.csv  – najlepszy wynik każdej wersji dla największego pliku
  dokladnosc.csv   – odległość wykrytych zmian od prawdziwych granic segmenty.bin

Wymaga matplotlib (Ubuntu: sudo apt install python3-matplotlib).
"""
import argparse
import csv
import os
import statistics
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Paleta kategorialna (kolejność stała, kolor przypisany do wersji, nie do pozycji).
COLORS = {"omp": "#257de0", "mpi read": "#f47230", "mpi send": "#00b894", "gpu": "#f2a600",
          "seq": "#666666"}
LABELS = {"seq": "sekwencyjna", "omp": "OpenMP", "mpi read": "MPI (każdy czyta sam)",
          "mpi send": "MPI (proces 0 rozsyła)", "gpu": "CUDA"}
CONTENT_COLORS = {"losowy": "#257de0", "stale": "#f47230", "wzorzec16": "#00b894"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e5e5e5"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "font.size": 9,
    "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "axes.titlesize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "lines.linewidth": 2, "lines.markersize": 6,
    "legend.frameon": False,
})

GIB = 1024 ** 3


def size_label(n):
    for u, v in (("GiB", 1024 ** 3), ("MiB", 1024 ** 2), ("KiB", 1024)):
        if n >= v and n % v == 0:
            return f"{n // v} {u}"
    return f"{n} B"


def load(path):
    """{(eksperyment, wersja, plik, rozmiar, W, S, tryb, wątki, procesy, dist, blok): {etap: [czasy]}}"""
    data = defaultdict(lambda: defaultdict(list))
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            key = (r["eksperyment"], r["wersja"], r["plik"], int(r["rozmiar_B"]), int(r["okno"]),
                   int(r["krok"]), r["tryb"], r["watki"], r["procesy"], r["dist"], r["blok"])
            data[key][r["etap"]].append(float(r["czas_s"]))
    return data


def med(v):
    return statistics.median(v) if v else float("nan")


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def series_name(version, dist):
    return f"mpi {dist}" if version == "mpi" else version



# --- tabela wszystkich median ------------------------------------------------------------

def table_medians(data, out):
    rows = []
    for key, stages in sorted(data.items()):
        for stage, vals in stages.items():
            rows.append(list(key) + [stage, len(vals), f"{med(vals):.6f}", f"{min(vals):.6f}",
                                     f"{max(vals):.6f}"])
    write_csv(os.path.join(out, "mediany.csv"),
              ["eksperyment", "wersja", "plik", "rozmiar_B", "okno", "krok", "tryb", "watki",
               "procesy", "dist", "blok", "etap", "pomiarow", "mediana_s", "min_s", "max_s"], rows)


# --- skalowanie OpenMP i MPI -------------------------------------------------------------

def scaling(data, out, figs):
    by = defaultdict(dict)  # (rozmiar, seria) -> {p: etapy}
    seq = {}
    for k, st in data.items():
        exp, ver, _, size, *_rest = k
        if exp != "skalowanie":
            continue
        threads, procs, dist = k[7], k[8], k[9]
        if ver == "seq":
            seq[size] = st
        elif ver in ("omp", "mpi"):
            p = int(threads or procs)
            by[(size, series_name(ver, dist))][p] = st
    if not by:
        return
    sizes = sorted({s for s, _ in by})
    rows = []
    for (size, name), pts in sorted(by.items()):
        for p, st in sorted(pts.items()):
            for stage in ("obliczenia", "calosc"):
                t1, tp = med(pts.get(1, {}).get(stage, [])), med(st[stage])
                sp = t1 / tp
                rows.append([size, name, p, stage, f"{tp:.6f}", f"{min(st[stage]):.6f}",
                             f"{max(st[stage]):.6f}", f"{sp:.3f}", f"{sp / p:.3f}",
                             f"{med(seq[size][stage]):.6f}" if size in seq else ""])
            if name.startswith("mpi"):
                comm = med(st.get("rozeslanie", [0])) + med(st.get("zebranie", [0]))
                rows.append([size, name, p, "komunikacja", f"{comm:.6f}", "", "", "", "",
                             f"{comm / med(st['calosc']):.3f}"])
    write_csv(os.path.join(out, "skalowanie.csv"),
              ["rozmiar_B", "wersja", "p", "etap", "mediana_s", "min_s", "max_s", "S(p)", "E(p)",
               "seq_mediana_s_lub_udzial_komunikacji"], rows)

    for metric in ("czas", "przyspieszenie", "efektywnosc"):
        fig, axes = plt.subplots(2, len(sizes), figsize=(3.6 * len(sizes), 6), squeeze=False)
        for col, size in enumerate(sizes):
            for row, stage in enumerate(("obliczenia", "calosc")):
                ax = axes[row][col]
                pmax = 1
                top_med = top_max = 0.0
                for name in ("omp", "mpi read", "mpi send"):
                    pts = by.get((size, name))
                    if not pts or 1 not in pts:
                        continue
                    ps = sorted(pts)
                    pmax = max(pmax, ps[-1])
                    t1 = med(pts[1][stage])
                    if metric == "czas":
                        ys = [med(pts[p][stage]) for p in ps]
                        top_med = max(top_med, max(ys), med(seq[size][stage]) if size in seq else 0)
                        top_max = max(top_max, max(max(pts[p][stage]) for p in ps))
                        lo = [y - min(pts[p][stage]) for p, y in zip(ps, ys)]
                        hi = [max(pts[p][stage]) - y for p, y in zip(ps, ys)]
                        ax.errorbar(ps, ys, yerr=[lo, hi], color=COLORS[name], marker="o",
                                    capsize=2, elinewidth=1, label=LABELS[name])
                    else:
                        ys = [t1 / med(pts[p][stage]) for p in ps]
                        if metric == "efektywnosc":
                            ys = [y / p for y, p in zip(ys, ps)]
                        ax.plot(ps, ys, color=COLORS[name], marker="o", label=LABELS[name])
                if metric == "czas" and size in seq:
                    ax.axhline(med(seq[size][stage]), color=COLORS["seq"], ls="--", lw=1,
                               label=LABELS["seq"])
                if metric == "przyspieszenie":
                    ax.plot([1, pmax], [1, pmax], color=TEXT2, ls=":", lw=1, label="idealne")
                if metric == "efektywnosc":
                    ax.axhline(1, color=TEXT2, ls=":", lw=1, label="idealna")
                    ax.set_ylim(0, 1.15)
                ax.set_xscale("log", base=2)
                ax.set_xticks(sorted({p for n in ("omp", "mpi read", "mpi send")
                                      for p in by.get((size, n), {})}))
                ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
                ax.set_title(f"{size_label(size)} – {'obliczenia' if stage == 'obliczenia' else 'całość'}")
                ax.set_xlabel("liczba wątków / procesów p")
                ax.set_ylabel({"czas": "czas [s] (mediana, min–max)", "przyspieszenie": "S(p) = T(1)/T(p)",
                               "efektywnosc": "E(p) = S(p)/p"}[metric])
                if metric == "czas":
                    # Pojedyncze pomiary odstające (np. wyrzucenie pliku z pamięci podręcznej)
                    # rozciągałyby oś; przycinamy ją, a pełne min–max zostaje w skalowanie.csv.
                    if top_max > 2 * top_med:
                        ax.set_ylim(0, 1.5 * top_med)
                        ax.set_title(ax.get_title() + " (wąsy przycięte)")
                    else:
                        ax.set_ylim(bottom=0)
        handles, labels = axes[0][0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper center", ncol=len(labels), bbox_to_anchor=(0.5, 1.03))
        fig.tight_layout()
        fig.savefig(os.path.join(figs, f"skalowanie_{metric}.png"))
        plt.close(fig)


# --- GPU --------------------------------------------------------------------------------

def gpu(data, out, figs):
    runs = {}  # (zawartość, rozmiar, blok) -> etapy
    for k, st in data.items():
        if k[0] == "gpu":
            content = k[2].split("_")[0]
            runs[(content, k[3], int(k[10]))] = st
    if not runs:
        return
    rows = []
    for (content, size, blk), st in sorted(runs.items()):
        gbs = size / GIB / med(st["obliczenia"])
        gbs_all = size / GIB / med(st["calosc"])
        rows.append([content, size, blk] + [f"{med(st[s]):.6f}" for s in
                    ("odczyt", "transfer_na_gpu", "obliczenia", "transfer_z_gpu", "calosc")]
                    + [f"{gbs:.2f}", f"{gbs_all:.2f}",
                       f"{size / GIB / med(st['transfer_na_gpu']):.2f}"])
    write_csv(os.path.join(out, "gpu.csv"),
              ["zawartosc", "rozmiar_B", "blok", "odczyt_s", "transfer_na_gpu_s", "obliczenia_s",
               "transfer_z_gpu_s", "calosc_s", "GiB/s_obliczenia", "GiB/s_calosc", "GiB/s_transfer_na_gpu"],
              rows)

    sizes = sorted({s for _, s, _ in runs})
    blocks = sorted({b for _, _, b in runs})
    contents = [c for c in ("losowy", "wzorzec16", "stale") if any(r[0] == c for r in runs)]

    # Przepustowość obliczeń w funkcji rozmiaru bloku, osobno dla każdego rozmiaru pliku.
    fig, axes = plt.subplots(1, len(sizes), figsize=(3.6 * len(sizes), 3.2), squeeze=False)
    for ax, size in zip(axes[0], sizes):
        for c in contents:
            bs = [b for b in blocks if (c, size, b) in runs]
            ys = [size / GIB / med(runs[(c, size, b)]["obliczenia"]) for b in bs]
            ax.plot(bs, ys, color=CONTENT_COLORS[c], marker="o", label=f"{c}.bin")
        ax.set_xscale("log", base=2)
        ax.set_xticks(blocks)
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_ylim(bottom=0)
        ax.set_title(size_label(size))
        ax.set_xlabel("rozmiar bloku (wątki)")
        ax.set_ylabel("przepustowość obliczeń [GiB/s]")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(labels), bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "gpu_przepustowosc.png"))
    plt.close(fig)

    # Podział czasu całości na etapy (plik losowy, blok 256).
    stages = [("odczyt", "odczyt z dysku", "#666666"), ("transfer_na_gpu", "transfer na GPU", "#257de0"),
              ("obliczenia", "obliczenia (kernel)", "#f47230"), ("transfer_z_gpu", "transfer z GPU", "#00b894")]
    blk = 256 if 256 in blocks else blocks[0]
    present = [s for s in sizes if ("losowy", s, blk) in runs]
    if present:
        fig, ax = plt.subplots(figsize=(6.5, 0.6 + 0.55 * len(present)))
        for i, size in enumerate(present):
            st = runs[("losowy", size, blk)]
            left = 0.0
            for key, lab, col in stages:
                v = med(st[key])
                ax.barh(i, v, left=left, color=col, height=0.6, edgecolor="white", linewidth=2,
                        label=lab if i == 0 else None)
                left += v
            other = med(st["calosc"]) - left
            ax.barh(i, max(other, 0), left=left, color="#cccccc", height=0.6, edgecolor="white",
                    linewidth=2, label="pozostałe (alokacja, zapis)" if i == 0 else None)
        ax.set_yticks(range(len(present)), [size_label(s) for s in present])
        ax.set_xlabel(f"czas [s] (mediana; plik losowy, blok {blk})")
        ax.grid(axis="y", visible=False)
        ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.35 + 0.05 * (3 - len(present))))
        fig.savefig(os.path.join(figs, "gpu_etapy.png"))
        plt.close(fig)


# --- tryb przyrostowy -------------------------------------------------------------------

def incremental(data, out, figs):
    by = defaultdict(dict)  # seria -> {(krok, tryb): etapy}
    for k, st in data.items():
        if k[0] == "przyrostowy":
            by[series_name(k[1], k[9])][(k[5], k[6])] = st
    if not by:
        return
    rows = []
    for name, pts in sorted(by.items()):
        for (step, mode), st in sorted(pts.items()):
            full = pts.get((step, "full"))
            gain = med(full["obliczenia"]) / med(st["obliczenia"]) if full else float("nan")
            rows.append([name, step, mode, f"{med(st['obliczenia']):.6f}", f"{med(st['calosc']):.6f}",
                         f"{gain:.3f}"])
    write_csv(os.path.join(out, "przyrostowy.csv"),
              ["wersja", "krok", "tryb", "obliczenia_s", "calosc_s", "zysk_wzgledem_full"], rows)

    names = [n for n in ("seq", "omp", "mpi read", "gpu") if n in by]
    fig, axes = plt.subplots(1, len(names), figsize=(3.3 * len(names), 3.2), squeeze=False)
    for ax, name in zip(axes[0], names):
        pts = by[name]
        for mode, col, ls in (("full", "#257de0", "-"), ("incremental", "#f47230", "--")):
            steps = sorted(s for s, m in pts if m == mode)
            ys = [med(pts[(s, mode)]["obliczenia"]) for s in steps]
            ax.plot(steps, ys, color=col, ls=ls, marker="o",
                    label="od zera (full)" if mode == "full" else "przyrostowo (incremental)")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        steps = sorted({s for s, _ in pts})
        ax.set_xticks(steps)
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.invert_xaxis()
        ax.set_title(LABELS[name])
        ax.set_xlabel("krok S [B] (okno W = 4096 B)")
        ax.set_ylabel("czas obliczeń [s]")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "przyrostowy.png"))
    plt.close(fig)


# --- zestawienie najlepszych wyników ----------------------------------------------------

def summary(data, out):
    cand = [(k, st) for k, st in data.items() if k[0] == "skalowanie" or (k[0] == "gpu" and k[2].startswith("losowy"))]
    if not cand:
        return
    size = max(k[3] for k, _ in cand)
    best = {}
    for k, st in cand:
        if k[3] != size:
            continue
        name = series_name(k[1], k[9])
        if name not in best or med(st["calosc"]) < med(best[name][1]["calosc"]):
            best[name] = (k, st)
    ref = best.get("seq")
    rows = []
    for name in ("seq", "omp", "mpi read", "mpi send", "gpu"):
        if name not in best:
            continue
        k, st = best[name]
        conf = {"seq": "1 wątek", "omp": f"wątki: {k[7]}", "mpi read": f"procesy: {k[8]}, węzły: 1",
                "mpi send": f"procesy: {k[8]}, węzły: 1", "gpu": f"blok {k[10]}"}[name]
        sp = [f"{med(ref[1][s]) / med(st[s]):.2f}" if ref else "" for s in ("obliczenia", "calosc")]
        rows.append([LABELS[name], conf, f"{med(st['obliczenia']):.4f}", f"{med(st['calosc']):.4f}",
                     f"{size / GIB / med(st['obliczenia']):.2f}", f"{size / GIB / med(st['calosc']):.2f}"] + sp)
    write_csv(os.path.join(out, "zestawienie.csv"),
              ["wersja", "konfiguracja", "obliczenia_s", "calosc_s", "GiB/s_obliczenia", "GiB/s_calosc",
               "przyspieszenie_obliczen_wzgl_seq", "przyspieszenie_calosci_wzgl_seq"], rows)


# --- dokładność lokalizacji granic -------------------------------------------------------

def accuracy(results, out, figs):
    base = os.path.join(results, "dokladnosc")
    gpath = os.path.join(results, "segmenty_granice.csv")
    if not os.path.isdir(base) or not os.path.exists(gpath):
        return
    with open(gpath) as f:
        bounds = [int(r["pozycja"]) for r in csv.DictReader(f)]
    rows = []
    for d in sorted(os.listdir(base)):
        w, s = (int(x[1:]) for x in d.split("_"))
        with open(os.path.join(base, d, "zmiany.csv")) as f:
            changes = [int(r["pozycja"]) for r in csv.DictReader(f)]
        found = []
        for b in bounds:
            near = [c for c in changes if abs(c - b) <= w]
            found.append(min((abs(c - b) for c in near), default=None))
        false = [c for c in changes if all(abs(c - b) > w for b in bounds)]
        dist = [x for x in found if x is not None]
        rows.append([w, s, len(changes), len(bounds) - len(dist), len(false),
                     max(dist) if dist else "", f"{statistics.mean(dist):.0f}" if dist else "",
                     " ".join("-" if x is None else str(x) for x in found)])
    write_csv(os.path.join(out, "dokladnosc.csv"),
              ["okno", "krok", "wykryte_zmiany", "granice_pominiete", "falszywe_zmiany",
               "max_odleglosc_B", "srednia_odleglosc_B", "odleglosc_dla_kazdej_granicy_B"], rows)

    # Wykres entropii segmenty.bin dla dwóch ustawień okna.
    sel = [d for d in ("W4096_S4096", "W1024_S256") if os.path.isdir(os.path.join(base, d))]
    if not sel:
        return
    fig, axes = plt.subplots(len(sel), 1, figsize=(7.5, 2.6 * len(sel)), squeeze=False, sharex=True)
    for ax, d in zip(axes[:, 0], sel):
        with open(os.path.join(base, d, "entropia.csv")) as f:
            ent = [r for r in csv.DictReader(f)]
        with open(os.path.join(base, d, "zmiany.csv")) as f:
            ch = [r for r in csv.DictReader(f)]
        xs = [int(r["poczatek"]) + int(r["dlugosc"]) / 2 for r in ent if r["niepelne"] == "0"]
        ys = [float(r["entropia"]) for r in ent if r["niepelne"] == "0"]
        ax.plot(xs, ys, color="#257de0", marker="o", ms=3, lw=1.5, label="entropia okna (środek okna)")
        for i, b in enumerate(bounds):
            ax.axvline(b, color=TEXT2, ls="--", lw=1, label="prawdziwa granica" if i == 0 else None)
        for i, c in enumerate(ch):
            ax.axvline(int(c["pozycja"]), color="#f47230", lw=2, alpha=0.8,
                       label="wykryta zmiana (próg 1,0)" if i == 0 else None)
        ax.set_ylim(-0.2, 8.4)
        ax.set_ylabel("H [bit/bajt]")
        w, s = d[1:].split("_S")
        ax.set_title(f"segmenty.bin, W = {w} B, S = {s} B")
    axes[-1, 0].set_xlabel("pozycja w pliku [B]")
    axes[0, 0].legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.35))
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "entropia_segmenty.png"))
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    a = ap.parse_args()
    figs = os.path.join(a.results, "wykresy")
    tabs = os.path.join(a.results, "tabele")
    os.makedirs(figs, exist_ok=True)
    os.makedirs(tabs, exist_ok=True)

    path = os.path.join(a.results, "pomiary.csv")
    if os.path.exists(path):
        data = load(path)
        table_medians(data, tabs)
        scaling(data, tabs, figs)
        gpu(data, tabs, figs)
        incremental(data, tabs, figs)
        summary(data, tabs)
    accuracy(a.results, tabs, figs)
    print(f"Wykresy: {figs}, tabele: {tabs}")


if __name__ == "__main__":
    main()
