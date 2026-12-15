# Proof

All runs: 2026-12-16, one PC (Windows 11 Pro), parent commit 839fc738a85513fc7bd14fb36076029e3d6ac89f, clang from llvm-mingw 20261215 (ucrt, x86_64), FFmpeg with libx264 from a local folder, anaconda Python. Not a clean machine.

## The parent's own tests

Command, in a fresh local clone: `python -B -m unittest discover -s tests`

| Branch | Result on Windows |
| --- | --- |
| `main` (839fc73) | Ran 22 tests in 404.583s. FAILED (failures=1, errors=1) |
| `windows-support` (60e5028) | Ran 22 tests in 278.281s. OK |

Both `main` failures are `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'` in `styles.py code`. The tests were not run on Linux or macOS. The documented `python3 tools/index.py` step was not run. The parent has no CI workflow (no `.github` folder), so no CI run is claimed.

## Every study

Command: `python tools/sweep.py --parent ../parent-cpp-3d-styles --work work/sweep2 --jobs 13 --minutes 28`

```text
studies 646, tried 646, passed 646, failed 0, not tried 0; this run 1349 s
SSIM against reference still: n=630 min=0.795 median=0.982 max=0.998
```

646 is the 630 numbered studies plus 16 second-subject studies. Each line of `docs/sweep-results.jsonl` is one study.

"Passed" means: extracted, compiled, and one or two preview frames drawn with the right byte count and saved as PNG. It does not mean that the whole film was rendered, or that someone looked at the picture.

SSIM compares the drawn frame with the parent's 512x288 still, for the 630 numbered studies. The second-subject studies have no still. Five studies are below 0.95: 554 (0.795), 411 (0.904), 406 (0.904), 415 (0.944), 449 (0.949). For 554, frame 66 (the still's frame) matches best of the eleven frames tried. The cause of the lower score is not known.

The first sweep, before the last two fixes, failed for studies 168, 175, 182, 189 (stack overflow) and 196, 203, 210, 217 (name clash with `access`).

## Whole films, from PowerShell through `cpp3d.cmd`

| Command | ffprobe result |
| --- | --- |
| `render study-503` | h264, 1024x576, 144 frames |
| `render study-503 --start 72 --frames 24 --output short.mp4 --title "Windows check"` | h264, 1024x576, 24 frames |
| `render study-503 --solo shot.cpp --frames 24 --output solo.mp4` | h264, 1024x576, 24 frames |
| `render percussion` (study 113, second subject) | h264, 1024x576, 144 frames |

Other whole films were not rendered.

## Not covered or not tested

- The longer films in the parent's `films/` folder (Night Shift, Parkour, Twelve Steps from the Sea). `cpp3d` does not build them.
- The `--control` option.
- Other compilers (MSVC, MinGW GCC), ARM64, another PC, a clean Windows account.
- `cpp3d.exe` (PyInstaller), the release workflow and the Scoop manifest.

## Clean-machine test (Step B7)

Not done. It needs a published release.
