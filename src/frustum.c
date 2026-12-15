#include "frustum.h"
#include <math.h>

#ifndef PI
#define PI 3.14159265358979323846f
#endif

static Matrix mat_perspective(float fovy_deg, float aspect, float near_p, float far_p) {
    Matrix m = { 0 };
    float top = near_p * tanf((fovy_deg * PI / 180.0f) * 0.5f);
    float bottom = -top;
    float right = top * aspect;
    float left = -right;

    float rl = right - left;
    float tb = top - bottom;
    float fn = far_p - near_p;

    m.m0  = (2.0f * near_p) / rl;
    m.m5  = (2.0f * near_p) / tb;
    m.m8  = (right + left) / rl;
    m.m9  = (top + bottom) / tb;
    m.m10 = -(far_p + near_p) / fn;
    m.m11 = -1.0f;
    m.m14 = -(2.0f * far_p * near_p) / fn;
    return m;
}

/* Perkalian matriks matematika standar: result = A * B (kolom-vektor OpenGL) */
static Matrix mat_mul(Matrix a, Matrix b) {
    Matrix r = { 0 };
    r.m0  = a.m0 * b.m0  + a.m4 * b.m1  + a.m8  * b.m2  + a.m12 * b.m3;
    r.m1  = a.m1 * b.m0  + a.m5 * b.m1  + a.m9  * b.m2  + a.m13 * b.m3;
    r.m2  = a.m2 * b.m0  + a.m6 * b.m1  + a.m10 * b.m2  + a.m14 * b.m3;
    r.m3  = a.m3 * b.m0  + a.m7 * b.m1  + a.m11 * b.m2  + a.m15 * b.m3;

    r.m4  = a.m0 * b.m4  + a.m4 * b.m5  + a.m8  * b.m6  + a.m12 * b.m7;
    r.m5  = a.m1 * b.m4  + a.m5 * b.m5  + a.m9  * b.m6  + a.m13 * b.m7;
    r.m6  = a.m2 * b.m4  + a.m6 * b.m5  + a.m10 * b.m6  + a.m14 * b.m7;
    r.m7  = a.m3 * b.m4  + a.m7 * b.m5  + a.m11 * b.m6  + a.m15 * b.m7;

    r.m8  = a.m0 * b.m8  + a.m4 * b.m9  + a.m8  * b.m10 + a.m12 * b.m11;
    r.m9  = a.m1 * b.m8  + a.m5 * b.m9  + a.m9  * b.m10 + a.m13 * b.m11;
    r.m10 = a.m2 * b.m8  + a.m6 * b.m9  + a.m10 * b.m10 + a.m14 * b.m11;
    r.m11 = a.m3 * b.m8  + a.m7 * b.m9  + a.m11 * b.m10 + a.m15 * b.m11;

    r.m12 = a.m0 * b.m12 + a.m4 * b.m13 + a.m8  * b.m14 + a.m12 * b.m15;
    r.m13 = a.m1 * b.m12 + a.m5 * b.m13 + a.m9  * b.m14 + a.m13 * b.m15;
    r.m14 = a.m2 * b.m12 + a.m6 * b.m13 + a.m10 * b.m14 + a.m14 * b.m15;
    r.m15 = a.m3 * b.m12 + a.m7 * b.m13 + a.m11 * b.m14 + a.m15 * b.m15;
    return r;
}

static Plane normalize_plane(float a, float b, float c, float d) {
    float len = sqrtf(a * a + b * b + c * c);
    Plane p;
    if (len > 0.0f) {
        float inv = 1.0f / len;
        p.a = a * inv;
        p.b = b * inv;
        p.c = c * inv;
        p.d = d * inv;
    } else {
        p.a = a; p.b = b; p.c = c; p.d = d;
    }
    return p;
}

Matrix build_view_projection(Camera3D camera, float aspect, float near_plane, float far_plane) {
    Matrix view = GetCameraMatrix(camera);
    Matrix proj = mat_perspective(camera.fovy, aspect, near_plane, far_plane);
    return mat_mul(proj, view);
}

Frustum extract_frustum_from_matrix(Matrix m) {
    Frustum f;
    /* Left:   row3 + row0 */
    f.planes[0] = normalize_plane(m.m3 + m.m0, m.m7 + m.m4, m.m11 + m.m8,  m.m15 + m.m12);
    /* Right:  row3 - row0 */
    f.planes[1] = normalize_plane(m.m3 - m.m0, m.m7 - m.m4, m.m11 - m.m8,  m.m15 - m.m12);
    /* Bottom: row3 + row1 */
    f.planes[2] = normalize_plane(m.m3 + m.m1, m.m7 + m.m5, m.m11 + m.m9,  m.m15 + m.m13);
    /* Top:    row3 - row1 */
    f.planes[3] = normalize_plane(m.m3 - m.m1, m.m7 - m.m5, m.m11 - m.m9,  m.m15 - m.m13);
    /* Near:   row3 + row2 */
    f.planes[4] = normalize_plane(m.m3 + m.m2, m.m7 + m.m6, m.m11 + m.m10, m.m15 + m.m14);
    /* Far:    row3 - row2 */
    f.planes[5] = normalize_plane(m.m3 - m.m2, m.m7 - m.m6, m.m11 - m.m10, m.m15 - m.m14);
    return f;
}

bool aabb_in_frustum(const Frustum *frustum, BoundingBox box) {
    for (int i = 0; i < 6; i++) {
        const Plane *p = &frustum->planes[i];
        float px = (p->a >= 0.0f) ? box.max.x : box.min.x;
        float py = (p->b >= 0.0f) ? box.max.y : box.min.y;
        float pz = (p->c >= 0.0f) ? box.max.z : box.min.z;
        if (p->a * px + p->b * py + p->c * pz + p->d < 0.0f) {
            return false;
        }
    }
    return true;
}

bool aabb_in_frustum_clip_ref(Matrix m, BoundingBox box) {
    int out_left = 0, out_right = 0, out_bottom = 0, out_top = 0, out_near = 0, out_far = 0;
    for (int c = 0; c < 8; c++) {
        float x = (c & 1) ? box.max.x : box.min.x;
        float y = (c & 2) ? box.max.y : box.min.y;
        float z = (c & 4) ? box.max.z : box.min.z;

        float cx = m.m0 * x + m.m4 * y + m.m8  * z + m.m12;
        float cy = m.m1 * x + m.m5 * y + m.m9  * z + m.m13;
        float cz = m.m2 * x + m.m6 * y + m.m10 * z + m.m14;
        float cw = m.m3 * x + m.m7 * y + m.m11 * z + m.m15;

        if (cx < -cw) out_left++;
        if (cx >  cw) out_right++;
        if (cy < -cw) out_bottom++;
        if (cy >  cw) out_top++;
        if (cz < -cw) out_near++;
        if (cz >  cw) out_far++;
    }
    if (out_left == 8 || out_right == 8 || out_bottom == 8 ||
        out_top == 8 || out_near == 8 || out_far == 8) {
        return false;
    }
    return true;
}
