#!/usr/bin/env python3
"""Extract every study, build it with cpp3d and draw its preview frame. Writes one JSON line each.

A pass means: the build succeeded and the program wrote a frame of the right byte count that
FFmpeg saved as PNG. SSIM against the parent's small reference still is recorded where there is
one; nobody looks at the pictures here.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import threading
import time

CPP3D = Path(__file__).resolve().parents[1] / "cpp3d.py"
sys.path.insert(0, str(CPP3D.parent))
import cpp3d  # noqa: E402


def studies(parent):
    """Every study as (key, number, second_subject, preview_frame, poster_frame)."""
    library = parent / "skills/code-to-video-cpp/library"
    recipes = [json.loads(p.read_text(encoding="utf-8")) for p in library.glob("recipes/*.json")]
    for x in sorted(recipes, key=lambda x: x["number"]):
        yield str(x["number"]), x["number"], False, x["recipe"]["frame"], x["poster"]
        if x.get("other"):
            yield f"{x['number']}-second", x["number"], True, x["other"]["poster"], None


def ssim(ffmpeg, picture, reference):
    r = subprocess.run([ffmpeg, "-hide_banner", "-nostdin", "-i", str(picture), "-i", str(reference), "-lavfi",
                        "[0:v]scale=512:288,format=yuv420p[a];[1:v]scale=512:288,format=yuv420p[b];[a][b]ssim",
                        "-f", "null", "-"], capture_output=True, text=True)
    found = re.search(r"All:([0-9.]+)", r.stderr)
    return float(found[1]) if found else None


def command(parent, *words):
    return [sys.executable, "-B", str(CPP3D), "--parent", str(parent), *words]


def one(parent, work, tools, item, timeout):
    key, number, second, frame, poster = item
    folder = work / "studies" / key
    if folder.exists():
        shutil.rmtree(folder)
    result = {"study": key, "frame": frame, "ok": False}
    start = time.monotonic()
    extra = ["--new-subject"] if second else []
    made = subprocess.run(command(parent, "extract", str(number), str(folder), *extra),
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if made.returncode:
        result["error"] = "extract: " + made.stderr[-1500:]
        return result
    frames = str(frame) if poster in (None, frame) else f"{frame},{poster}"
    words = command(parent, "render", str(folder), "--preview", frames)
    with subprocess.Popen(words, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as child:
        try:
            output = child.communicate(timeout=timeout)[0].decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            # Stop only the tree this sweep started.
            subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], capture_output=True)
            output = child.communicate()[0].decode("utf-8", "replace") + f"\nTIMEOUT after {timeout} s"
    result["seconds"] = round(time.monotonic() - start, 1)
    pictures = [p for p in folder.rglob("*.png")]
    if child.returncode == 0 and pictures:
        result["ok"] = True
        reference = folder / "reference.webp"
        if reference.is_file():
            at = frame if poster is None else poster
            match = [p for p in pictures if p.stem.endswith(f"-{at:03}")]
            if match:
                result["ssim"] = ssim(tools.ffmpeg(), match[0], reference)
        shutil.rmtree(folder, ignore_errors=True)
    else:
        result["error"] = f"exit {child.returncode}\n{output[:700]}\n...\n{output[-900:]}"
    return result


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--parent", type=Path, required=True)
    a.add_argument("--work", type=Path, required=True)
    a.add_argument("--jobs", type=int, default=8)
    a.add_argument("--minutes", type=float, default=28, help="Start no new study after this long")
    a.add_argument("--timeout", type=int, default=600, help="Seconds per study")
    a.add_argument("--only", help="Comma-separated study keys")
    a = a.parse_args()
    parent, work = a.parent.resolve(), a.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    log = work / "results.jsonl"
    done = {}
    if log.is_file():
        done = {r["study"]: r for r in map(json.loads, log.read_text(encoding="utf-8").splitlines())}
    every = list(studies(parent))
    wanted = [s for s in every if s[0] not in done]
    if a.only:
        wanted = [s for s in every if s[0] in a.only.split(",")]
    tools, lock, started = cpp3d.Tools(), threading.Lock(), time.monotonic()

    def work_on(item):
        if time.monotonic() - started > a.minutes * 60:
            return
        result = one(parent, work, tools, item, a.timeout)
        with lock, log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(result) + "\n")
            done[result["study"]] = result

    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(work_on, wanted))
    passed = sum(r["ok"] for r in done.values())
    scores = sorted(r["ssim"] for r in done.values() if r.get("ssim") is not None)
    print(f"studies {len(every)}, tried {len(done)}, passed {passed}, failed {len(done) - passed}, "
          f"not tried {len(every) - len(done)}; this run {time.monotonic() - started:.0f} s")
    if scores:
        print(f"SSIM against reference still: n={len(scores)} min={scores[0]:.3f} "
              f"median={scores[len(scores) // 2]:.3f} max={scores[-1]:.3f}")


if __name__ == "__main__":
    main()
