// SPDX-License-Identifier: MIT
// Included before every source of MicroPython on macOS (runtime/build.sh).
//
// time.sleep() of the unix port counts on Linux: a select() that a signal interrupts leaves in its
// timeout the time that remains. macOS leaves the timeout as it was, and every sleep would start
// again from the beginning: with the signal of lvsim.service, every few milliseconds, for ever.
#if !defined(LVSIM_MACOS_SELECT_H) && !defined(__ASSEMBLER__)
#define LVSIM_MACOS_SELECT_H
#include <errno.h>
#include <stddef.h>
#include <sys/select.h>
#include <sys/time.h>
#include <time.h>

static inline int lvsim_select(int count, fd_set *readable, fd_set *writable, fd_set *failed, struct timeval *timeout) {
    if (timeout == NULL) {
        return select(count, readable, writable, failed, NULL);
    }
    struct timespec before, after;
    struct timeval given = *timeout;
    clock_gettime(CLOCK_MONOTONIC, &before);
    int result = select(count, readable, writable, failed, &given);
    int error = errno;
    clock_gettime(CLOCK_MONOTONIC, &after);
    long long left = (long long)timeout->tv_sec * 1000000 + timeout->tv_usec
        - ((long long)(after.tv_sec - before.tv_sec) * 1000000 + (after.tv_nsec - before.tv_nsec) / 1000);
    if (left < 0) {
        left = 0;
    }
    timeout->tv_sec = left / 1000000;
    timeout->tv_usec = left % 1000000;
    errno = error;
    return result;
}
#undef select
#define select lvsim_select
#endif
