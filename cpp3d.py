#!/usr/bin/env python3
"""Build and render studies of petergpt/cpp-3d-styles on Windows, without Bash.

Community tool, not affiliated with the parent project. It copies none of the parent's
code: it reads the build scripts of a study you extracted and does their steps natively.
"""

import argparse
import base64  # noqa: F401  (the parent's scripts need it inside a frozen build)
import os
from pathlib import Path
import re
import runpy
import shlex
import shutil
import sqlite3  # noqa: F401  (same reason)
import subprocess
import sys
import tempfile
import unicodedata  # noqa: F401  (same reason)
import zipfile  # noqa: F401  (same reason)

VERSION = "0.1.0"
PROG = "cpp3d"  # the command that messages tell the user to run
PARENT_COMMANDS = ("find", "show", "related", "code", "extract", "sample", "facets")
SCRIPT_NAMES = ("print_study.py", "render.py")

# Windows opens stdout in text mode and writes every byte 10 as 13 10, which corrupts raw
# frames. This file is compiled next to the study, so no study source has to change.
BINARY_STDOUT = """#ifdef _WIN32
#include <cstdio>
#include <fcntl.h>
#include <io.h>
namespace { struct BinaryStdout { BinaryStdout() { _setmode(_fileno(stdout), _O_BINARY); } } binary_stdout; }
#endif
"""
# -static: the program must not need DLLs from the compiler's folder at run time.
# -Wl,--stack: Linux and macOS give a program 8 MiB of stack, Windows 1 MiB by default.
# -DNO_OLDNAMES: the Windows headers must not declare POSIX names such as access().
WINDOWS_FLAGS = ["-static", "-Wl,--stack,8388608", "-DNO_OLDNAMES"]

# Every command found in the parent's build.sh files. Each command on a line is checked, and
# anything else stops the build, so that a new kind of build step is never skipped without a word.
SCRIPT_WORDS = re.compile(r"(set |cd |mkdir |mv |trap |for |done$|fi$|\[\[ |clang\+\+ )")
# Quoted text, [[ ]] tests and comments are kept whole; group 1 separates two commands.
SCRIPT_PARTS = re.compile(r"""'[^']*'|"[^"]*"|\\.|\[\[.*?\]\]|(?<!\S)#.*|(;|&&|\|\||\||&)|.""")
# What may stand in front of a command: keywords and settings of the parent's own variables.
SCRIPT_PREFIX = re.compile(
    r"""(?:(?:if|then|do|export)(?:\s+|$)|(?:TMPDIR|tmp|force|rebuild|obj|o|objects)\+?="""
    r"""(?:\([^()]*\)|"[^"]*"|'[^']*'|[^\s"'()])*(?:\s+|$))*""")
# The only programs the parent's build.sh files run inside $( ).
SUBSTITUTIONS = ("dirname", "basename", "mktemp", "awk")

_run = subprocess.run


class StudyError(Exception):
    pass


def find_tool(name, explicit=None, variable=None):
    """Return the full path of a tool, from an option, an environment variable or PATH."""
    choice = explicit or (os.environ.get(variable) if variable else None)
    if choice:
        path = Path(choice)
        if path.is_dir():
            path = path / (name + (".exe" if os.name == "nt" else ""))
        if not path.is_file():
            raise StudyError(f"{name}: no such file: {path}")
        return str(path.resolve())
    found = shutil.which(name)
    if not found:
        hint = f" or set {variable}" if variable else ""
        raise StudyError(f"{name} was not found. Put it on PATH{hint}. Run: {PROG} doctor")
    return found


class Tools:
    def __init__(self, clang=None, ffmpeg_dir=None):
        self.clang_option = clang
        self.ffmpeg_dir = ffmpeg_dir or os.environ.get("CPP3D_FFMPEG")

    def clang(self):
        return find_tool("clang++", self.clang_option, "CPP3D_CLANG")

    def ffmpeg(self, name="ffmpeg"):
        folder = self.ffmpeg_dir
        if folder and Path(folder).is_file():  # a program was named: look for this one beside it
            folder = Path(folder).parent
        return find_tool(name, folder)


def script_commands(line):
    """Split one line of a build.sh into its commands, or return None if it hides one."""
    parts, start = [], 0
    for found in SCRIPT_PARTS.finditer(line):
        if found[0].startswith("#"):
            line = line[: found.start()]
            break
        if found[1]:
            parts.append(line[start : found.start()])
            start = found.end()
    parts.append(line[start:])
    if "`" in line or any(n not in SUBSTITUTIONS for n in re.findall(r"\$\(\s*([^\s()]*)", line)):
        return None
    commands = []
    for part in parts:
        part = re.sub(r"\$\([^()]*\)", "X", part.strip())  # the programs were checked above
        command = part[SCRIPT_PREFIX.match(part).end() :]
        if command and not SCRIPT_WORDS.match(command):
            return None
        commands.append(command)
    return commands


def parse_build_script(text, folder):
    """Return (compiler flags, source file names) for one of the parent's build.sh files."""
    flags, sources, every_source = [], [], False
    for line in text.splitlines():
        commands = script_commands(line.strip())
        if commands is None:
            raise StudyError(f"Unsupported build step in {folder / 'build.sh'}: {line.strip()}")
        for command in commands:
            if not command.startswith("clang++ "):
                continue
            words = shlex.split(command)[1:]
            skip = False
            named = []
            for word in words:
                if skip:
                    skip = False
                elif word == "-o":
                    skip = True
                elif word.startswith("-"):
                    if word != "-c" and word not in flags:
                        flags.append(word)
                elif word.endswith(".cpp"):
                    named.append(word)
                elif word in ("$source", "$f"):
                    every_source = True
                elif not (word.endswith(".o") or word == "${objects[@]}"):
                    raise StudyError(f"Unsupported compiler argument in {folder / 'build.sh'}: {word}")
            sources += [n for n in named if n not in sources]
    if every_source:
        sources = sorted(p.name for p in folder.glob("*.cpp"))
    if not sources:
        raise StudyError(f"No C++ source found in {folder / 'build.sh'}")
    return flags, sources


def compile_program(tools, flags, sources, output, cwd):
    """Compile sources into output (.exe), with binary stdout linked in."""
    with tempfile.TemporaryDirectory(prefix="cpp3d-") as temp:
        shim = Path(temp) / "binary_stdout.cpp"
        shim.write_text(BINARY_STDOUT, encoding="utf-8")
        command = [tools.clang(), *flags, *WINDOWS_FLAGS, *map(str, sources), str(shim), "-o", str(output)]
        if _run(command, cwd=cwd).returncode:
            raise StudyError(f"The C++ build failed in {cwd}")


def build_folder(tools, folder):
    """Do what build.sh does: make folder/render.exe."""
    folder = Path(folder)
    flags, sources = parse_build_script((folder / "build.sh").read_text(encoding="utf-8"), folder)
    (folder / "scratch").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder, prefix=".build-") as temp:
        output = Path(temp) / "render.exe"
        compile_program(tools, flags, sources, output, folder)
        os.replace(output, folder / "render.exe")


def make_runner(tools):
    """A replacement for subprocess.run while the parent's render script is running."""

    def run(command, *args, **kwargs):
        if isinstance(command, (list, tuple)) and command:
            name = command[0]
            if list(command) == ["bash", "build.sh"]:
                build_folder(tools, kwargs["cwd"])
                return subprocess.CompletedProcess(command, 0)
            if name == "clang++":  # the --solo build
                rest = list(command[1:])
                at = rest.index("-o")
                output = rest[at + 1]
                del rest[at : at + 2]
                sources = [w for w in rest if w.endswith((".cpp", ".cc", ".cxx"))]
                flags = [w for w in rest if w not in sources]
                compile_program(tools, flags, sources, output + ".exe", kwargs.get("cwd"))
                return subprocess.CompletedProcess(command, 0)
            if name in ("ffmpeg", "ffprobe"):
                command = [tools.ffmpeg(name), *command[1:]]
        return _run(command, *args, **kwargs)

    return run


def run_python(script, arguments, runner=None):
    """Run one of the parent's Python scripts in this process."""
    saved = sys.argv, subprocess.run, sys.dont_write_bytecode
    sys.argv = [str(script), *arguments]
    sys.dont_write_bytecode = True
    if runner:
        subprocess.run = runner
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as error:
        if isinstance(error.code, str):
            print(error.code, file=sys.stderr)
            return 1
        return error.code or 0
    finally:
        sys.argv, subprocess.run, sys.dont_write_bytecode = saved
    return 0


def parse_run_script(text):
    """Read a second-subject run.sh: what to unset, how to compile, draw and encode."""
    def array(name):
        return [shlex.split(body.replace("\n", " ")) for body in
                re.findall(rf"^\s*{name}=\((.*?)\)[ \t]*$", text, re.M | re.S)]

    frames = re.search(r"^frames=(\d+)$", text, re.M)
    compiles = re.findall(r"^clang\+\+ (.*)$", text, re.M)
    draw = re.search(r'^"\$temp/render" (.*?)\s*\|\s*$', text, re.M)
    source, encode = array("source_args"), array("encode")
    if not (frames and len(compiles) == 1 and draw and len(source) == 1 and len(encode) == 2):
        raise StudyError("This run.sh does not have the expected shape.")
    words = shlex.split(compiles[0])
    at = words.index("-o")
    del words[at : at + 2]
    sources = [w for w in words if w.endswith(".cpp")]
    size = source[0][source[0].index("-s") + 1]
    width, height = map(int, size.split("x"))
    unset = re.search(r"^unset (.*)$", text, re.M)
    return {
        "frames": int(frames[1]),
        "unset": unset[1].split() if unset else [],
        "export": dict(re.findall(r"^export (\w+)=(\w*)$", text, re.M)),
        "flags": [w for w in words if w not in sources],
        "sources": sources,
        "draw": shlex.split(draw[1]),
        "size": (width, height),
        "source_args": source[0],
        "png": encode[0],
        "film": encode[1],
    }


def draw_command(exe, spec, first, count):
    values = {"$first": str(first), "$count": str(count)}
    words = [values.get(w, w) for w in spec["draw"]]
    if any("$" in w for w in words):
        raise StudyError(f"Unsupported variable in run.sh: {words}")
    return [str(exe), *words]


def render_second(tools, folder, arguments):
    """Do what a second-subject run.sh does."""
    spec = parse_run_script((folder / "run.sh").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(prog=f"{PROG} render")
    parser.add_argument("--preview", type=int, help=f"One frame, 0 to {spec['frames'] - 1}")
    args = parser.parse_args(arguments)
    if args.preview is not None and not 0 <= args.preview < spec["frames"]:
        parser.error(f"--preview must be 0 to {spec['frames'] - 1}")
    preview = args.preview is not None
    first, count = (args.preview, 1) if preview else (0, spec["frames"])
    out = folder / (f"preview-{first}.png" if preview else "transfer.mp4")
    if out.exists() or out.is_symlink():
        raise StudyError(f"Move {out} or choose a fresh folder before rendering.")
    env = {k: v for k, v in os.environ.items() if k.upper() not in spec["unset"]}
    env.update(spec["export"])
    ffmpeg = tools.ffmpeg()
    width, height = spec["size"]
    with tempfile.TemporaryDirectory(dir=folder, prefix=".render-") as temp:
        exe = Path(temp) / "render.exe"
        compile_program(tools, spec["flags"], spec["sources"], exe, folder)
        result = Path(temp) / out.name
        encode = [ffmpeg, *spec["source_args"], *(spec["png"] if preview else spec["film"]), str(result)]
        command = draw_command(exe, spec, first, count)
        if preview:
            drawn = _run(command, cwd=folder, env=env, stdout=subprocess.PIPE)
            if drawn.returncode or len(drawn.stdout) != width * height * 3:
                raise StudyError(f"Frame {first}: exit {drawn.returncode}, {len(drawn.stdout)} bytes, "
                                 f"expected {width * height * 3}.")
            if _run(encode, input=drawn.stdout, env=env).returncode:
                raise StudyError("FFmpeg failed.")
        else:
            with subprocess.Popen(command, cwd=folder, env=env, stdout=subprocess.PIPE) as renderer:
                try:
                    encoded = _run(encode, stdin=renderer.stdout, env=env)
                finally:
                    renderer.stdout.close()
                if renderer.wait() or encoded.returncode:
                    raise StudyError(f"Render failed. C++ {renderer.returncode}, FFmpeg {encoded.returncode}.")
            probe = _run([tools.ffmpeg("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=nb_frames", "-of", "default=nw=1:nk=1", str(result)],
                         capture_output=True, text=True, check=True)
            if probe.stdout.strip() != str(count):
                raise StudyError("Incomplete film")
        os.replace(result, out)
    print(out)
    return 0


def render(tools, study, arguments):
    study = Path(study).resolve()
    for name in SCRIPT_NAMES:
        script = study / "tools" / name
        if script.is_file():
            code = re.search(r"python3 tools/\S+ (\d{2,3}[a-d])\b",
                             (study / "run.sh").read_text(encoding="utf-8"))
            if not code:
                raise StudyError(f"No study code in {study / 'run.sh'}")
            return run_python(script, [code[1], *arguments], make_runner(tools))
    if (study / "run.sh").is_file():
        return render_second(tools, study, arguments)
    raise StudyError(f"Not an extracted study (no run.sh): {study}")


def parent_folder(explicit=None):
    choice = explicit or os.environ.get("CPP3D_PARENT")
    path = Path(choice or os.getcwd())
    if not choice and not (path / "styles.py").is_file():
        beside = Path(__file__).resolve().parent  # in the parent's scripts folder
        if (beside / "styles.py").is_file():
            return beside
    if not (path / "styles.py").is_file():
        raise StudyError(f"No styles.py in {path}. Clone petergpt/cpp-3d-styles, then use --parent "
                         "or set CPP3D_PARENT to that folder.")
    return path.resolve()


def doctor(tools):
    """Report what is present and what is missing."""
    missing = 0
    for label, get in [("clang++", tools.clang), ("ffmpeg", tools.ffmpeg),
                       ("ffprobe", lambda: tools.ffmpeg("ffprobe"))]:
        try:
            print(f"ok      {label}: {get()}")
        except StudyError as error:
            missing += 1
            print(f"MISSING {label}: {error}")
    try:
        encoders = _run([tools.ffmpeg(), "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        if "libx264" not in encoders:
            missing += 1
            print("MISSING libx264: this FFmpeg cannot encode H.264 with libx264")
        else:
            print("ok      libx264")
    except StudyError:
        pass
    return 1 if missing else 0


def utf8_output():
    """Windows gives a redirected stdout the ANSI code page, which cannot print the parent's arrows."""
    if sys.platform == "win32":
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8")


def main(argv=None):
    utf8_output()
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog=PROG, description=__doc__.splitlines()[0],
        epilog="Commands: doctor | render STUDY_FOLDER [--preview N ...] | "
               + " | ".join(PARENT_COMMANDS) + " (these run the parent's styles.py)")
    parser.add_argument("--version", action="version", version=f"{PROG} {VERSION}")
    parser.add_argument("--clang", help="clang++.exe or its folder (or set CPP3D_CLANG)")
    parser.add_argument("--ffmpeg-dir", help="Folder with ffmpeg and ffprobe (or set CPP3D_FFMPEG)")
    parser.add_argument("--parent", help="The cpp-3d-styles checkout (or set CPP3D_PARENT)")
    parser.add_argument("command", choices=["doctor", "render", *PARENT_COMMANDS])
    parser.add_argument("rest", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    tools = Tools(args.clang, args.ffmpeg_dir)
    try:
        if args.command == "doctor":
            return doctor(tools)
        if args.command == "render":
            if not args.rest or args.rest[0].startswith("-"):
                parser.error(f"usage: {PROG} render STUDY_FOLDER [options]")
            return render(tools, args.rest[0], args.rest[1:])
        return run_python(parent_folder(args.parent) / "styles.py", [args.command, *args.rest])
    except (StudyError, subprocess.CalledProcessError) as error:
        print(f"{PROG}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
