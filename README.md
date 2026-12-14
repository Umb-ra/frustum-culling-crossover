# Frustum Culling Crossover & Overhead Benchmark (Raylib / C)

Repositori eksperimen untuk penelitian:
**Pengaruh Frustum Culling terhadap Performa Rendering pada Berbagai Skala Jumlah Objek: Analisis Titik Crossover dan Overhead pada Implementasi Manual di Raylib (C)**

- **Peneliti:** Fariz Dhifa Fakhriza (241524040) — 3B-D4 Teknik Informatika, Politeknik Negeri Bandung
- **Mata Kuliah:** Metodologi Penelitian (25TI3102)

## Lingkungan Uji
- **Perangkat:** Laptop Lenovo 83DV
- **CPU:** 13th Gen Intel Core i7-13650HX (14 core / 20 thread)
- **GPU:** NVIDIA GeForce RTX 4050 Laptop GPU (6 GB VRAM, driver 32.0.16.1771) — dikunci sebagai GPU aktif
- **RAM:** 16 GB
- **OS:** Microsoft Windows 11 Home Single Language (Build 26300)
- **Raylib:** 5.5
- **Kompilator:** GCC 14.2.0 (MinGW-w64 / w64devkit), flag `-O2`
- **Python:** 3.13.2

## Struktur Repositori
```
.
|-- README.md
|-- LICENSE
|-- requirements.txt
|-- src/                 # Program uji C + Raylib (main.c, frustum.c/.h)
|-- build/               # Skrip kompilasi (Makefile)
|-- scripts/             # Runner 660 run acak & skrip analisis statistik Python
|-- data/
|   |-- raw/             # CSV mentah per run
|   |-- processed/       # Ringkasan per run dan per kondisi
|-- results/figures/     # Grafik hasil analisis
|-- logs/experiment_log.md
```

## Ringkasan Protokol Eksperimen
- **Desain:** Eksperimen komputasional faktorial 2 × 11 (Non-Culling vs Frustum Culling AABB CPU × 11 level `N`: 50 sampai 100.000 objek).
- **Pengulangan:** 30 run per kondisi (660 run total), urutan eksekusi diacak.
- **Per Run:** 120 frame warm-up dibuang, 600 frame direkam (`frame_ms`, `cull_us`, `visible`).
- **Seed:** Pembangkitan scene tetap (`seed = 42`); seed urutan run dicatat di `logs/experiment_log.md`.

## Instalasi Dependensi Analisis
```bash
pip install -r requirements.txt
```
