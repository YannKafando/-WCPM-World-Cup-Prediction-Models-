#include <pybind11/pybind11.h>

namespace py = pybind11;

void init_monte_carlo(py::module_&);

PYBIND11_MODULE(football_cpp, m) {
    init_monte_carlo(m);
}
