#ifndef TIMER_H
#define TIMER_H

#include <stdint.h>

void timer_init(void);
int64_t timer_now(void);
int64_t timer_frequency(void);
double timer_elapsed_ms(int64_t start, int64_t end);
double timer_elapsed_us(int64_t start, int64_t end);

#endif
