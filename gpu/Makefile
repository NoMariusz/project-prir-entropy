NVCC      = nvcc
ARCH     ?= sm_61
# Bez --use_fast_math: log2 i dzielenie w pełnej precyzji double.
NVCCFLAGS = -std=c++17 -O2 -arch=$(ARCH) -I../common -Xcompiler -Wall,-Wextra

entropy_gpu: main.cu ../common/entropy_common.hpp
	$(NVCC) $(NVCCFLAGS) -o $@ main.cu

clean:
	rm -f entropy_gpu

.PHONY: clean
