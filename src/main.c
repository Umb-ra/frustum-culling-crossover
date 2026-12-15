#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#include "raylib.h"
#include "rlgl.h"
#include "frustum.h"
#include "timer.h"

/* Meminta driver NVIDIA Optimus memakai GPU diskrit (RTX 4050) */
__declspec(dllexport) unsigned long NvOptimusEnablement = 0x00000001;
__declspec(dllexport) int AmdPowerXpressRequestHighPerformance = 1;

typedef struct SceneObject {
    Vector3 pos;
    BoundingBox bounds;
    bool visible;
} SceneObject;

typedef struct FrameRecord {
    int frame;
    double frame_ms;
    double cull_us;
    int visible;
} FrameRecord;

/* PRNG deterministik lintas platform/kompilator (xorshift32) */
static uint32_t rng_state = 42u;

static uint32_t xorshift32(void) {
    uint32_t x = rng_state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    rng_state = x;
    return x;
}

static float rand_uniform(float lo, float hi) {
    double u = (double)xorshift32() / 4294967296.0;
    return lo + (float)(u * (double)(hi - lo));
}

static void generate_scene(SceneObject *objs, int n, uint32_t seed) {
    rng_state = (seed == 0u) ? 42u : seed;
    const float half_extent = 100.0f; /* kubus volume 200 x 200 x 200 */
    const float half_cube = 0.5f;     /* kubus sisi 1.0 unit */
    for (int i = 0; i < n; i++) {
        float x = rand_uniform(-half_extent, half_extent);
        float y = rand_uniform(-half_extent, half_extent);
        float z = rand_uniform(-half_extent, half_extent);
        objs[i].pos = (Vector3){ x, y, z };
        objs[i].bounds.min = (Vector3){ x - half_cube, y - half_cube, z - half_cube };
        objs[i].bounds.max = (Vector3){ x + half_cube, y + half_cube, z + half_cube };
        objs[i].visible = true;
    }
}

static void print_usage(const char *prog) {
    printf("Usage: %s --mode <0|1> --n <count> [--run-id <id>] [--warmup <120>] "
           "[--frames <600>] [--seed <42>] [--out <csv_path>] [--verify]\n", prog);
}

int main(int argc, char **argv) {
    int mode = 0;
    int n_objects = 1000;
    int run_id = 1;
    int warmup = 120;
    int record_frames = 600;
    uint32_t seed = 42u;
    const char *out_path = NULL;
    bool verify_only = false;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--mode") == 0 && i + 1 < argc) {
            mode = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--n") == 0 && i + 1 < argc) {
            n_objects = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--run-id") == 0 && i + 1 < argc) {
            run_id = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--warmup") == 0 && i + 1 < argc) {
            warmup = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--frames") == 0 && i + 1 < argc) {
            record_frames = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--seed") == 0 && i + 1 < argc) {
            seed = (uint32_t)strtoul(argv[++i], NULL, 10);
        } else if (strcmp(argv[i], "--out") == 0 && i + 1 < argc) {
            out_path = argv[++i];
        } else if (strcmp(argv[i], "--verify") == 0) {
            verify_only = true;
        } else {
            print_usage(argv[0]);
            return 1;
        }
    }

    if ((mode != 0 && mode != 1) || n_objects <= 0 || warmup < 0 || record_frames <= 0) {
        fprintf(stderr, "Error: argumen tidak valid.\n");
        return 1;
    }

    const int width = 1920;
    const int height = 1080;
    const float aspect = (float)width / (float)height;

    SceneObject *objects = (SceneObject *)malloc((size_t)n_objects * sizeof(SceneObject));
    FrameRecord *records = (FrameRecord *)malloc((size_t)record_frames * sizeof(FrameRecord));
    if (!objects || !records) {
        fprintf(stderr, "Error: gagal mengalokasi memori.\n");
        free(objects);
        free(records);
        return 1;
    }

    generate_scene(objects, n_objects, seed);

    Camera3D camera = { 0 };
    camera.position   = (Vector3){ 0.0f, 0.0f, 0.0f };
    camera.target     = (Vector3){ 0.0f, 0.0f, 1.0f };
    camera.up         = (Vector3){ 0.0f, 1.0f, 0.0f };
    camera.fovy       = 60.0f;
    camera.projection = CAMERA_PERSPECTIVE;

    timer_init();

    if (!verify_only) {
        SetTraceLogLevel(LOG_WARNING);
    }
    SetConfigFlags(0); /* V-Sync nonaktif */
    InitWindow(width, height, "Frustum Culling Benchmark (Raylib)");
    SetTargetFPS(0);

    if (verify_only) {
        Matrix vp = build_view_projection(camera, aspect,
                                          (float)RL_CULL_DISTANCE_NEAR,
                                          (float)RL_CULL_DISTANCE_FAR);
        Frustum fr = extract_frustum_from_matrix(vp);
        int vis_plane = 0, vis_ref = 0, mismatch = 0, false_neg = 0;
        for (int i = 0; i < n_objects; i++) {
            bool a = aabb_in_frustum(&fr, objects[i].bounds);
            bool b = aabb_in_frustum_clip_ref(vp, objects[i].bounds);
            if (a) vis_plane++;
            if (b) vis_ref++;
            if (a != b) mismatch++;
            if (!a && b) false_neg++;
        }
        printf("VERIFY | N=%d | QPC_Freq=%lld Hz | Near=%.2f Far=%.1f\n",
               n_objects, (long long)timer_frequency(),
               (double)RL_CULL_DISTANCE_NEAR, (double)RL_CULL_DISTANCE_FAR);
        printf("VERIFY | Visible(plane)=%d (%.2f%%) | Visible(clip_ref)=%d (%.2f%%) | "
               "Mismatch=%d | FalseNeg=%d\n",
               vis_plane, 100.0 * vis_plane / n_objects,
               vis_ref, 100.0 * vis_ref / n_objects,
               mismatch, false_neg);
        CloseWindow();
        free(objects);
        free(records);
        return (false_neg == 0) ? 0 : 2;
    }

    const int total_frames = warmup + record_frames;
    int recorded = 0;
    int64_t t_prev = timer_now();

    for (int f = 0; f < total_frames && !WindowShouldClose(); f++) {
        int visible = n_objects;
        double cull_us = 0.0;

        if (mode == 1) {
            int64_t c0 = timer_now();
            Matrix vp = build_view_projection(camera, aspect,
                                              (float)RL_CULL_DISTANCE_NEAR,
                                              (float)RL_CULL_DISTANCE_FAR);
            Frustum fr = extract_frustum_from_matrix(vp);
            visible = 0;
            for (int i = 0; i < n_objects; i++) {
                bool vis = aabb_in_frustum(&fr, objects[i].bounds);
                objects[i].visible = vis;
                visible += vis ? 1 : 0;
            }
            int64_t c1 = timer_now();
            cull_us = timer_elapsed_us(c0, c1);
        }

        BeginDrawing();
        ClearBackground(RAYWHITE);
        BeginMode3D(camera);
        if (mode == 0) {
            for (int i = 0; i < n_objects; i++) {
                DrawCube(objects[i].pos, 1.0f, 1.0f, 1.0f, GRAY);
            }
        } else {
            for (int i = 0; i < n_objects; i++) {
                if (objects[i].visible) {
                    DrawCube(objects[i].pos, 1.0f, 1.0f, 1.0f, GRAY);
                }
            }
        }
        EndMode3D();
        EndDrawing();

        int64_t t_now = timer_now();
        double frame_ms = timer_elapsed_ms(t_prev, t_now);
        t_prev = t_now;

        if (f >= warmup) {
            records[recorded].frame = recorded;
            records[recorded].frame_ms = frame_ms;
            records[recorded].cull_us = cull_us;
            records[recorded].visible = visible;
            recorded++;
        }
    }

    CloseWindow();

    if (out_path != NULL) {
        FILE *fp = fopen(out_path, "w");
        if (!fp) {
            fprintf(stderr, "Error: gagal membuka file output %s\n", out_path);
            free(objects);
            free(records);
            return 1;
        }
        fprintf(fp, "run_id,mode,N,frame,frame_ms,cull_us,visible\n");
        for (int i = 0; i < recorded; i++) {
            fprintf(fp, "%d,%d,%d,%d,%.6f,%.4f,%d\n",
                    run_id, mode, n_objects,
                    records[i].frame, records[i].frame_ms,
                    records[i].cull_us, records[i].visible);
        }
        fclose(fp);
    } else {
        double sum_ms = 0.0, sum_us = 0.0;
        for (int i = 0; i < recorded; i++) {
            sum_ms += records[i].frame_ms;
            sum_us += records[i].cull_us;
        }
        double avg_ms = (recorded > 0) ? sum_ms / recorded : 0.0;
        double avg_us = (recorded > 0) ? sum_us / recorded : 0.0;
        double fps = (avg_ms > 0.0) ? 1000.0 / avg_ms : 0.0;
        int vis_last = (recorded > 0) ? records[recorded - 1].visible : 0;
        printf("RUN %d | mode=%d | N=%d | frames=%d | avg_ms=%.4f | fps=%.2f | cull_us=%.2f | visible=%d (%.2f%%)\n",
               run_id, mode, n_objects, recorded, avg_ms, fps, avg_us,
               vis_last, 100.0 * vis_last / n_objects);
    }

    free(objects);
    free(records);
    return (recorded == record_frames) ? 0 : 3;
}
