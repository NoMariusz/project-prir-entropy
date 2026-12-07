CXX      = mpicxx
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra -DOMPI_SKIP_MPICXX -I../common

entropy_mpi: main.cpp ../common/entropy_common.hpp
	$(CXX) $(CXXFLAGS) -o $@ main.cpp

clean:
	rm -f entropy_mpi

.PHONY: clean
