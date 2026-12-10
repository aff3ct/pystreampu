#ifndef WRAPPER_RUNNING_CODELET_HPP_
#define WRAPPER_RUNNING_CODELET_HPP_

#include <streampu.hpp>

namespace pyspu
{
namespace wrapper
{

// Task whose Python codelet is running on the current thread (nullptr outside of a codelet).
//
// While a task executes a wave, StreamPU moves the `dataptr` of its sockets to the first frame
// of the wave (or to a temporary buffer of `n_frames_per_wave` frames). A view of `n_frames`
// rows from this pointer would then cover frames that do not belong to the call, and go past
// the end of the buffer. `Socket.numpy` and the buffer protocol read this pointer to give only
// the rows of the wave (`n_frames_per_wave`) for the sockets of the running task.
inline const spu::runtime::Task*&
running_python_codelet_task()
{
    static thread_local const spu::runtime::Task* task = nullptr;
    return task;
}

// Marks `task` as running for the lifetime of the guard (restores the previous value, so that a
// codelet that executes another task, e.g. a nested sequence, is handled).
//
// Only active when the module splits its frames into several waves (`n_frames_per_wave <
// n_frames`): otherwise the `numpy` view of all the frames is also the view of the wave, and the
// guard does not touch the `thread_local` (whose access is not free, for example on macOS).
class Running_codelet_guard
{
    const bool active;
    const spu::runtime::Task* previous = nullptr;

  public:
    Running_codelet_guard(const spu::runtime::Task& task, const spu::module::Module& mdl)
      : active(mdl.get_n_frames_per_wave() != mdl.get_n_frames())
    {
        if (active)
        {
            previous = running_python_codelet_task();
            running_python_codelet_task() = &task;
        }
    }
    ~Running_codelet_guard()
    {
        if (active) running_python_codelet_task() = previous;
    }

    Running_codelet_guard(const Running_codelet_guard&) = delete;
    Running_codelet_guard& operator=(const Running_codelet_guard&) = delete;
};

// Number of rows of the `numpy` view of a socket of `task`: all the frames, or only the frames of
// the current wave while the Python codelet of `task` runs. The `thread_local` is only read when
// the two differ.
inline size_t
numpy_view_rows(const spu::runtime::Task& task, const spu::module::Module& mdl)
{
    const size_t n_frames = mdl.get_n_frames();
    const size_t n_frames_per_wave = mdl.get_n_frames_per_wave();
    if (n_frames_per_wave == n_frames) return n_frames;
    return running_python_codelet_task() == &task ? n_frames_per_wave : n_frames;
}

} // namespace wrapper
} // namespace pyspu

#endif // WRAPPER_RUNNING_CODELET_HPP_
