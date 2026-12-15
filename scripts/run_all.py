"""Runner eksperimen terkontrol (2 mode x 11 level N x R run, urutan acak)."""
import argparse
import csv
import pathlib
import random
import subprocess
import sys
import time
from datetime import datetime

N_LEVELS = [50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000]
MODES = [0, 1]


def count_data_rows(csv_path: pathlib.Path) -> int:
    if not csv_path.exists():
        return 0
    with csv_path.open("r", encoding="utf-8") as f:
        return max(0, sum(1 for _ in f) - 1)


def main():
    parser = argparse.ArgumentParser(description="Jalankan eksperimen frustum culling.")
    parser.add_argument("--exe", default="build/benchmark.exe")
    parser.add_argument("--out-dir", default="data/raw")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--warmup", type=int, default=120)
    parser.add_argument("--frames", type=int, default=600)
    parser.add_argument("--scene-seed", type=int, default=42)
    parser.add_argument("--order-seed", type=int, default=2026)
    parser.add_argument("--pause", type=float, default=1.0, help="Jeda antar-run (detik)")
    parser.add_argument("--resume", action="store_true", help="Lewati run yang sudah lengkap")
    parser.add_argument("--n-subset", nargs="*", type=int, default=None)
    args = parser.parse_args()

    root = pathlib.Path(__file__).resolve().parent.parent
    exe = (root / args.exe).resolve()
    out_dir = (root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if not exe.exists():
        print(f"Error: {exe} tidak ditemukan. Jalankan make di folder build/.", file=sys.stderr)
        sys.exit(1)

    levels = args.n_subset if args.n_subset else N_LEVELS
    tasks = []
    run_id = 1
    for rep in range(1, args.runs + 1):
        for n in levels:
            for mode in MODES:
                tasks.append((run_id, rep, mode, n))
                run_id += 1

    rng = random.Random(args.order_seed)
    rng.shuffle(tasks)

    manifest_path = out_dir / "run_manifest.csv"
    write_header = not (args.resume and manifest_path.exists())
    total = len(tasks)
    t_all = time.perf_counter()

    with manifest_path.open("a" if not write_header else "w", newline="", encoding="utf-8") as mf:
        writer = csv.writer(mf)
        if write_header:
            writer.writerow(["seq", "run_id", "rep", "mode", "N", "timestamp", "duration_s", "exit_code", "rows", "csv_file"])

        for seq, (rid, rep, mode, n) in enumerate(tasks, 1):
            fname = f"run_{rid:04d}_m{mode}_n{n}.csv"
            csv_path = out_dir / fname
            if args.resume and count_data_rows(csv_path) == args.frames:
                continue

            ts = datetime.now().isoformat(timespec="seconds")
            t0 = time.perf_counter()
            cmd = [
                str(exe),
                "--mode", str(mode),
                "--n", str(n),
                "--run-id", str(rid),
                "--warmup", str(args.warmup),
                "--frames", str(args.frames),
                "--seed", str(args.scene_seed),
                "--out", str(csv_path),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            dt = time.perf_counter() - t0
            rows = count_data_rows(csv_path)
            writer.writerow([seq, rid, rep, mode, n, ts, f"{dt:.3f}", proc.returncode, rows, fname])
            mf.flush()

            elapsed = time.perf_counter() - t_all
            eta = (elapsed / seq) * (total - seq) if seq > 0 else 0.0
            print(f"[{seq:3d}/{total}] run={rid:04d} mode={mode} N={n:6d} | "
                  f"rc={proc.returncode} rows={rows} | {dt:.2f}s | ETA {eta/60:.1f}m",
                  flush=True)

            if args.pause > 0 and seq < total:
                time.sleep(args.pause)

    print(f"Selesai {total} run dalam {(time.perf_counter() - t_all)/60:.2f} menit.")


if __name__ == "__main__":
    main()
