"""
gguf_convert.py <model_dir> <out_file> <q2_k|q3_k_m|q4_k_s|q4_k_m|q5_k_m|q6_k|q8_0|f16>

Turns a Hugging Face model folder into one GGUF file with llama.cpp's tools (tools\\llama.cpp, from
get_llamacpp.ps1). Echoes the tools' output for the log and prints two kinds of lines for server.py:
    PROGRESS <percent> <label>
    Model saved to <out_file>.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / "tools" / "llama.cpp"
QUANTIZE = TOOLS / "bin" / "llama-quantize.exe"
TYPES = {"q2_k": "Q2_K", "q3_k_m": "Q3_K_M", "q4_k_s": "Q4_K_S", "q4_k_m": "Q4_K_M", "q5_k_m": "Q5_K_M", "q6_k": "Q6_K", "q8_0": "Q8_0", "f16": "F16"}
ONE_STEP = ("q8_0", "f16")  # the convert script writes these directly; the rest go through llama-quantize
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# The bundled runtime ignores PYTHONPATH, so the convert script gets its folders through this bootstrap.
# llama.cpp's own gguf-py goes first so it wins over the older gguf package in the runtime.
BOOT = ("import sys, runpy; t = sys.argv.pop(1); sys.path[:0] = [t, t + r'\\gguf-py']; "
        "sys.argv[0] = t + r'\\convert_hf_to_gguf.py'; runpy.run_path(sys.argv[0], run_name='__main__')")
RE_TQDM = re.compile(r"(\d+)%\|")
RE_QUANT = re.compile(r"^\[\s*(\d+)/\s*(\d+)\]")


def progress(pct: float, label: str) -> None:
    print(f"PROGRESS {pct:.1f} {label}", flush=True)


def run(cmd: list[str], lo: float, hi: float, label: str) -> None:
    """Runs one step, mapping its own 0-100% onto lo..hi of the whole job."""
    progress(lo, label)
    last = -1
    proc = subprocess.Popen(cmd, cwd=TOOLS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                            text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    try:
        for line in proc.stdout:  # text mode splits on \r, so each tqdm update arrives as a line
            line = line.rstrip()
            if not line:
                continue
            print(line, flush=True)
            if m := RE_QUANT.match(line):
                pct = int(m[1]) * 100 // max(1, int(m[2]))
            elif (m := RE_TQDM.search(line)) and "Writing" in line:
                pct = int(m[1])
            else:
                continue
            if pct != last:
                last = pct
                progress(lo + (hi - lo) * pct / 100, label)
    finally:
        if proc.poll() is None:  # we are bailing out: stop the tool so its files can be deleted
            proc.kill()
        proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"Error: {label.lower()} failed (exit code {proc.returncode}).")


def main() -> None:
    if len(sys.argv) != 4 or sys.argv[3] not in TYPES:
        raise SystemExit(f"usage: gguf_convert.py <model_dir> <out_file> <{'|'.join(TYPES)}>")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # tool output has non-ASCII token names
    model, out, kind = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    out.parent.mkdir(parents=True, exist_ok=True)

    if not QUANTIZE.exists():  # first use on a machine where setup didn't fetch the tools
        progress(0, "Downloading GGUF tools")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "get_llamacpp.ps1")],
                       check=True, creationflags=NO_WINDOW)

    convert = [sys.executable, "-s", "-c", BOOT, str(TOOLS), str(model), "--outfile"]
    tmp = out.with_name(out.name + ".f16.tmp")
    tmp.unlink(missing_ok=True)  # left over from a cancelled run
    try:
        if kind not in ONE_STEP:
            run(convert + [str(tmp), "--outtype", "f16"], 0, 50, "Step 1 of 2: converting to GGUF")
            run([str(QUANTIZE), str(tmp), str(out), TYPES[kind]], 50, 99, f"Step 2 of 2: compressing to {TYPES[kind]}")
        else:
            run(convert + [str(out), "--outtype", kind], 0, 99, f"Converting to {TYPES[kind]} GGUF")
    except BaseException:
        out.unlink(missing_ok=True)  # never leave a half-written GGUF that looks finished
        raise
    finally:
        tmp.unlink(missing_ok=True)

    if not out.exists() or out.stat().st_size == 0:
        raise SystemExit("Error: no GGUF file was written.")
    print(f"Model saved to {out}.", flush=True)


if __name__ == "__main__":
    main()
