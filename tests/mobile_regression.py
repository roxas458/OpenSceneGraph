#!/usr/bin/env python3
"""Isolated mobile regression checks; no device or GL driver required."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def function(source, name):
    return re.search(r"(?m)^(?:bool|void) GraphicsContext::" + name
                     + r"\(\)\n\{[\s\S]*?^\}", source).group(0)


def main():
    cmake = (ROOT / "CMakeLists.txt").read_text()
    android = (ROOT / "CMakeModules/OsgAndroidMacroUtils.cmake").read_text()
    graphics = (ROOT / "src/osg/GraphicsContext.cpp").read_text()
    options = cmake[cmake.index('IF (OPENGL_PROFILE STREQUAL "GLES2"'):
                    cmake.index('OPTION(OSG_GL_LIBRARY_STATIC')]
    library = android[android.index('    SET(OPENGLES_LIBRARY "")'):
                      android.index('    #${MODULE_LIBS}')]
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        for profile, es1, es2, es3, lib in (
            ("GLES1", 1, 0, 0, "-lGLESv1_CM"),
            ("GLES2", 0, 1, 0, "-lGLESv2"),
            ("GLES3", 0, 0, 1, "-lGLESv3"),
            ("GLES2+GLES3", 0, 1, 1, "-lGLESv3"),
            ("GL2", 0, 0, 0, ""),
        ):
            script = work / "profile.cmake"
            script.write_text(
                'cmake_minimum_required(VERSION 3.5)\n'
                f'set(OPENGL_PROFILE "{profile}")\n'
                f'set(OSG_GLES1_AVAILABLE {"ON" if es1 else "OFF"})\n'
                + options + library +
                f'\nif(NOT DEFINED OSG_GLES2_AVAILABLE OR NOT DEFINED OSG_GLES3_AVAILABLE)\n'
                'message(FATAL_ERROR "Missing profile option")\nendif()\n'
                f'if(NOT OSG_GLES2_AVAILABLE STREQUAL "{"ON" if es2 else "OFF"}" OR '
                f'NOT OSG_GLES3_AVAILABLE STREQUAL "{"ON" if es3 else "OFF"}")\n'
                'message(FATAL_ERROR "Wrong GLES profile")\nendif()\n'
                f'if(NOT OPENGLES_LIBRARY STREQUAL "{lib}")\n'
                'message(FATAL_ERROR "Wrong Android library")\nendif()\n'
            )
            subprocess.run(["cmake", "-P", str(script)], check=True)
            print("PASS:", profile)

        harness = r"""
#include <cassert>
namespace OpenThreads { struct Thread { static unsigned CurrentThreadId() { return 7; } }; }
struct SwapBuffersOperation {};
struct MockThread {
    int queued = 0;
    unsigned getThreadId() const { return 8; }
    void add(SwapBuffersOperation* p) { ++queued; delete p; }
};
struct ThreadPtr {
    MockThread* ptr = nullptr;
    bool valid() const { return ptr != nullptr; }
    MockThread* operator->() const { return ptr; }
};
struct State {
    int initialized = 0;
    void initializeExtensionProcs() { ++initialized; }
};
struct GraphicsContext {
    unsigned _threadOfLastMakeCurrent = 0;
    ThreadPtr _graphicsThread;
    State state;
    bool bind = false;
    int swaps = 0, clears = 0, attempts = 0;
    bool makeCurrentImplementation() { ++attempts; return bind; }
    State* getState() { return &state; }
    bool isCurrent() const { return _threadOfLastMakeCurrent == 7; }
    void swapBuffersCallbackOrImplementation() { ++swaps; }
    void clear() { ++clears; }
    bool makeCurrent();
    void swapBuffers();
};
"""
        harness += function(graphics, "makeCurrent") + "\n"
        harness += function(graphics, "swapBuffers") + "\n"
        harness += r"""
int main() {
    GraphicsContext gc;
    gc.swapBuffers();
    assert(gc.attempts == 1 && gc.swaps == 0 && gc.clears == 0);
    assert(gc._threadOfLastMakeCurrent == 0 && gc.state.initialized == 0);
    gc.bind = true;
    gc.swapBuffers();
    assert(gc.attempts == 2 && gc.swaps == 1 && gc.clears == 1);
    assert(gc.isCurrent() && gc.state.initialized == 1);
    gc.swapBuffers();
    assert(gc.attempts == 2 && gc.swaps == 2 && gc.clears == 2);
    MockThread thread;
    gc._threadOfLastMakeCurrent = 8;
    gc._graphicsThread.ptr = &thread;
    gc.swapBuffers();
    assert(thread.queued == 1 && gc.swaps == 2 && gc.attempts == 2);
}
"""
        cpp = work / "context.cpp"
        exe = work / "context-test"
        cpp.write_text(harness)
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++11",
                        str(cpp), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
        print("PASS: failed, successful, current and queued context swap paths")


if __name__ == "__main__":
    main()
