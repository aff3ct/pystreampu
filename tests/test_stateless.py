# -*- coding: utf-8 -*-
"""Functionnal tests for Stateless."""

import numpy as np

from streampu import Stateless, array, uint16


def test_stateless(dtype):
    """Test Stateless module

    Args:
        dtype (streampu._ext.dtype): Data type
    """
    npx = np.array([[1, 2, 3, 4]], dtype=dtype.numpy)
    x = array(npx)
    mdl = Stateless()
    assert mdl is not None

    tsk = mdl.create_task("inc")
    assert tsk is not None

    mdl.create_socket_in(tsk, "sock_in", 4, dtype)
    mdl.create_socket_out(tsk, "sock_out", 4, dtype)

    def processing(_, t, __):  # processing(m,t,id)
        inp = t.sock_in.numpy
        out = t.sock_out.numpy
        out[:] = inp[:] + 1
        return 0

    mdl.create_codelet(tsk, processing)

    y = tsk(x)
    assert y is not None
    """
    Other way to write :

    y=mdl["inc"](x)

    or

    y = mdl.inc(x)
    """
    print(y)

    # mdl["inc::sock_in"].bind(x) # =x
    # mdl["inc"].exec()
    # print(mdl["inc::sock_out"])

    # seq = Sequence(x.task)
    # seq.export_dot("test.dot")


def _scale_by_frame_graph(n_frames, n_frames_per_wave=None):
    """initializer -> Stateless codelet using `numpy` -> output socket, frame k holds [10k, 10k + 1]."""
    import streampu as spu

    shapes = []

    def scale(_, t, frame_id):
        x, y = t.x.numpy, t.y.numpy
        shapes.append((frame_id, x.shape, np.asarray(t.x).shape))
        y[:] = 2 * x
        return 0

    mdl = Stateless()
    tsk = mdl.create_task("scale")
    mdl.create_socket_in(tsk, "x", 2, spu.float32)
    mdl.create_socket_out(tsk, "y", 2, spu.float32)
    mdl.create_codelet(tsk, scale)
    ini = spu.initializer(2, dtype=spu.float32)
    with spu.sequence() as seq:
        y = mdl.scale(ini.initialize())
    seq.n_frames = n_frames
    if n_frames_per_wave is not None:
        for m in seq.get_cloned_modules(mdl):
            m.n_frames_per_wave = n_frames_per_wave
    for i in seq.get_cloned_modules(ini):
        for k in range(n_frames):
            i.data_init[k][:] = [10 * k, 10 * k + 1]
    shapes.clear()
    seq.exec_seq()
    return y, shapes


def test_stateless_numpy_view_is_the_wave_in_the_codelet():
    """In a codelet called once per frame, `numpy` only covers the frames of the call (no overflow)."""
    for n_frames_per_wave, rows in ((None, 1), (3, 3), (2, None)):
        y, shapes = _scale_by_frame_graph(3, n_frames_per_wave)
        expected = 2 * np.array([[0, 1], [10, 11], [20, 21]], dtype=np.float32)
        np.testing.assert_array_equal(y.numpy, expected)  # outside the codelet: all the frames
        assert np.asarray(y).shape == (3, 2)
        for _, shape, buf_shape in shapes:
            assert shape == buf_shape
            assert shape[0] <= (rows or 2)  # never more rows than the call owns


if __name__ == "__main__":
    test_stateless(uint16)
