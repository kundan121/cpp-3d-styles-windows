# Draft pull request to petergpt/cpp-3d-styles (not sent)

**Title:** Render studies on Windows without Bash

**Text:**

On Windows the render quick-start fails. From PowerShell, `bash run.sh` starts the WSL launcher. From Git Bash, the frame is corrupted because stdout is in text mode (also reported in #5; this branch fixes it for studies built through `windows.py`, not for a manual build).

This branch adds `skills/code-to-video-cpp/scripts/windows.py`, which does the steps of `build.sh` and `run.sh` natively, and runs your `print_study.py` unchanged. No study source and no build script changes. The one edit to an existing file is two lines in `styles.py`, guarded by `sys.platform == "win32"`.

```text
python skills\code-to-video-cpp\scripts\windows.py extract 503 .\study-503
python skills\code-to-video-cpp\scripts\windows.py render .\study-503 --preview 76
```

You need a `clang++` with C++20 (tested: llvm-mingw 20261215) and FFmpeg with libx264 and ffprobe.

| Commit | Error it fixes | Cause |
| --- | --- | --- |
| 5f253f3 | `execvpe(/bin/bash) failed: No such file or directory` | No Bash |
| 496238a | `Incorrect RGB byte count at frame 76` | Text-mode stdout |
| 4ad8c63 | `libunwind.dll: cannot open shared object file` | Compiler runtime DLL; now linked statically |
| 6ea45cb | `UnicodeEncodeError ... '\u2192'` | cp1252 on redirected output |
| 1b0a541 | exit status 3221225725 | 1 MiB default stack; now 8 MiB |
| 95add2d | `redefinition of 'access'` | POSIX names in Windows headers; `-DNO_OLDNAMES` |
| 5d216b9 | `No styles.py in ...\code-to-video-cpp` | Lookup commands did not look beside the script. Also: messages name the command that was started, `--ffmpeg-dir` may name `ffmpeg.exe`, and every command on a `build.sh` line is checked |

**Tests** (`python -B -m unittest discover -s tests` on Windows, parent 839fc73): before, 22 run, 1 failure and 1 error; after, 22 run, OK. Not run on Linux or macOS.

**Studies:** 646 of 646 (630 numbered and 16 second-subject) built and drew their preview frame on one Windows 11 PC. Whole films were rendered for two studies only. The longer films in `films/` are not covered.

This change was written with AI assistance (Claude).
