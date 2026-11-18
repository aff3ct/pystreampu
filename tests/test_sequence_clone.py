# -*- coding: utf-8 -*-
"""Functional tests for `Sequence.clone`."""

import numpy as np
import pytest

import streampu as spu


def _chain(python_task):
    """initialize -> increment -> finalize, the increment being a compiled task or a Python codelet."""
    ini = spu.initializer(4, dtype=spu.int32)
    fin = spu.finalizer(4, dtype=spu.int32)
    if python_task:
        mdl = spu.Stateless()
        tsk = mdl.create_task("increment")
        mdl.create_socket_in(tsk, "in", 4, spu.int32)
        mdl.create_socket_out(tsk, "out", 4, spu.int32)

        def increment(_, t, __):
            t["out"].numpy[:] = t["in"].numpy + 1
            return 0

        mdl.create_codelet(tsk, increment)
    else:
        mdl = spu.incrementer(4, dtype=spu.int32)
        tsk = mdl.increment
    fin.finalize(tsk(ini.initialize()))
    return ini, fin


@pytest.mark.parametrize("python_task", [False, True], ids=["compiled", "python"])
@pytest.mark.parametrize("n_threads", [1, 3])
def test_sequence_clone(python_task, n_threads):
    """A cloned sequence is executed, then destroyed, like the sequence it comes from.

    With a Python codelet and several threads, the worker threads of the clone keep a Python
    thread state: its destruction must not wait for them with the GIL held.
    """
    previous = spu.Task.call_auto_exec
    spu.Task.call_auto_exec = False
    try:
        ini, fin = _chain(python_task)
        seq = spu.Sequence(ini.initialize, fin.finalize, n_threads)
        seq.exec_n_times(10)
        clone = seq.clone()
        assert len(clone.get_modules_per_threads()) == n_threads
        clone.exec_n_times(10)
        finalizers = [m for m in clone.get_modules_per_threads()[0] if m.name == "Finalizer"]
        assert len(finalizers) == 1
        np.testing.assert_array_equal(finalizers[0].finalize["in"].numpy, np.full((1, 4), 1))
        del clone
        del seq
    finally:
        spu.Task.call_auto_exec = previous


@pytest.mark.parametrize("n_threads", [1, 3])
def test_sequence_clone_several_firsts(n_threads):
    """A sequence with several first tasks can be cloned.

    `y + 1` adds a constant to the graph (the `read` task of an array): the sequence has two
    first tasks, and the addition is fed by both of them.
    """
    x = spu.array([1, 2, 3, 4], dtype=spu.int32)
    inc = spu.incrementer(4, dtype=spu.int32)
    y = inc.increment(x) + 1
    seq = spu.Sequence(y, n_threads)
    seq.exec_n_times(10)
    np.testing.assert_array_equal(y.numpy, np.array([[3, 4, 5, 6]], dtype=np.int32))

    clone = seq.clone()
    assert len(clone.get_modules_per_threads()) == n_threads
    clone.exec_n_times(10)
    del clone
    del seq
