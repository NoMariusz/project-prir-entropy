// entropy_gpu: wersja CUDA.
// przykład uruchomienia:
// ./entropy_gpu --input ../data/segmenty.bin --out ./results
// ./entropy_gpu --input ../data/segmenty.bin --block 128
// ./entropy_gpu --input ../data/segmenty.bin --step 1024 --mode incremental
//
// Dodatkowy parametr: --block N – liczba wątków w bloku (potęga 2, 32…1024, domyślnie 256).
//
// Plik trafia na GPU raz (cudaMemcpy z pamięci przypiętej), a z powrotem wraca tylko
// tablica entropii. Tryb full: jeden blok liczy jedno okno naraz (pętla po oknach z krokiem
// gridDim.x). Histogram 256 liczników leży w pamięci współdzielonej i jest zliczany
// operacjami atomowymi; entropia w double powstaje redukcją drzewiastą w bloku.
// Tryb incremental: każdy blok dostaje ciągły zakres okien; pierwsze liczy od zera,
// kolejne przez odjęcie S bajtów, które wypadły, i dodanie S bajtów, które weszły.

#include <chrono>
#include <climits>

#include <cuda_runtime.h>

#include "entropy_common.hpp"

using Clock = std::chrono::steady_clock;

static double seconds(Clock::time_point a, Clock::time_point b) {
    return std::chrono::duration<double>(b - a).count();
}

static void check(cudaError_t err, const char* what) {
    if (err != cudaSuccess) fail(2, std::string(what) + ": " + cudaGetErrorString(err));
}

// Entropia z histogramu w pamięci współdzielonej. Każdy wątek liczy składniki dla
// koszyków tid, tid + blockDim, …, potem redukcja w bloku. Wynik dostają wszystkie wątki.
// blockDim.x musi być potęgą 2. Na końcu bariera, więc histogram można od razu zmieniać.
__device__ double block_entropy(const unsigned int* hist, uint32_t len, double* red) {
    double h = 0.0;
    for (int i = threadIdx.x; i < 256; i += blockDim.x) {
        if (hist[i] == 0) continue;
        double p = (double)hist[i] / len;
        h -= p * log2(p);
    }
    red[threadIdx.x] = h;
    __syncthreads();
    for (int s = blockDim.x / 2; s > 0; s >>= 1) {
        if (threadIdx.x < s) red[threadIdx.x] += red[threadIdx.x + s];
        __syncthreads();
    }
    h = red[0];
    __syncthreads();
    return h;
}

// Okna k = 0 … count − 1 zaczynają się w bajcie base + k·step i mają długość len.
// Wynik okna k trafia do out[k].
__global__ void full_kernel(const uint8_t* data, uint64_t base, uint64_t count, uint64_t step,
                            uint32_t len, double* out) {
    __shared__ unsigned int hist[256];
    extern __shared__ double red[];
    for (uint64_t k = blockIdx.x; k < count; k += gridDim.x) {
        for (int i = threadIdx.x; i < 256; i += blockDim.x) hist[i] = 0;
        __syncthreads();
        const uint8_t* w = data + base + k * step;
        for (uint32_t i = threadIdx.x; i < len; i += blockDim.x) atomicAdd(&hist[w[i]], 1u);
        __syncthreads();
        double h = block_entropy(hist, len, red);
        if (threadIdx.x == 0) out[k] = h;
    }
}

// Blok b liczy pełne okna [F·b/B, F·(b+1)/B), gdzie B = gridDim.x.
__global__ void incremental_kernel(const uint8_t* data, uint64_t full_windows, uint64_t step,
                                   uint32_t window, double* out) {
    __shared__ unsigned int hist[256];
    extern __shared__ double red[];
    uint64_t first = full_windows * blockIdx.x / gridDim.x;
    uint64_t end = full_windows * (blockIdx.x + 1) / gridDim.x;
    if (first >= end) return;  // cały blok kończy razem

    for (int i = threadIdx.x; i < 256; i += blockDim.x) hist[i] = 0;
    __syncthreads();
    const uint8_t* w = data + first * step;
    for (uint32_t i = threadIdx.x; i < window; i += blockDim.x) atomicAdd(&hist[w[i]], 1u);
    __syncthreads();
    double h = block_entropy(hist, window, red);
    if (threadIdx.x == 0) out[first] = h;

    for (uint64_t k = first + 1; k < end; k++) {
        const uint8_t* gone = data + (k - 1) * step;  // [prev, prev + S) wypadają
        const uint8_t* came = gone + window;          // [prev + W, prev + W + S) wchodzą
        for (uint64_t i = threadIdx.x; i < step; i += blockDim.x) {
            atomicSub(&hist[gone[i]], 1u);
            atomicAdd(&hist[came[i]], 1u);
        }
        __syncthreads();
        h = block_entropy(hist, window, red);
        if (threadIdx.x == 0) out[k] = h;
    }
}

int main(int argc, char** argv) {
    Params p = parse_args(argc, argv, {"--block"});
    uint64_t block = 256;
    if (p.extra.count("--block")) block = parse_uint(p.extra["--block"], "--block");
    if (block < 32 || block > 1024 || (block & (block - 1)))
        fail(1, "--block musi być potęgą 2 z zakresu 32…1024");
    if (p.window > UINT_MAX) fail(1, "--window musi być < 2^32 (liczniki histogramu na GPU)");

    // Utworzenie kontekstu CUDA przed pomiarem: to jednorazowy koszt startu programu,
    // nie przetwarzania pliku.
    check(cudaFree(0), "Inicjalizacja GPU");
    size_t smem = block * sizeof(double);

    auto t0 = Clock::now();
    // Odczyt do pamięci przypiętej (pinned), żeby kopiowanie na GPU szło z pełną prędkością.
    std::ifstream f(p.input, std::ios::binary | std::ios::ate);
    if (!f) fail(2, "Nie można otworzyć pliku: " + p.input);
    uint64_t file_size = (uint64_t)f.tellg();  // N
    f.seekg(0);
    uint8_t* host = nullptr;
    if (file_size > 0) {
        check(cudaMallocHost(&host, file_size), "cudaMallocHost");
        if (!f.read((char*)host, (std::streamsize)file_size)) fail(2, "Błąd odczytu pliku: " + p.input);
    }
    auto t1 = Clock::now();

    uint64_t full_windows = full_count(file_size, p.window, p.step);  // F
    bool partial = has_partial(file_size, p.window, p.step, full_windows);
    uint64_t total = full_windows + (partial ? 1 : 0);
    std::vector<double> entropies(total);
    float ms_h2d = 0, ms_kernel = 0, ms_d2h = 0;

    if (file_size > 0) {
        uint8_t* d_data = nullptr;
        double* d_out = nullptr;
        check(cudaMalloc(&d_data, file_size), "cudaMalloc (plik)");
        check(cudaMalloc(&d_out, total * sizeof(double)), "cudaMalloc (entropie)");
        cudaEvent_t e[4];
        for (auto& ev : e) check(cudaEventCreate(&ev), "cudaEventCreate");

        cudaEventRecord(e[0]);
        check(cudaMemcpy(d_data, host, file_size, cudaMemcpyHostToDevice), "Kopiowanie na GPU");
        cudaEventRecord(e[1]);

        if (full_windows > 0) {
            if (!p.incremental) {
                unsigned grid = (unsigned)std::min<uint64_t>(full_windows, INT_MAX);
                full_kernel<<<grid, block, smem>>>(d_data, 0, full_windows, p.step,
                                                   (uint32_t)p.window, d_out);
            } else {
                // Tyle bloków, ile GPU uruchomi naraz: więcej zakresów oznacza więcej okien
                // liczonych od zera, mniej – niewykorzystane multiprocesory.
                int dev = 0, sms = 0, per_sm = 0;
                cudaGetDevice(&dev);
                cudaDeviceGetAttribute(&sms, cudaDevAttrMultiProcessorCount, dev);
                cudaOccupancyMaxActiveBlocksPerMultiprocessor(&per_sm, incremental_kernel,
                                                              (int)block, smem);
                uint64_t blocks = std::min<uint64_t>(full_windows, (uint64_t)sms * std::max(per_sm, 1));
                incremental_kernel<<<(unsigned)blocks, block, smem>>>(d_data, full_windows, p.step,
                                                                      (uint32_t)p.window, d_out);
            }
            check(cudaGetLastError(), "Uruchomienie kernela");
        }
        if (partial) {
            uint64_t begin = full_windows * p.step;
            full_kernel<<<1, block, smem>>>(d_data, begin, 1, 0, (uint32_t)(file_size - begin),
                                            d_out + full_windows);
            check(cudaGetLastError(), "Uruchomienie kernela (okno niepełne)");
        }
        cudaEventRecord(e[2]);
        check(cudaMemcpy(entropies.data(), d_out, total * sizeof(double), cudaMemcpyDeviceToHost),
              "Kopiowanie z GPU");
        cudaEventRecord(e[3]);
        check(cudaEventSynchronize(e[3]), "Synchronizacja GPU");

        cudaEventElapsedTime(&ms_h2d, e[0], e[1]);
        cudaEventElapsedTime(&ms_kernel, e[1], e[2]);
        cudaEventElapsedTime(&ms_d2h, e[2], e[3]);
        for (auto& ev : e) cudaEventDestroy(ev);
        cudaFree(d_data);
        cudaFree(d_out);
        cudaFreeHost(host);
    }
    auto t2 = Clock::now();

    std::vector<Change> changes = detect_changes(entropies, full_windows, p.step, p.threshold);
    auto t3 = Clock::now();

    write_results(p, file_size, full_windows, entropies, changes);
    auto t4 = Clock::now();

    write_times(p, {{"odczyt", seconds(t0, t1)},
                    {"transfer_na_gpu", ms_h2d / 1000.0},
                    {"obliczenia", ms_kernel / 1000.0},
                    {"transfer_z_gpu", ms_d2h / 1000.0},
                    {"wykrywanie_zmian", seconds(t2, t3)},
                    {"zapis", seconds(t3, t4)},
                    {"calosc", seconds(t0, t4)}});
    return 0;
}
