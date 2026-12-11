/* Minimal POSIX shims so old Unix SAT solvers build with MinGW-w64.
   Timeouts are enforced by the benchmark harness, so alarm() is a no-op.
   CPU time comes from GetProcessTimes, which is what getrusage would report. */
#ifndef CLIFF_WINCOMPAT_H
#define CLIFF_WINCOMPAT_H
#include <stdint.h>
#ifdef _WIN32
#ifndef SIGALRM
#define SIGALRM 14
#endif
#ifndef SIGXCPU
#define SIGXCPU 24
#endif
#ifndef SIGBUS
#define SIGBUS 10
#endif
#ifndef SIGKILL
#define SIGKILL 9
#endif
#ifdef __cplusplus
extern "C" {
#endif
static inline unsigned cliff_alarm(unsigned s) { (void)s; return 0; }
#define alarm cliff_alarm
#ifndef _SC_PAGESIZE
#define _SC_PAGESIZE 30
#endif
static inline long cliff_sysconf(int n) { (void)n; return 4096; }
#define sysconf cliff_sysconf
static inline int cliff_getpagesize(void) { return 4096; }
#define getpagesize cliff_getpagesize
typedef unsigned int uint;
#include <stdlib.h>
/* 31-bit random()/srandom() like glibc's range (MSVCRT rand() is only 15 bits). */
static inline long cliff_random(void) { return (((long)rand() << 16) ^ ((long)rand() << 1) ^ (long)rand()) & 0x7fffffffL; }
static inline void cliff_srandom(unsigned s) { srand(s); }
#define random cliff_random
#define srandom cliff_srandom
#ifndef SIGHUP
#define SIGHUP 1
#endif
#include <stdio.h>
#include <sys/time.h>
#ifndef putc_unlocked
#define putc_unlocked putc
#endif
#ifndef getc_unlocked
#define getc_unlocked getc
#endif
#ifdef __cplusplus
}
#endif
#endif
#endif
