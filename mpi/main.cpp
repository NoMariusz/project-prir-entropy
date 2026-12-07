// entropy_mpi: wersja MPI. Okna dzielone na ciągłe zakresy, po jednym na proces.
// przykład uruchomienia:
// mpirun -np 4 ./entropy_mpi --input ../data/segmenty.bin --out ./results
// mpirun -np 4 ./entropy_mpi --input ../data/segmenty.bin --dist send
// mpirun -np 4 ./entropy_mpi --input ../data/segmenty.bin --step 1024 --mode incremental
//
// Dodatkowy parametr:
//   --dist read  – każdy proces sam czyta swój fragment pliku (MPI-IO, domyślnie)
//   --dist send  – proces 0 czyta cały plik i wysyła procesom ich fragmenty
//
// Proces r liczy pełne okna [first_r, end_r), gdzie first_r = F·r/P, end_r = F·(r+1)/P.
// Potrzebuje bajtów [first_r·S, (end_r − 1)·S + W), czyli swoich okien razem z zakładką
// W − S bajtów wspólną z sąsiadem. Okno niepełne liczy ostatni proces, więc jego
// fragment sięga do końca pliku. Każde okno liczy dokładnie jeden proces, a wynik
// trafia pod globalny numer okna k w procesie 0 (MPI_Gatherv).

#include <algorithm>
#include <climits>

#include <mpi.h>

#include "entropy_common.hpp"

static const uint64_t MAX_CHUNK = 1ull << 30;  // liczniki MPI są typu int: przesyłamy po 1 GiB

struct Range {
    uint64_t first, end;  // pełne okna [first, end)
    uint64_t lo, hi;      // potrzebne bajty [lo, hi)
    bool partial;         // czy proces liczy też okno niepełne
};

static Range range_of(int rank, int procs, uint64_t file_size, uint64_t full_windows,
                      bool partial, const Params& p) {
    Range r;
    r.first = full_windows * rank / procs;
    r.end = full_windows * (rank + 1) / procs;
    r.lo = r.first * p.step;
    r.hi = r.end > r.first ? (r.end - 1) * p.step + p.window : r.lo;
    r.partial = partial && rank == procs - 1;
    if (r.partial) r.hi = file_size;
    return r;
}

static void abort_all(int code, const std::string& msg) {
    std::fprintf(stderr, "%s\n", msg.c_str());
    MPI_Abort(MPI_COMM_WORLD, code);
    std::exit(code);
}

// Odczyt bajtów [lo, hi) pliku przez MPI-IO.
static void read_part(MPI_File fh, uint64_t lo, uint64_t hi, uint8_t* buf) {
    for (uint64_t off = lo; off < hi; off += MAX_CHUNK) {
        int n = (int)std::min(MAX_CHUNK, hi - off);
        MPI_Status st;
        if (MPI_File_read_at(fh, (MPI_Offset)off, buf + (off - lo), n, MPI_BYTE, &st) != MPI_SUCCESS)
            abort_all(2, "Błąd odczytu pliku");
        int got = 0;
        MPI_Get_count(&st, MPI_BYTE, &got);
        if (got != n) abort_all(2, "Błąd odczytu pliku");
    }
}

static void send_bytes(const uint8_t* buf, uint64_t len, int dest) {
    for (uint64_t off = 0; off < len; off += MAX_CHUNK)
        MPI_Send(buf + off, (int)std::min(MAX_CHUNK, len - off), MPI_BYTE, dest, 0, MPI_COMM_WORLD);
}

static void recv_bytes(uint8_t* buf, uint64_t len) {
    for (uint64_t off = 0; off < len; off += MAX_CHUNK)
        MPI_Recv(buf + off, (int)std::min(MAX_CHUNK, len - off), MPI_BYTE, 0, 0, MPI_COMM_WORLD,
                 MPI_STATUS_IGNORE);
}

// Czas etapu mierzymy na procesie 0 od bariery do bariery, więc obejmuje najwolniejszy proces.
static double sync_time() {
    MPI_Barrier(MPI_COMM_WORLD);
    return MPI_Wtime();
}

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);
    int rank = 0, procs = 1;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &procs);

    // Wszystkie procesy sprawdzają te same parametry, więc przy błędzie kończą się razem.
    Params p = parse_args(argc, argv, {"--dist"});
    bool send_mode = false;
    if (p.extra.count("--dist")) {
        const std::string& d = p.extra["--dist"];
        if (d != "read" && d != "send") fail(1, "--dist musi być read albo send");
        send_mode = (d == "send");
    }

    double t0 = sync_time();

    // --- odczyt i rozesłanie ---------------------------------------------------------------
    uint64_t file_size = 0;
    std::vector<uint8_t> whole;  // cały plik, tylko w procesie 0 w trybie send
    MPI_File fh = MPI_FILE_NULL;
    if (send_mode) {
        int ok = 1;
        if (rank == 0) {
            std::ifstream f(p.input, std::ios::binary | std::ios::ate);
            std::streamoff size = f ? (std::streamoff)f.tellg() : -1;
            if (size < 0) ok = 0;
            else {
                f.seekg(0);
                whole.resize((size_t)size);
                if (size > 0 && !f.read((char*)whole.data(), size)) ok = 0;
            }
            file_size = whole.size();
        }
        MPI_Bcast(&ok, 1, MPI_INT, 0, MPI_COMM_WORLD);
        if (!ok) {
            if (rank == 0) std::fprintf(stderr, "Nie można odczytać pliku: %s\n", p.input.c_str());
            MPI_Finalize();
            return 2;
        }
        MPI_Bcast(&file_size, 1, MPI_UINT64_T, 0, MPI_COMM_WORLD);
    } else {
        int err = MPI_File_open(MPI_COMM_WORLD, p.input.c_str(), MPI_MODE_RDONLY, MPI_INFO_NULL, &fh);
        if (err != MPI_SUCCESS) {
            if (rank == 0) std::fprintf(stderr, "Nie można otworzyć pliku: %s\n", p.input.c_str());
            MPI_Finalize();
            return 2;
        }
        MPI_Offset size = 0;
        MPI_File_get_size(fh, &size);
        file_size = (uint64_t)size;
    }

    uint64_t full_windows = full_count(file_size, p.window, p.step);  // F
    bool partial = has_partial(file_size, p.window, p.step, full_windows);
    Range my = range_of(rank, procs, file_size, full_windows, partial, p);
    std::vector<uint8_t> local(my.hi - my.lo);

    if (!send_mode) {
        read_part(fh, my.lo, my.hi, local.data());
        MPI_File_close(&fh);
    }
    double t1 = sync_time();

    if (send_mode) {
        // Fragmenty sąsiednich procesów nakładają się (zakładka W − S), a MPI_Scatterv
        // nie pozwala czytać tego samego bajtu bufora dwa razy, więc wysyłamy punkt-punkt.
        if (rank == 0) {
            for (int r = 1; r < procs; r++) {
                Range o = range_of(r, procs, file_size, full_windows, partial, p);
                send_bytes(whole.data() + o.lo, o.hi - o.lo, r);
            }
            std::copy(whole.begin() + my.lo, whole.begin() + my.hi, local.begin());
            std::vector<uint8_t>().swap(whole);
        } else {
            recv_bytes(local.data(), local.size());
        }
    }
    double t2 = sync_time();

    // --- obliczenia ------------------------------------------------------------------------
    // W lokalnym buforze okno k zaczyna się w bajcie (k − first)·S.
    uint64_t my_full = my.end - my.first;
    std::vector<double> mine(my_full + (my.partial ? 1 : 0));
    compute_range(local.data(), 0, my_full, p.window, p.step, p.incremental, mine.data());
    if (my.partial) {
        uint64_t begin = full_windows * p.step;
        mine[my_full] = entropy_of(local.data(), begin - my.lo, file_size - begin);
    }
    double t3 = sync_time();

    // --- zebranie --------------------------------------------------------------------------
    uint64_t total = full_windows + (partial ? 1 : 0);
    if (total > (uint64_t)INT_MAX) abort_all(1, "Za dużo okien dla MPI_Gatherv");
    std::vector<int> counts(procs), displs(procs);
    for (int r = 0; r < procs; r++) {
        Range o = range_of(r, procs, file_size, full_windows, partial, p);
        counts[r] = (int)(o.end - o.first + (o.partial ? 1 : 0));
        displs[r] = (int)o.first;
    }
    std::vector<double> entropies(rank == 0 ? total : 0);
    MPI_Gatherv(mine.data(), (int)mine.size(), MPI_DOUBLE, entropies.data(), counts.data(),
                displs.data(), MPI_DOUBLE, 0, MPI_COMM_WORLD);
    double t4 = sync_time();

    // --- wykrywanie zmian i zapis (tylko proces 0) -----------------------------------------
    if (rank == 0) {
        std::vector<Change> changes = detect_changes(entropies, full_windows, p.step, p.threshold);
        double t5 = MPI_Wtime();
        write_results(p, file_size, full_windows, entropies, changes);
        double t6 = MPI_Wtime();
        write_times(p, {{"odczyt", t1 - t0},
                        {"rozeslanie", t2 - t1},
                        {"obliczenia", t3 - t2},
                        {"zebranie", t4 - t3},
                        {"wykrywanie_zmian", t5 - t4},
                        {"zapis", t6 - t5},
                        {"calosc", t6 - t0}});
    }

    MPI_Finalize();
    return 0;
}
