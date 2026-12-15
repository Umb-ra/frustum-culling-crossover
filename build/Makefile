CC      = gcc
CFLAGS  = -O2 -Wall -Wextra -std=c99
LDFLAGS = -lraylib -lopengl32 -lgdi32 -lwinmm -lm
TARGET  = benchmark.exe
SRCS    = ../src/main.c ../src/frustum.c ../src/timer.c

all: $(TARGET)

$(TARGET): $(SRCS) ../src/frustum.h ../src/timer.h
	$(CC) $(CFLAGS) $(SRCS) -o $(TARGET) $(LDFLAGS)

clean:
	del /Q $(TARGET) 2>NUL || exit 0
