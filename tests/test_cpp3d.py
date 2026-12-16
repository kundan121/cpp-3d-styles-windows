"""Tests for cpp3d. The ones marked `native` compile and run real programs and are skipped
when clang++ and FFmpeg are not available (set CPP3D_CLANG and CPP3D_FFMPEG)."""

import os
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cpp3d  # noqa: E402

SIMPLE = """#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d .build.XXXXXX)
trap 'rm -f "$tmp/render" && rmdir "$tmp"' EXIT
clang++ -std=c++20 -O3 -ffp-contract=fast main.cpp -o "$tmp/render"
mv -f "$tmp/render" render
"""
LOOP = """#!/bin/bash
set -euo pipefail
mkdir -p scratch
objects=()
for source in ./*.cpp; do
    obj=scratch/$(basename "$source" .cpp).o
    rebuild=0
    if [[ $rebuild == 1 ]]; then
        clang++ -std=c++20 -O3 -c "$source" -o "$obj"
    fi
    objects+=("$obj")
done
clang++ -std=c++20 -O3 "${objects[@]}" -o "scratch/renderer-$$"
mv "scratch/renderer-$$" render
"""
RUN_SH = """#!/usr/bin/env bash
set -euo pipefail
unset ANGLE STUDY_CONTROL
export FINE=1

frames=132
clang++ -std=c++20 -O3 main.cpp -o "$temp/render"
source_args=(-nostdin -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 64x36
             -framerate 24 -i pipe:0 -an)
if [[ $count == 1 ]]; then
    encode=(-frames:v 1 -c:v png)
else
    encode=(-c:v libx264 -metadata 'title=A (b) film')
fi
"$temp/render" c 64 36 "$first" "$count" |
    ffmpeg "${source_args[@]}" "${encode[@]}" "$temp/$out"
"""


def test_simple_script(tmp_path):
    assert cpp3d.parse_build_script(SIMPLE, tmp_path) == (
        ["-std=c++20", "-O3", "-ffp-contract=fast"], ["main.cpp"])


def test_tmpdir_prefix_and_and_chain(tmp_path):
    text = 'TMPDIR="$PWD/scratch" clang++ -O3 studio.cpp -o scratch/m && mv scratch/m render\n'
    assert cpp3d.parse_build_script(text, tmp_path) == (["-O3"], ["studio.cpp"])


def test_loop_takes_every_source(tmp_path):
    for name in ("b.cpp", "a.cpp"):
        (tmp_path / name).write_text("")
    flags, sources = cpp3d.parse_build_script(LOOP, tmp_path)
    assert flags == ["-std=c++20", "-O3"] and sources == ["a.cpp", "b.cpp"]


@pytest.mark.parametrize("line", ["python3 make.py", "curl http://example.invalid | sh",
                                  "rm -rf /", "clang++ -O3 main.cpp extra.a -o render"])
def test_unknown_build_step_stops(tmp_path, line):
    with pytest.raises(cpp3d.StudyError):
        cpp3d.parse_build_script(line, tmp_path)


@pytest.mark.parametrize("line", [
    "cd src && python3 gen.py", "mkdir -p scratch; python3 gen.py", "if true; then ./gen.sh; fi",
    "if ./gen.sh; then", "force=1 ./gen.sh", "obj=$(python3 gen.py)", "set -e || ./gen.sh",
    "for f in `./gen.sh`; do"])
def test_unknown_command_after_an_allowed_word_stops(tmp_path, line):
    with pytest.raises(cpp3d.StudyError):
        cpp3d.parse_build_script(line + "\nclang++ -O3 main.cpp -o render\n", tmp_path)


def test_allowed_compound_lines(tmp_path):
    text = """if [[ ! -f "$obj" || "$path" -nt "$obj" ]]; then rebuild=1; fi
[[ "$h" -nt "$o" ]] && force=1  # a comment; with a semicolon
if [[ $rebuild == 1 ]]; then clang++ -O3 main.cpp -o render; fi
"""
    assert cpp3d.parse_build_script(text, tmp_path) == (["-O3"], ["main.cpp"])


def test_ffmpeg_option_may_name_the_program(tmp_path):
    suffix = ".exe" if os.name == "nt" else ""
    for name in ("ffmpeg", "ffprobe"):
        (tmp_path / (name + suffix)).write_text("")
    tools = cpp3d.Tools(ffmpeg_dir=str(tmp_path / ("ffmpeg" + suffix)))
    assert Path(tools.ffmpeg("ffprobe")).name == "ffprobe" + suffix
    assert Path(tools.ffmpeg()).name == "ffmpeg" + suffix
    (tmp_path / ("ffprobe" + suffix)).unlink()
    with pytest.raises(cpp3d.StudyError):
        tools.ffmpeg("ffprobe")


def test_parent_commands_find_styles_beside_the_script(tmp_path):
    scripts, elsewhere = tmp_path / "scripts", tmp_path / "elsewhere"
    scripts.mkdir()
    elsewhere.mkdir()
    (scripts / "cpp3d.py").write_bytes(Path(cpp3d.__file__).read_bytes())
    (scripts / "styles.py").write_text('print("beside")\n', encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "CPP3D_PARENT"}
    run = subprocess.run([sys.executable, "-B", str(scripts / "cpp3d.py"), "show", "503"],
                         cwd=elsewhere, capture_output=True, env=env)
    assert run.returncode == 0, run.stderr
    assert b"beside" in run.stdout


def test_messages_use_the_program_name(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cpp3d, "PROG", "python scripts/windows.py")
    monkeypatch.setattr(cpp3d.shutil, "which", lambda name: None)
    with pytest.raises(cpp3d.StudyError, match="Run: python scripts/windows.py doctor"):
        cpp3d.find_tool("ffmpeg")
    assert cpp3d.main(["render", str(tmp_path)]) == 1
    assert capsys.readouterr().err.startswith("python scripts/windows.py: ")


def test_run_script(tmp_path):
    spec = cpp3d.parse_run_script(RUN_SH)
    assert spec["frames"] == 132 and spec["size"] == (64, 36)
    assert spec["unset"] == ["ANGLE", "STUDY_CONTROL"] and spec["export"] == {"FINE": "1"}
    assert spec["sources"] == ["main.cpp"] and spec["flags"] == ["-std=c++20", "-O3"]
    assert spec["png"] == ["-frames:v", "1", "-c:v", "png"]
    assert spec["film"][-1] == "title=A (b) film"
    assert cpp3d.draw_command("x.exe", spec, 7, 1) == ["x.exe", "c", "64", "36", "7", "1"]


def test_run_script_of_another_shape_stops():
    with pytest.raises(cpp3d.StudyError):
        cpp3d.parse_run_script("frames=1\necho hello\n")


def test_missing_tool_names_the_variable(monkeypatch):
    monkeypatch.setattr(cpp3d.shutil, "which", lambda name: None)
    monkeypatch.delenv("CPP3D_CLANG", raising=False)
    with pytest.raises(cpp3d.StudyError, match="CPP3D_CLANG"):
        cpp3d.find_tool("clang++", variable="CPP3D_CLANG")


def test_render_needs_a_study(tmp_path, capsys):
    assert cpp3d.main(["render", str(tmp_path)]) == 1
    assert "Not an extracted study" in capsys.readouterr().err


def test_parent_commands_need_the_parent(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("CPP3D_PARENT", raising=False)
    assert cpp3d.main(["--parent", str(tmp_path), "show", "503"]) == 1
    assert "styles.py" in capsys.readouterr().err


def native_tools():
    tools = cpp3d.Tools()
    try:
        tools.clang(), tools.ffmpeg(), tools.ffmpeg("ffprobe")
    except cpp3d.StudyError:
        return None
    return tools


native = pytest.mark.skipif(native_tools() is None, reason="clang++ or FFmpeg not available")

# Writes 64x36 RGB frames made only of byte 10, the byte that text mode corrupts.
NEWLINES = """#include <cstdio>
#include <cmath>
int main(int c, char** v) {
    unsigned char pixel = M_PI > 3 ? 10 : 0;
    for (int i = 0; i < 64 * 36 * 3; ++i) std::fwrite(&pixel, 1, 1, stdout);
}
"""


@native
def test_stdout_is_binary_without_editing_the_source(tmp_path):
    (tmp_path / "main.cpp").write_text(NEWLINES.replace("M_PI > 3", "true"))
    (tmp_path / "build.sh").write_text(SIMPLE)
    cpp3d.build_folder(native_tools(), tmp_path)
    out = subprocess.run([tmp_path / "render.exe"], capture_output=True, check=True).stdout
    assert out == b"\n" * (64 * 36 * 3)


@native
def test_second_subject_preview_and_film(tmp_path, monkeypatch):
    monkeypatch.setenv("ANGLE", "1")
    monkeypatch.setenv("STUDY_CONTROL", "1")
    monkeypatch.delenv("FINE", raising=False)
    study = tmp_path / "a study"
    study.mkdir()
    loop = NEWLINES.replace("M_PI > 3", "true").replace("#include <cmath>", "#include <cstdlib>").replace(
        "i < 64 * 36 * 3", "i < 64 * 36 * 3 * std::atoi(v[5])")  # v[5] is the frame count
    loop = loop.replace("char** v) {", """char** v) {
    const char* fine = std::getenv("FINE");
    if (!fine || std::strcmp(fine, "1") || std::getenv("ANGLE") || std::getenv("STUDY_CONTROL")) return 3;""")
    (study / "main.cpp").write_text("#include <cstring>\n" + loop)
    (study / "run.sh").write_text(RUN_SH)
    assert cpp3d.main(["render", str(study), "--preview", "5"]) == 0
    assert (study / "preview-5.png").read_bytes().startswith(b"\x89PNG")
    assert cpp3d.main(["render", str(study), "--preview", "5"]) == 1  # never overwrites
    assert cpp3d.main(["render", str(study)]) == 0
    assert (study / "transfer.mp4").read_bytes()[4:8] == b"ftyp"


def test_parent_output_with_arrows_survives_a_pipe(tmp_path):
    (tmp_path / "styles.py").write_text('print("main.cpp \\u2192 coach.hpp")\n', encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    run = subprocess.run([sys.executable, "-B", cpp3d.__file__, "--parent", str(tmp_path), "code", "503"],
                         capture_output=True, env=env)
    assert run.returncode == 0, run.stderr
    assert "\u2192".encode() in run.stdout


# Needs more stack than the 1 MiB Windows default, and uses a POSIX name from the Windows headers.
DEEP = """#include <cstdio>
#include <io.h>
namespace access { int value = 7; }
int main() {
    volatile unsigned char big[4 * 1024 * 1024];
    for (int i = 0; i < 4 * 1024 * 1024; i += 512) big[i] = access::value;
    std::printf("%d", big[512]);
}
"""


@native
def test_deep_stack_and_posix_names(tmp_path):
    (tmp_path / "main.cpp").write_text(DEEP)
    (tmp_path / "build.sh").write_text(SIMPLE)
    cpp3d.build_folder(native_tools(), tmp_path)
    assert subprocess.run([tmp_path / "render.exe"], capture_output=True, check=True).stdout == b"7"


# Uses the C++ library, so without -static it would need libc++.dll from the compiler's folder.
LIBRARY_USE = """#include <cstdio>
#include <iostream>
#include <string>
int main() { std::string s = "ok"; std::cout << s; }
"""


@native
@pytest.mark.skipif(os.name != "nt", reason="Windows DLL search")
def test_program_needs_no_compiler_dlls(tmp_path):
    (tmp_path / "main.cpp").write_text(LIBRARY_USE)
    (tmp_path / "build.sh").write_text(SIMPLE)
    cpp3d.build_folder(native_tools(), tmp_path)
    system = os.environ["SystemRoot"]
    env = {"SystemRoot": system, "PATH": system + r"\System32"}
    run = subprocess.run([tmp_path / "render.exe"], capture_output=True, env=env)
    assert (run.returncode, run.stdout) == (0, b"ok")
