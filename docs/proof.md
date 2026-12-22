# Proof

- Date: 2026-12-16.
- Parent commit: 839fc738a85513fc7bd14fb36076029e3d6ac89f (petergpt/cpp-3d-styles).
- GPUs in this PC: two NVIDIA GeForce RTX 3090. Driver 621.47. The builds and renders run on the CPU; the GPUs are not used by `cpp3d`.
- Tools: Windows 11 Pro, clang 23.1.8 (C++20) from llvm-mingw 20261215 (ucrt, x86_64), FFmpeg N-129398-gbfce5ca571-20261129 with libx264, Python 3.14.6 (anaconda).

One PC, not a clean machine. Raw output of the re-run is in `audit.log`.

## Re-run on a clean clone (2026-12-16)

Fresh local clones of this repository (81c4215) and of the parent, on the same PC. Not a clean machine.

| What | First run | Re-run |
| --- | --- | --- |
| Parent tests, `main` | 22 run, 1 failure, 1 error (404.6 s) | 22 run, 1 failure, 1 error (150.7 s) |
| Parent tests, `windows-support` | 22 run, OK (278.3 s) | 22 run, OK (174.2 s) |
| Sweep | 646 of 646 (1349 s) | 646 of 646 (1202 s), same SSIM for every study |
| `cpp3d` tests | not recorded here | 16 passed |
| Whole films | listed below | same codec, size and frame counts; 2 studies |

Counts and scores match. The times differ by more than 10%. This PC also ran other programs; the load was not measured in the first run, so the cause of the difference is not established. No README claim rests on a time.

The solo film was repeated with a different input program, written for the re-run. The single-frame results for study 554 and the first sweep's failures were not repeated.

## The parent's own tests

Command, in a fresh local clone: `python -B -m unittest discover -s tests`

| Branch | Result on Windows |
| --- | --- |
| `main` (839fc73) | Ran 22 tests in 404.583s. FAILED (failures=1, errors=1) |
| `windows-support` (95add2d) | Ran 22 tests in 278.281s. OK |

On `main` that is 20 of 22 passing; on `windows-support`, 22 of 22. Both `main` failures are `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'` in `styles.py code`. The tests were not run on Linux or macOS. The documented `python3 tools/index.py` step was not run. The parent has no CI workflow (no `.github` folder), so no CI run is claimed.

The only change `windows-support` makes to an existing parent file is 2 lines in `styles.py`. At 95add2d, `cpp3d.py` and the branch's `scripts/windows.py` were the same file. Since 5d216b9 they differ in the module docstring and the `PROG` line only (see "After the code review").

## After the code review (2026-12-16)

Same PC and tools. `windows-support` is at 5d216b9.

| Check | Result |
| --- | --- |
| `cpp3d` tests with `CPP3D_CLANG` and `CPP3D_FFMPEG` set | 34 passed |
| `cpp3d` tests without those two variables | 30 passed, 4 skipped |
| Parent tests, `windows-support` | Ran 22 tests in 125.282s. OK |
| `render --preview 76` of study 503 with `cpp3d.py`, and with the branch's `windows.py` from `skills/code-to-video-cpp` | both wrote `c-076.png` with the same SHA-256 |
| Build-script reader, old and new, on the 255 `build.sh` files under the parent's `library/` | same flags and sources for all 255 |
| `tools/release_check.py v0.1.0` against the branch's `windows.py` | exit 0 |

The sweep, the whole films, the parent's tests on `main` and the fresh-clone runs were not repeated after these changes.

## Every study

Command: `python tools/sweep.py --parent ../parent-cpp-3d-styles --work work/sweep2 --jobs 13 --minutes 28`

```text
studies 646, tried 646, passed 646, failed 0, not tried 0; this run 1349 s
SSIM against reference still: n=630 min=0.795 median=0.982 max=0.998
```

646 is the 630 numbered studies plus 16 second-subject studies. Each line of `docs/sweep-results.jsonl` is one study.

"Passed" means: extracted, compiled, and one or two preview frames drawn with the right byte count and saved as PNG. It does not mean that the whole film was rendered, or that someone looked at the picture.

SSIM compares the drawn frame with the parent's 512x288 still, for the 630 numbered studies. The second-subject studies have no still. Five studies are below 0.95: 554 (0.795), 411 (0.904), 406 (0.904), 415 (0.944), 449 (0.949). For 554, frame 66 (the still's frame) matches best of the eleven frames tried. The cause of the lower score is not known.

The first sweep, before the last two fixes, failed for studies 168, 175, 182, 189 (stack overflow, exit status 3221225725) and 196, 203, 210, 217 (name clash with `access`).

## Whole films, from PowerShell through `cpp3d.cmd`

| Command | ffprobe result |
| --- | --- |
| `render study-503` | h264, 1024x576, 144 frames |
| `render study-503 --start 72 --frames 24 --output short.mp4 --title "Windows check"` | h264, 1024x576, 24 frames |
| `render study-503 --solo shot.cpp --frames 24 --output solo.mp4` | h264, 1024x576, 24 frames |
| `render percussion` (study 113, second subject) | h264, 1024x576, 144 frames |

Other whole films were not rendered.

## Quick start

`terminal.txt` is the transcript of `doctor`, `extract 503` and `render --preview 76` (which wrote `src\126\scratch\c-076.png`), run in a fresh local clone with a local clone of the parent in `work\cpp-3d-styles`. The `git clone` from GitHub in the README was not run as written.

## Not covered or not tested

- The longer films in the parent's `films/` folder (Night Shift, Parkour, Twelve Steps from the Sea). `cpp3d` does not build them.
- The `--control` option.
- Other compilers (MSVC, MinGW GCC), ARM64, another PC, a clean Windows account.
- `cpp3d.exe` (PyInstaller), the release workflow and the Scoop manifest.

## Clean-machine test (Step B7)

Not done. It needs a published release.
