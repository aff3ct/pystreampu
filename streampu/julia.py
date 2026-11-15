"""Julia runtime of the Julia modules (`spu.Stateless_Julia`, `spu.Stateful_Julia`).

The Julia modules need pyStreamPU compiled with Julia (Julia >= 1.10.9):

    pip install streampu --no-binary streampu -C cmake.define.SPU_LINK_JULIA=ON

`available()` tells whether the installed package has them. Julia is started
automatically when the first Julia module is created: `init()` is only needed to choose
the number of GC root slots. The code given to `eval` and `eval_file` is evaluated in the
`Main` module of Julia, where the codelets are looked up.

A codelet that allocates on the Julia heap eventually triggers the garbage collector of
Julia, and a collection stops every thread that runs Julia code. `check_allocs` tells
which codelets may allocate (it needs the AllocCheck.jl package of Julia) and `gc_stats`
counts what the collector really did.

Examples:
    >>> import streampu as spu
    >>> if spu.julia.available():
    ...     spu.julia.eval("double(x) = 2x")
"""

import os
from typing import NamedTuple, Union

from streampu import _ext

__all__ = [
    "available",
    "init",
    "is_init",
    "eval",
    "eval_file",
    "set_alloc_check",
    "check_allocs",
    "gc_stats",
    "GC_stats",
]

# Names of the classes of the Julia support, exported by the streampu package
_CLASSES = ("Julia", "Module_Julia", "Stateless_Julia", "Stateful_Julia")

_NOT_AVAILABLE = (
    "this pyStreamPU is not compiled with Julia. Build it from the sources with Julia "
    "(>= 1.10.9) installed:\n"
    "    pip install streampu --no-binary streampu -C cmake.define.SPU_LINK_JULIA=ON\n"
    "(from a clone of the repository: pip install . -C cmake.define.SPU_LINK_JULIA=ON)"
)


def available() -> bool:
    """Tell whether pyStreamPU is compiled with Julia.

    Returns:
        bool: True if the Julia modules can be used
    """
    return bool(getattr(_ext, "has_julia", False))


def _julia():
    if not available():
        raise ImportError(_NOT_AVAILABLE)
    from streampu._ext.jl import Julia

    return Julia


def init(n_proxies: int = 256) -> None:
    """Start the Julia runtime, if it is not started yet.

    Args:
        n_proxies (int): number of GC root slots per thread

    Raises:
        ImportError: if pyStreamPU is not compiled with Julia
    """
    _julia().init(n_proxies)


def is_init() -> bool:
    """Tell whether the Julia runtime is started.

    Returns:
        bool: False if it is not started, or if pyStreamPU is not compiled with Julia
    """
    return available() and _julia().is_init()


def eval(code: str) -> None:
    """Evaluate Julia code in the `Main` module (starts Julia if needed).

    Args:
        code (str): Julia code

    Raises:
        ImportError: if pyStreamPU is not compiled with Julia
        spu.exceptions.JuliaError: if the evaluation raises a Julia exception
    """
    _julia().eval(code)


def eval_file(path: Union[str, os.PathLike]) -> None:
    """Evaluate a Julia file in the `Main` module (starts Julia if needed).

    Args:
        path (str | os.PathLike): path of the `.jl` file

    Raises:
        ImportError: if pyStreamPU is not compiled with Julia
        spu.exceptions.JuliaError: if the evaluation raises a Julia exception
        spu.exceptions.RuntimeError: if the file cannot be read
    """
    _julia().eval_file(path)


def set_alloc_check(mode: str) -> None:
    """Select the Julia codelets that are checked for heap allocations when they are compiled.

    When the AllocCheck.jl package of Julia is installed, a codelet is analyzed when it is
    compiled (at its first execution), for the types of the sockets, states and constants it
    is bound with. If it may allocate, a warning that lists the sites (function, line) is
    printed on the standard error. The `SPU_JL_ALLOC_CHECK` environment variable sets the
    initial mode.

    Args:
        mode (str): "off" (no codelet), "safe" (codelets of the modules with
            `jl_safe=True`, default) or "all"

    Raises:
        ImportError: if pyStreamPU is not compiled with Julia
        spu.exceptions.InvalidArgument: if the mode is unknown
    """
    _julia().set_alloc_check(mode)


def check_allocs(function_name: str = "", verbose: bool = True) -> int:
    """Check the Julia codelets compiled so far for heap allocations.

    The codelets are checked whatever the `jl_safe` of their module. A codelet is compiled
    at its first execution: call this function after a first execution, while no sequence
    is running. The check is static and conservative: a guarded path that is never taken
    is reported too (see `gc_stats`).

    Args:
        function_name (str): name of the Julia function of the codelets to check (one
            report per combination of argument types the function is bound with). If
            empty, every codelet is checked.
        verbose (bool): print the report (one entry per codelet); `spu.Julia.check_allocs`
            returns it as a string instead

    Returns:
        int: number of codelets that may allocate

    Raises:
        ImportError: if pyStreamPU is not compiled with Julia
        spu.exceptions.JuliaError: if the AllocCheck.jl package cannot be loaded, or if no
            compiled codelet is named `function_name`

    Examples:
        >>> mdl.decode(llrs)  # first execution: the codelet is compiled
        >>> if spu.julia.check_allocs("decode") > 0:
        ...     print("'decode' will trigger the garbage collector")
    """
    n_may_allocate, report = _julia().check_allocs(function_name)
    if verbose:
        print(report, end="")
    return n_may_allocate


class GC_stats(NamedTuple):
    """Counters of the Julia garbage collector (all the threads included).

    The difference of two snapshots (`after - before`) is what the collector did in between.
    """

    n_collections: int  #: number of collections (each one stops every thread that runs Julia code)
    n_full_collections: int  #: number of full collections among them
    pause_ns: int  #: time spent in the collections, in nanoseconds
    allocated_bytes: int  #: bytes allocated on the Julia heap

    def __sub__(self, other: "GC_stats") -> "GC_stats":
        return GC_stats(*(a - b for a, b in zip(self, other)))


def gc_stats() -> GC_stats:
    """Read the counters of the Julia garbage collector, since Julia was started.

    The first execution of a codelet compiles it, which allocates: take the first snapshot
    after a first execution.

    Returns:
        GC_stats: the counters

    Raises:
        ImportError: if pyStreamPU is not compiled with Julia

    Examples:
        >>> before = spu.julia.gc_stats()
        >>> seq.exec()
        >>> print((spu.julia.gc_stats() - before).n_collections, "collection(s)")
    """
    return GC_stats(*_julia().gc_stats())
