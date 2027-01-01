"""Start a program for Windows as a double click does, on Windows or under Wine."""
import os
import subprocess

VARIABLES = ("LVSIM_SOCKET", "LVSIM_CONNECT", "LVSIM_TOKEN", "LVSIM_HEADLESS", "LVSIM_DUMP", "LVSIM_FRAMES", "LVSIM_TICK_MS")


def run_without_output(executable, *arguments):
    """The exit code of a program that gets no console and no standard handles from who starts it.

    A test that captures the output gives the program one, and hides what a person gets: up to
    0.10.1 an exported app stopped at its first print, and no test saw it.
    """
    environment = {name: value for name, value in os.environ.items() if name not in VARIABLES}
    if os.name == "nt":
        command = [str(executable)]
        options = {"startupinfo": subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESTDHANDLES)}  # the three handles stay empty
    else:
        command = ["wine", "cmd", "/c", "start", "/wait", executable.name]  # wine itself would pass its own on
        options = dict.fromkeys(("stdin", "stdout", "stderr"), subprocess.DEVNULL)
        environment["WINEDEBUG"] = "-all"
    return subprocess.run(command + list(arguments), cwd=executable.parent, env=environment, timeout=60, **options).returncode


def log_of(executable):
    return executable.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
