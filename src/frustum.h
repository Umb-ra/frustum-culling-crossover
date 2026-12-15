#ifndef FRUSTUM_H
#define FRUSTUM_H

#include <stdbool.h>
#include "raylib.h"

typedef struct Plane {
    float a, b, c, d;
} Plane;

typedef struct Frustum {
    Plane planes[6];
} Frustum;

/* Ekstraksi 6 bidang frustum dari matriks view-projection (Gribb & Hartmann, 2001) */
Matrix build_view_projection(Camera3D camera, float aspect, float near_plane, float far_plane);
Frustum extract_frustum_from_matrix(Matrix vp);

/* Uji AABB terhadap 6 bidang frustum menggunakan titik positif (Assarsson & Moller, 2000) */
bool aabb_in_frustum(const Frustum *frustum, BoundingBox box);

/* Referensi verifikasi pilot: proyeksi 8 sudut AABB ke clip space */
bool aabb_in_frustum_clip_ref(Matrix vp, BoundingBox box);

#endif
