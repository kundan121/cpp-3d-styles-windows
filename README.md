# cpp-3d-styles-windows

**[cpp-3d-styles](https://github.com/petergpt/cpp-3d-styles) for Windows without Bash: 646 of 646 studies built and drew their preview frame on one Windows 11 PC.**

The parent's documented render command needs Bash, and on this PC it failed. `cpp3d` does the same build and render steps from PowerShell and leaves your parent checkout's build scripts and study sources unchanged.

A terminal transcript of a real run ([docs/terminal.txt](docs/terminal.txt), paths shortened):

```text
PS> python cpp3d.py --parent work\cpp-3d-styles extract 503 work\study-503
work\study-503
(exit 0)
PS> python cpp3d.py render work\study-503 --preview 76
src\126\scratch\c-076.png
(exit 0)
```

An independent community project, not affiliated with [cpp-3d-styles](https://github.com/petergpt/cpp-3d-styles). The styles, the studies and their C++ code are the work of petergpt and contributors.

## Quick start

You need Git, Python 3, a `clang++` with C++20 ([llvm-mingw](https://github.com/mstorsjo/llvm-mingw/releases) 20261215 was tested), and FFmpeg with `ffprobe` and `libx264`. Put the tools on `PATH`, or set `CPP3D_CLANG` and `CPP3D_FFMPEG` to their folders. `python cpp3d.py doctor` says which one is missing.

From the folder that holds `cpp3d.py`:

```powershell
git clone https://github.com/petergpt/cpp-3d-styles work\cpp-3d-styles
python cpp3d.py --parent work\cpp-3d-styles extract 503 work\study-503
python cpp3d.py render work\study-503 --preview 76
```

The frame is `work\study-503\src\126\scratch\c-076.png`. Leave out `--preview 76` to render the film.

[Release v0.1.0](https://github.com/kundan121/cpp-3d-styles-windows/releases/tag/v0.1.0) has `cpp3d.exe`, built by GitHub Actions. The exe has only been started there with `--version`; it has not been used to render, so running from source is the tested way.

## Proof

From [docs/proof.md](docs/proof.md): 2026-12-16, one Windows 11 PC, parent commit 839fc73.

| What | Result |
| --- | --- |
| Studies built, preview frame drawn (630 numbered, 16 second-subject) | 646 of 646, and the same again on a fresh local clone |
| SSIM of the numbered studies' frames against the parent's stills | minimum 0.795, median 0.982 |
| Whole films | rendered for studies 503 and 113 only |
| Parent's own tests, unchanged `main` | 20 of 22 pass |
| Parent's own tests, local branch `windows-support` (on the [fork](https://github.com/kundan121/cpp-3d-styles/tree/windows-support)) | 22 of 22 pass |

A "pass" in the first row means a frame of the right size was written. It does not mean the whole film was rendered.

## What this does not do

It does not build the longer films in the parent's `films/` folder, and the `--control` option is not tested.
No person has judged whether the pictures or films look right.
It was run on one PC with one compiler, not on a clean Windows account or on ARM64.
The release workflow has run once (v0.1.0: 30 tests passed, 4 skipped on the runner). Rendering with `cpp3d.exe` and installing with the Scoop manifest are untested.

## Troubleshooting

| Error | Fix |
| --- | --- |
| `execvpe(/bin/bash) failed: No such file or directory` | You ran `bash run.sh`. In PowerShell `bash` starts the WSL launcher. Use `python cpp3d.py render STUDY_FOLDER`. |
| `clang++ was not found` | Put `clang++` on `PATH` or set `CPP3D_CLANG`, then run `python cpp3d.py doctor`. |
| `Incorrect RGB byte count at frame 76.` | Windows wrote the raw frame in text mode. Render with `cpp3d`, which switches stdout to binary. |
| `libunwind.dll: cannot open shared object file` | The program was built by hand. `cpp3d` links it statically. |
| `UnicodeEncodeError: 'charmap' codec can't encode character` | Run the parent's `styles.py` through `cpp3d`, for example `python cpp3d.py --parent work\cpp-3d-styles code 503`. |

## Licence and credits

MIT, see [LICENSE](LICENSE). The parent's copyright notice and licence are in [THIRD_PARTY.md](THIRD_PARTY.md).
