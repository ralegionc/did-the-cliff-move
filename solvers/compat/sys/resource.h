/* getrusage/getrlimit shim for MinGW-w64 (benchmark build only). */
#ifndef CLIFF_SYS_RESOURCE_H
#define CLIFF_SYS_RESOURCE_H
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <psapi.h>
#include <sys/time.h>
#undef ERROR
#undef IGNORE
#undef small
#undef near
#undef far
#undef interface
#undef OPTIONAL
#undef DELETE
#define RUSAGE_SELF 0
#define RLIMIT_CPU 0
#define RLIMIT_AS 9
#define RLIMIT_DATA 2
#define RLIM_INFINITY (~0ULL)
typedef unsigned long long rlim_t;
struct rlimit { rlim_t rlim_cur, rlim_max; };
struct rusage {
  struct timeval ru_utime, ru_stime;
  long ru_maxrss, ru_ixrss, ru_idrss, ru_isrss, ru_minflt, ru_majflt, ru_nswap,
       ru_inblock, ru_oublock, ru_msgsnd, ru_msgrcv, ru_nsignals, ru_nvcsw, ru_nivcsw;
};
static inline void cliff_ft2tv(FILETIME f, struct timeval *tv) {
  unsigned long long t = ((unsigned long long)f.dwHighDateTime << 32) | f.dwLowDateTime; /* 100 ns */
  tv->tv_sec = (long)(t / 10000000ULL);
  tv->tv_usec = (long)((t % 10000000ULL) / 10ULL);
}
static inline int getrusage(int who, struct rusage *u) {
  FILETIME c, e, k, us;
  PROCESS_MEMORY_COUNTERS pmc;
  (void)who;
  memset(u, 0, sizeof *u);
  if (!GetProcessTimes(GetCurrentProcess(), &c, &e, &k, &us)) return -1;
  cliff_ft2tv(us, &u->ru_utime);
  cliff_ft2tv(k, &u->ru_stime);
  if (K32GetProcessMemoryInfo(GetCurrentProcess(), &pmc, sizeof pmc))
    u->ru_maxrss = (long)(pmc.PeakWorkingSetSize >> 10);
  return 0;
}
static inline int getrlimit(int r, struct rlimit *l) { (void)r; l->rlim_cur = l->rlim_max = RLIM_INFINITY; return 0; }
static inline int setrlimit(int r, const struct rlimit *l) { (void)r; (void)l; return 0; }
#endif
