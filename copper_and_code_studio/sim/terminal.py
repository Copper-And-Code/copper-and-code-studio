# SPDX-License-Identifier: GPL-3.0-or-later
"""A program for a board without LVGL, run in the simulator for some seconds: what it prints, with no window."""

import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from copper_and_code_studio.build.program import RESET_EXIT_CODE, prepare_program
from copper_and_code_studio.platform import IS_WINDOWS, runtime_path

ENDED = "\nThe program ended. MicroPython REPL of the simulator"
LONGEST = 4 * 1024 * 1024  # characters kept of a program that prints without end


def run_program(entry, board, seconds, keys=""):
    """Run entry, a .py file, as board, with a flash that starts with the files of its folder and is thrown away.

    keys are typed at the start, for a program that reads them. Returns {"output", "ended", "seconds"}."""
    if IS_WINDOWS:
        raise ValueError("Programs without pages run in the simulator on Linux only, for now.")
    runtime = runtime_path()
    if not Path(runtime).is_file():
        raise ValueError(f"The simulator is not built: {runtime}")
    with tempfile.TemporaryDirectory(prefix="copper-and-code-studio-program-") as base:
        prepared = prepare_program(entry, 0, 0, board=board, display=False, base=base)
        environment = {**os.environ, "MICROPYPATH": ".", "LVSIM_HEADLESS": "1", **prepared["environment"]}
        process = subprocess.Popen([str(runtime), *prepared["arguments"]], cwd=prepared["boot"], env=environment,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        chunks, size = [], [0]

        def read():
            for chunk in iter(lambda: process.stdout.read1(4096), b""):
                if size[0] < LONGEST:
                    chunks.append(chunk)
                    size[0] += len(chunk)

        reader = threading.Thread(target=read, name="copper-and-code-studio-program", daemon=True)
        reader.start()
        started = time.monotonic()
        try:
            if keys:
                process.stdin.write(keys.encode("utf-8"))
                process.stdin.flush()
            while time.monotonic() - started < seconds and process.poll() is None and ENDED.encode() not in b"".join(chunks[-3:]):
                time.sleep(0.02)
            elapsed = time.monotonic() - started
        finally:
            process.kill()
            code = process.wait()
            reader.join(timeout=2)
            process.stdin.close()
            process.stdout.close()
    output, ended, _rest = b"".join(chunks).decode("utf-8", "replace").replace("\r\n", "\n").partition(ENDED)
    result = {"output": output, "ended": bool(ended) or code >= 0, "seconds": round(elapsed, 1)}
    if code == RESET_EXIT_CODE:
        result["reset"] = True  # machine.reset(): a board would start again
    return result
