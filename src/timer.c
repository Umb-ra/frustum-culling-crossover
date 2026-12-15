#include "timer.h"
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

static int64_t g_freq = 1;

void timer_init(void) {
    LARGE_INTEGER f;
    QueryPerformanceFrequency(&f);
    g_freq = (int64_t)f.QuadPart;
}

int64_t timer_now(void) {
    LARGE_INTEGER t;
    QueryPerformanceCounter(&t);
    return (int64_t)t.QuadPart;
}

int64_t timer_frequency(void) {
    return g_freq;
}

double timer_elapsed_ms(int64_t start, int64_t end) {
    return (double)(end - start) * 1e3 / (double)g_freq;
}

double timer_elapsed_us(int64_t start, int64_t end) {
    return (double)(end - start) * 1e6 / (double)g_freq;
}
