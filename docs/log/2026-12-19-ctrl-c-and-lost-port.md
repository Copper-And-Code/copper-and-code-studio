# Ctrl-C lost in programs with a display, and a port that went away (19 December 2026)

Found during the plain boards work, present before it.

## Ctrl-C

The stack of a program that no longer answered, taken with gdb: `service_run` -> `_service` ->
`lv_timer_handler` -> `lv_display_refr_timer` -> `wait_for_flushing`, at full CPU. A KeyboardInterrupt
had left the flush callback before `flush_ready`. `native/lvsim/modlvsim.c` now holds a Ctrl-C while
the service runs. The Linux runtime was built again (`runtime/build.sh`).

| Runtime | Ctrl-C sent under load | Lost |
|---|---|---|
| before | 900 | 38, some of them with the program stuck |
| after | 900 | 0 |

`test_a_ctrl_c_during_the_service_waits_for_the_program` fails with the runtime of before. The change
is in code for Linux only: the Windows and browser runtimes do not compile it.

## The status bar

With the cable out, the status said "Connected to ..." until Disconnect. It now says that the port
does not answer, until the console opens again. Tested with a port in memory, not with a real cable.
