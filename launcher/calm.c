// calm.c: the game waits for its next frame by asking for the time in a loop, which keeps a whole processor core busy.
// Preloaded into the client only: a thread that asks 50 times in a row, each within 20 us, sleeps 1 ms.
#define _GNU_SOURCE
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <dlfcn.h>
static int (*real)(clockid_t, struct timespec *);
static __thread long long last;
static __thread int run;
int clock_gettime(clockid_t id, struct timespec *t) {
  if (!real && !(real = dlsym(RTLD_NEXT, "clock_gettime"))) return syscall(SYS_clock_gettime, id, t);
  int r = real(id, t);
  if (r) return r;
  long long now = t->tv_sec * 1000000000LL + t->tv_nsec;
  run = now - last < 20000 && now >= last ? run + 1 : 0;
  last = now;
  if (run > 50) {
    struct timespec ms = {0, 1000000};
    run = 0;
    syscall(SYS_nanosleep, &ms, 0);
  }
  return r;
}
