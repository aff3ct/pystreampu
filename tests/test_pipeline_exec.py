"""Pipeline.exec with stop conditions: a pipeline whose source is never done stops when a condition says so."""

import threading

import numpy as np
import pytest

import streampu as sp

N = 16


def _chain():
    """initializer -> 3 incrementers (2 threads) -> finalizer, in three stages. The initializer is never done."""
    ini = sp.initializer(N, dtype=sp.int32)
    ini.data_init[0][:] = 0
    incs = [sp.incrementer(N, dtype=sp.int32) for _ in range(3)]
    fin = sp.finalizer(N, dtype=sp.int32)
    with sp.pipeline(buffer_size=4) as pip:
        with sp.stage():
            x = ini.initialize()
        with sp.stage(n_threads=2):
            for inc in incs:
                x = inc.increment(x)
        with sp.stage():
            fin.finalize(x)
    return pip, fin


def test_exec_stop_condition():
    pip, fin = _chain()
    calls = []

    def stop():
        calls.append(threading.get_ident())
        return len(calls) >= 10

    pip.exec(stop)
    assert len(calls) == 10  # called after each execution of the last stage, until it says stop
    assert len(set(calls)) == 1  # by the single thread of the last stage
    assert np.all(np.asarray(fin.final_data[0]) == 3)  # the frames went through the three incrementers

    pip.exec(stop)  # the pipeline can run again: the adaptors were reset
    assert len(calls) == 11


def test_exec_one_condition_per_stage():
    pip, _ = _chain()
    counts = [0, 0, 0]

    def counter(s, limit):
        def stop():
            counts[s] += 1
            return counts[s] >= limit

        return stop

    never = lambda: False  # noqa: E731
    pip.exec([counter(0, 20), never, never])  # the first stage stops, the others stop when nothing more comes
    assert counts[0] == 20


def test_exec_wrong_number_of_conditions():
    pip, _ = _chain()
    with pytest.raises(Exception, match="stop_conditions.size"):
        pip.exec([lambda: True, lambda: True])
