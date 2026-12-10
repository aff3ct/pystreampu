# StreamPU

[![CI](https://github.com/aff3ct/pystreampu/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/aff3ct/pystreampu/actions/workflows/ci.yml?query=branch%3Adevelop)
[![wheels](https://github.com/aff3ct/pystreampu/actions/workflows/wheels.yml/badge.svg)](https://github.com/aff3ct/pystreampu/actions/workflows/wheels.yml)
[![PyPI](https://img.shields.io/pypi/v/streampu)](https://pypi.org/project/streampu/)
[![Python versions](https://img.shields.io/pypi/pyversions/streampu)](https://pypi.org/project/streampu/)
[![coverage](https://codecov.io/gh/aff3ct/pystreampu/branch/develop/graph/badge.svg)](https://codecov.io/gh/aff3ct/pystreampu)
[![documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://aff3ct.github.io/pystreampu/)
[![DOI](https://img.shields.io/badge/DOI-10.1002%2Fcpe.7820-blue)](https://doi.org/10.1002/cpe.7820)
[![code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Python bindings for [StreamPU](https://github.com/aff3ct/streampu), a C++ Domain
Specific Embedded Language (DSEL) for building high-throughput, low-latency
streaming applications on multicore CPUs (originally designed for
Software-Defined Radio within the [AFF3CT](https://aff3ct.github.io/) project).

With `streampu` you describe a data-flow graph of **tasks** exchanging data
through **sockets** directly from Python, and let the StreamPU runtime execute it,
sequentially or in parallel.

## Highlights

- **NumPy interoperability without copies**: sockets expose their buffers as NumPy
  arrays and can be built from NumPy arrays.
- **Data-flow graphs from plain Python**: modules, tasks and operators
  (`+`, `*`, comparisons, reductions…) are bound together as you call them.
- **Parallel execution**: replay a graph with a multithreaded `Sequence` or split it
  into a `Pipeline`.
- **Extensible**: write your own modules in Python (optionally accelerated with
  numba, free-threaded Python supported) or in C++ with pybind11.

## A simple `streampu` program

```python
import streampu as spu

x = spu.array([1, 2, 3], dtype=spu.uint8)
y = spu.array([4, 5, 6], dtype=spu.uint8)

z = x + y
print(z)
```

This should print `[[5 7 9]]` (sockets are 2D: one row per frame).

Calling a task (here the `+` operator) executes it **and** binds its sockets into a
graph that can be replayed later:

```python
src = spu.source_random(8, dtype=spu.int64)  # random bits
inc = spu.incrementer(8, dtype=spu.int64)

out = inc.increment(src.generate()[0])       # executed once, and bound

seq = spu.Sequence(out)                       # replay the whole graph
seq.exec_n_times(10)
print(out)
```

## Getting started

### Install from PyPI

```bash
pip install streampu
```

Pre-built packages (wheels) are available for Linux (x86_64 and aarch64) and macOS
(arm64 and x86_64), for Python 3.10 to 3.14 (including the free-threaded 3.14t). Windows
is not supported for now. On another platform, `pip` compiles `streampu` from its source
distribution, which needs a C++ compiler and CMake.

### Install from the sources

Clone the repository (with its submodules)

```bash
git clone --recursive https://github.com/aff3ct/pystreampu.git
```

then install the Python interface of `StreamPU` using `pip`

```bash
pip install ./pystreampu
```

If you want more information during compilation, use the `-v` option of the `pip`
command. The compilation may take a while; set `CMAKE_BUILD_PARALLEL_LEVEL` to use
several jobs, e.g. `export CMAKE_BUILD_PARALLEL_LEVEL=4`.

### Install with fine-tuning of C++ flags

To install `streampu` compiled with custom flags, use the following syntax:

```bash
pip install -v -Ccmake.define.YOUR_CMAKE_FLAG1=CONTENT1 -Ccmake.define.YOUR_CMAKE_FLAG2=CONTENT2 .
```

where you can replace `YOUR_CMAKE_FLAG1` and `YOUR_CMAKE_FLAG2` by the flags you want
and set `CONTENT1` and `CONTENT2` values.

### Install with Julia modules

The modules written in Julia (`spu.Stateless_Julia`, `spu.Stateful_Julia`) need
`streampu` compiled with Julia: the pre-built packages (wheels) of PyPI do not include
them. Build `streampu` from its sources instead, with Julia (>= 1.10.9) installed:

```bash
# Folder of the julia executable (with juliaup, `julia` in the PATH is a launcher)
export JULIA_BINDIR=$(julia --startup-file=no -e 'print(Sys.BINDIR)')

# From PyPI (source distribution), or from a clone: pip install ./pystreampu -C ...
pip install streampu --no-binary streampu -C cmake.define.SPU_LINK_JULIA=ON

# Check, from another folder than the repository: prints True
python -c "import streampu as spu; print(spu.julia.available())"
```

`streampu` is then linked to the `libjulia` of this installation of Julia: rebuild it
(add `--force-reinstall --no-cache-dir`) after each update of Julia. See the
[installation guide](https://aff3ct.github.io/pystreampu/install/#julia-modules) for
the details.

### Install for development

```bash
pip install -ve './pystreampu[dev,docs]'
```

This installs the linting, testing and documentation dependencies.

## Run tests

Testing the `streampu` package requires `pytest`. From the root of the repository, with
the package installed:

```bash
pytest tests
```

## Documentation

The documentation (tutorial, how-to guides, concepts and API reference) is available
at **<https://aff3ct.github.io/pystreampu/>**. Its sources are in `docs/`; to build it locally:

```bash
pip install './pystreampu[docs]'
mkdocs serve
```

## Contributing

The main repository is [github.com/aff3ct/pystreampu](https://github.com/aff3ct/pystreampu).
Issues and pull requests are welcome on GitHub; see `docs/dev_guidelines.md` for the coding
conventions.

## Citing

If you use StreamPU in your work, please cite (see also [`CITATION.bib`](CITATION.bib)):

```bibtex
@Article{Cassagne2023,
  author   = {A. Cassagne and R. Tajan and O. Aumage and D. Barthou and C. Leroux and C. J\'ego},
  journal  = {Wiley Concurrency and Computation: Practice and Experience (CCPE)},
  title    = {{StreamPU}: A {DSEL} for High Throughput and Low Latency Software-Defined Radio on Multicore {CPU}s},
  year     = {2023},
  month    = jul,
  number   = {23},
  pages    = {e7820},
  volume   = {35},
  doi      = {10.1002/cpe.7820},
}
```

## License

`streampu` is released under the [MIT License](LICENSE).
