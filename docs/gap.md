PARENT = petergpt/cpp-3d-styles
GAP = the render scripts assume a Mac or Linux shell (Bash, clang++, FFmpeg) and have no Windows instructions
TRACK = B

Parent commit used: 839fc738a85513fc7bd14fb36076029e3d6ac89f (2026-12-12). Created 2026-12-11. Data read 2026-12-16.

## What users ask for

**NO-GO (Step 2.2): 0 issues ask for the gap. The plan needs at least 3.**

The parent has one issue in total, open or closed:

- https://github.com/petergpt/cpp-3d-styles/issues/1 (closed): asks for a licence. It is not about Windows. The maintainer added MIT.

`gh issue list -R petergpt/cpp-3d-styles --search WORD --state all --limit 20` returned `[]` for each of: windows, Windows, install, build, ffmpeg, clang, WSL, bash, compile.

Related, not an issue: pull request #2 (closed, https://github.com/petergpt/cpp-3d-styles/pull/2) was tested by its author on Windows x64 with Visual Studio 2022. It does not ask for Windows support.

## Maintainer plans

- `gh pr list -R petergpt/cpp-3d-styles --search "windows" --state open` returned `[]`.
- Open pull requests: #3 (Claude review path, updated 2026-12-13) and #4 (parallel render with `--jobs`, updated 2026-12-13). Neither description mentions Windows. #4 edits `library/print_study.py`, which a Windows port would also edit.
- No maintainer statement that Windows support is coming: issue #1, the comment on PR #2, and the Markdown files (searched for `roadmap`, `planned`, `coming`; the hits are film text, not plans).
- Commits on `main` up to 2026-12-12 show no Windows work in their subject lines.
- Result: no NO-GO from this step.

## Reproduction

PC: Windows 11 Pro. Shell: PowerShell, as the owner uses. Commands from `docs/maintainers.md`, "Render a frame yourself". The parent asks for Bash, a C++20 compiler (`clang++`), and FFmpeg with `ffprobe` and `libx264`.

```text
PS> python3 styles.py find "rain soaked neon reflections"
#503  Wet streets at night · Cinematography · Dreamlike — ...   (3 results)
exit 0
PS> python3 styles.py show 503
(recipe printed)
exit 0
PS> python3 styles.py code 503
(entry points printed)
exit 0
PS> python3 styles.py extract 503 ./study-503
D:\new_github_repo_finding\missing-sibling\parent-cpp-3d-styles\study-503
exit 0
PS> cd study-503
PS study-503> bash run.sh --preview 76
<3>WSL (3790203 - Relay) ERROR: CreateProcessCommon:881: execvpe(/bin/bash) failed: No such file or directory
exit 1
```

**First failure:** in PowerShell, `bash` is the WSL launcher in `WindowsApps`. The default WSL distribution on this PC is `docker-desktop`, which has no `/bin/bash`.

Second try, the most favourable one, in Git Bash:

```text
$ bash run.sh --preview 76
build.sh: line 6: clang++: command not found
Traceback (most recent call last):
  File "D:\new_github_repo_finding\missing-sibling\parent-cpp-3d-styles\study-503\tools\print_study.py", line 63, in <module>
    sp.run(['bash','build.sh'],cwd=folder,env=env,check=True)
  ...
subprocess.CalledProcessError: Command '['bash', 'build.sh']' returned non-zero exit status 127.
exit 1
```

Tools on this PC: `c++`, `clang++`, `g++`, `cl`, `ffmpeg`, `ffprobe` are not on PATH. A search of drives C, D and E for compiler names (drive F was stopped before it finished) found no C++ compiler (only `tcc.exe`, a C compiler inside a Python package). Two FFmpeg builds exist off PATH: Krita's (8.0.1, no `libx264`) and `D:\studio_media\tools\ffmpeg\bin` (with `ffprobe`, `libx264`, `png` and `aac`). The second one is enough for the parent. So only a C++ compiler is missing.

Result of Step 2.4: the quick-start does not work, so no NO-GO from this step. Both failures are missing or misdirected tools. They are not yet evidence of a fault in the parent's code.

Not reproduced (read from source only, needs a compiler):

- `src/126/main.cpp:156` writes raw RGB with `fwrite` to `stdout` without setting binary mode. A native Windows C runtime would turn each byte 10 into 13 10.
- `build.sh` writes a program named `render` with no `.exe`, and `print_study.py` then starts `render` by that path.

## Licences

- `LICENSE` (root), `films/LICENSE`, `films/night-shift/LICENSE`: MIT, "Copyright (c) 2026 petergpt and contributors".
- `films/README.md` and the root `README.md`: Apple's keynote footage and audio and other third-party material are excluded. A sibling must not copy or ship them.
- No model weights are involved.
- Plan table: keep their copyright notice with any copied code; MIT for our repository. Track B is allowed. No NO-GO from this step.

## Decision

- Step 2.2, what users ask for: **fails**. 0 issues about Windows; 1 issue in total; at least 3 needed.
- Step 2.3, maintainer plans: passes. No open pull request or statement about Windows.
- Step 2.4, reproduction: passes. The quick-start fails on this PC (`bash` is the WSL launcher and fails; in Git Bash, `clang++` is missing).
- Step 2.5, spike: not run. No C++ compiler on this PC and downloads were not allowed in this run.
- Step 2.6, licences: passes. MIT; Apple footage and audio excluded.

**NO-GO**

The shortlist has no other row with five "yes" answers, so there is no next candidate. No launch deadline is set.

## Owner override (2026-12-16)

The owner was asked in chat and chose to build despite the NO-GO above. The finding does not change: 0 issues ask for Windows support.

## Update (2026-12-22)

Issue https://github.com/petergpt/cpp-3d-styles/issues/5, opened 2026-12-17 by another user, reports the Windows stdout corruption. That is 1 issue; Step 2.2 asks for at least 3. Parent main is now 21d98c1 (adds a film and docs; no file under library/ changed).
