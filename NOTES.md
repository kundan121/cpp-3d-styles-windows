# Notes

- 2026-12-16 | Step 2.1 | Folder created, git init, NOTES.md, docs/sources.md, docs/gap.md.
- 2026-12-16 | Step 2.2 | NO-GO: 1 issue in total (licence), 0 about Windows; at least 3 needed. Searched windows, install, build, ffmpeg, clang, WSL, bash, compile. Box not ticked.
- 2026-12-16 | Step 2.3 | No open PR about Windows, no maintainer plan found. No NO-GO. Ticked.
- 2026-12-16 | Step 2.4 | Quick-start reproduced. PowerShell: bash is the WSL launcher and fails with execvpe(/bin/bash). Git Bash: clang++ not found. Parent cloned to ../parent-cpp-3d-styles (commit 839fc73); extract wrote study-503 there. Ticked.
- 2026-12-16 | Step 2.6 | MIT; Apple footage and audio excluded. No NO-GO. Ticked.
- 2026-12-16 | Step 2.5 | WAITING FOR OWNER: the render command needs clang++ and none was found on drives C, D, E (search of F stopped unfinished). No downloads made. Spike not run, no success claimed.
- 2026-12-16 | Step 2.7 | NO-GO (Step 2.2: 0 Windows issues, 3 needed). First NO-GO result; no other candidate in the shortlist.
- 2026-12-16 | Step 2.5 | Spike passed (from Git Bash). Details below. Ticked.

## Step 2.5 spike log (2026-12-16)

Tools, added to PATH only inside each command: llvm-mingw 20261215 ucrt x86_64 (clang 23.1.8, `../tools/llvm/.../bin`) and `D:\studio_media\tools\ffmpeg\bin`. Study extracted with `python styles.py extract 503` (parent 839fc73) into `work/study-503` (ignored by git).

1. Git Bash, unchanged source: `bash run.sh --preview 76` -> `Incorrect RGB byte count at frame 76.` exit 1 (32 s with build).
2. Extensionless `render`: did NOT fail. The build produced `src/126/render.exe`; `mv "$tmp/render" render` and Python starting `.../render` both worked.
3. `./render.exe a 1024 576 76 1 > raw76.bin` in a shell without llvm `bin` on PATH: `error while loading shared libraries: libunwind.dll: cannot open shared object file` exit 127.
4. Same with llvm `bin` on PATH: 1774561 bytes, expected 1769472; 5089 extra, 5089 CRLF pairs, 0 bare LF. The text-mode stdout corruption is real.
5. Fix, `src/126/main.cpp` only (extracted copy):

   ```cpp
   // after #include <cstring>
   #ifdef _WIN32
   #include <fcntl.h>
   #include <io.h>
   #endif
   // first statement of main()
   #ifdef _WIN32
    _setmode(_fileno(stdout),_O_BINARY);
   #endif
   ```
6. `bash run.sh --preview 76` -> `src\126\scratch\c-076.png`, exit 0, 19 s with build. PNG 1024x576 rgb24, 1004347 bytes. Raw output now exactly 1769472 bytes. Picture opened: a recognisable scene, not garbage (quality is for the owner to judge).
7. `bash run.sh --start 72 --frames 24 --output short.mp4 --title "Windows spike"` -> exit 0, 72 s with build. h264, 1024x576, yuv420p, bt709, 24/1, 24 frames, 1.000000 s, 1765906 bytes, sha256 b60be07826dc925d3f0f300c537b969d504811d1d31dfea80530ea3ef765ff23.
8. PowerShell, fixed source: `python tools\print_study.py 126c --preview 76` -> exit 1. `bash` is `WindowsApps\bash.exe` (WSL): `execvpe(/bin/bash) failed: No such file or directory`, then `CalledProcessError: Command '['bash', 'build.sh']' returned non-zero exit status 1.` NOT fixed: success is from Git Bash only.

Not tested: the full 144-frame render, `--solo` (needs the same stdout fix in the user's own program), other studies, other compilers.
- 2026-12-16 | Step B1 | Every error recorded in docs/gap.md and the spike has a cause (table below). Two have no matching row in the plan's table; they are in plan/OWNER_QUEUE.md for information. Ticked.

## Step B1: causes

| Error | Cause | Plan table row | Fix |
| --- | --- | --- | --- |
| `execvpe(/bin/bash) failed: No such file or directory` (PowerShell) | run.sh and build.sh are Bash scripts; `bash` is the WSL launcher | `bash`, `.sh` | Build from Python without Bash |
| `build.sh: line 6: clang++: command not found` | No C++ compiler installed | A native build needs a compiler | Users edit and compile C++, so a compiler stays required; the tool says which one is missing |
| `Incorrect RGB byte count at frame 76.` | Windows opens stdout in text mode and writes each byte 10 as 13 10 | none | Set stdout to binary mode |
| `libunwind.dll: cannot open shared object file` | llvm-mingw links its runtime as a DLL from its own bin folder | none | Link statically (tested) |
| `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'` (`styles.py code 503` into a pipe; found by the parent's tests) | A redirected stdout uses cp1252 | `cp1252`, `charmap` | Print UTF-8 on Windows |
| `returned non-zero exit status 3221225725` (studies 168, 175, 182, 189; found by the sweep) | Stack overflow: 1 MiB default stack on Windows, 8 MiB on Linux and macOS | none | Link with an 8 MiB stack |
| `redefinition of 'access' as different kind of symbol` (studies 196, 203, 210, 217; found by the sweep) | The Windows C headers declare the POSIX name `access` | none | Compile with `-DNO_OLDNAMES` |
- 2026-12-16 | Step B2 | WAITING FOR OWNER: the fork is the owner's. The fixes are on the local branch `windows-support` of ../parent-cpp-3d-styles (6 commits, one per error, head 95add2d). Quick-start runs to the end from PowerShell through cpp3d (not `bash run.sh`). Not ticked.
- 2026-12-16 | Step B3 | Parent tests on Windows: main 22 run, 1 failure, 1 error; windows-support 22 run, OK. No CI in the parent, so no CI change. Linux not measured; zero Windows failures on the branch. See docs/proof.md. Ticked.
- 2026-12-16 | Sweep | 646/646 studies built and drew a preview frame (SSIM min 0.795, median 0.982 against 630 stills). Whole films: 2 studies.
- 2026-12-16 | Step B4 | WAITING FOR OWNER: docs/upstream-pr.md drafted; opening the pull request is the owner's.
- 2026-12-16 | Step B5 | WAITING FOR OWNER: .github/workflows/release.yml written, NOT run (PyInstaller not installed here; needs fork and public repository).
- 2026-12-16 | Step B6 | WAITING FOR OWNER: bucket/cpp3d.json written with placeholders YOU and SHA256_FROM_THE_WORKFLOW_LOG; not installable or tested yet. Field names checked (docs/sources.md).
- 2026-12-16 | Step B7 | BLOCKED BY Step B6 (needs a published release) and the owner's clean machine.
- 2026-12-16 | Step 4.1 | Proof re-run on fresh local clones: parent tests, sibling tests (16 passed), sweep 646/646 with identical SSIM, films. Counts match; run times differ by more than 10% (other load on the PC; cause not established). Ticked.
- 2026-12-16 | Step 4.2 | README.md and THIRD_PARTY.md written; LICENSE (MIT) already added, answer taken from START.md. Picture is a text transcript (docs/terminal.txt), not a screen recording. Ticked.
- 2026-12-16 | Step 4.4 | docs/upstream-comment.md drafted, not posted. No issue asks for Windows support and the parent's README has no community list. Ticked.
- 2026-12-16 | Step 5.1 | Clock check (`radar.py check petergpt/cpp-3d-styles`, 00:34 UTC): age 4.3 days of 21; parent created 2026-12-11T16:31:45Z, so the 21-day deadline is 2027-01-01T16:31:45Z. 1961 stars. Supply for the windows and installer gaps: 0, so no difference sentence is needed. A repository search also showed cpp3d-render-farm and cpp-3d-styles-viewer, 0 stars each. Ticked.
- 2026-12-16 | Step 5.2 | Drafts in docs/launch/ (hn.md, community.md, short.md), not posted. Script check: no number in them is missing from docs/proof.md; title 77 characters, first comment 115 words, community post 150 words, short post under 280. The parent's README names no community and the parent has Discussions off, so the venue is left to the owner. Ticked.
- 2026-12-16 | Step 5.3 | WAITING FOR OWNER: publishing and posting are the owner's. Nothing was published or posted.
- 2026-12-16 | Step 5.4 | BLOCKED BY Step 5.3 (14 days of upkeep of a launched repository). Day-0 reading of the parent: latest release v1.0.0, newest commit 839fc73 (the pinned one).
- 2026-12-16 | Step 5.5 | BLOCKED BY Step 5.3 (needs seven days of stars and traffic).
- 2026-12-16 | Definition of done | Not met, box left unticked. Re-run today: radar 8 passed, cpp3d 16 passed (with the compiler and FFmpeg on PATH; 13 passed, 3 skipped without). True: radar tests; shortlist starts with PARENT, GAP, TRACK; proof from a clean clone with date and parent commit; README and draft numbers are in proof.md; README independent and credits; THIRD_PARTY.md and LICENSE; no weights or unlicensed code in tracked files. False: gap.md does not end with GO (NO-GO, overruled by the owner; Step 2.7); Phase 3B exit check not passed (Step B7); not launched (Step 5.3); no 14 days of checks or day-7 review (Steps 5.4, 5.5).
- 2026-12-16 | Review fixes | 8 confirmed findings fixed in cpp3d.py and in windows-support (5d216b9): ffmpeg.exe as --ffmpeg-dir, styles.py beside the script, command names and affiliation wording in the branch file, hidden build.sh commands, tests for -static and export/unset, "paths shortened". cpp3d tests 34 passed; parent tests on windows-support 22 run, OK.
- 2026-12-16 | Step B5 | release.yml still builds from the fork, as PLAN.md line 772 says. Added before the build: the cpp3d tests and tools/release_check.py (tag equals v+VERSION; the fork's windows.py equals cpp3d.py except docstring and PROG line). NOT run on GitHub. Push the updated windows-support branch before pushing a tag.

2026-12-22 Published at the owner's request: repository, fork branch windows-support and release v0.1.0 (run 51125316953: 30 passed, 4 skipped; zip sha256 52167df1b33683f3f6c9588510d2e727a99e1b6779ebf01193e0e81dcf42f9dd). No pull request, comment or post.
