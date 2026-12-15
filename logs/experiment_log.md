# Log Eksperimen

| Tanggal | Tahap | Catatan Kondisi Sistem | Seed | Run Diulang / Outlier |
| --- | --- | --- | --- | --- |
| 2026-12-14 | Inisialisasi repositori | Struktur eksperimen disiapkan | Scene: 42 | - |
| 2026-12-15 | Verifikasi pilot (`--verify`) | Raylib 5.5, OpenGL 3.3.0 NVIDIA GeForce RTX 4050 (driver 617.71), QPC 10.000.000 Hz, 1920×1080 V-Sync off; visible 10,26% (N=10.000), Mismatch=0, FalseNeg=0 | Scene: 42 | - |
| 2026-12-15 | Eksekusi penuh (660 run) | Laptop Lenovo 83DV terhubung listrik, profil performa tinggi, aplikasi lain ditutup; durasi 66,39 menit; 660/660 run valid (rc=0, 600 frame/run, total 396.000 frame) | Scene: 42; Order: 2026 | 3 outlier tingkat run dibuang oleh aturan pra-registrasi 3×IQR: `run_0248` (mode=1, N=250), `run_0011` (mode=0, N=2500), `run_0658` (mode=1, N=50000) |
| 2026-12-15 | Analisis statistik (`analyze.py`) | RQ1 signifikan pada seluruh 11 level N (p_Holm ≤ 9,06e-11); RQ2 N* ≤ 50 (konsisten pada uji sensitivitas median); RQ3 overhead linear 15,76 ns/objek (R² = 0,9989), rasio 0,41%–17,11% | - | - |
