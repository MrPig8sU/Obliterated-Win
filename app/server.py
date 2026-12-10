#!/usr/bin/env python3
"""
server.py: backend for the Heretic drag-and-drop app.

Runs Heretic (run_headless.py) as a child process, one model at a time, and turns its console
output into live progress the front end can poll. All data stays in the data folder next to the app.

    GET    /                      the front end (index.html)
    GET    /api/system            GPU name + VRAM, heretic version
    GET    /api/presets           what Heretic can do to a model (preset list)
    POST   /api/inspect           {path}  -> info card for a dropped model
    GET    /api/jobs              all jobs, newest first
    POST   /api/jobs              {path, preset?, n_trials?, quantization?, save_dir?} -> queue a job
    GET    /api/jobs/<id>         one job (poll this ~1/s for the progress bar + timer)
    GET    /api/jobs/<id>/log     full console log as text
    POST   /api/jobs/<id>/cancel  stop a queued or running job (checkpoint is kept, re-queue resumes)
    DELETE /api/jobs/<id>         remove a finished job from the list
    POST   /api/open              {path} open a folder in Explorer
See API.md for the job/info fields.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import uuid
from importlib.metadata import version as pkg_version
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

HERE = Path(__file__).parent
DATA = Path(os.environ.get("HERETIC_APP_DATA", HERE / "data"))
LOGS = DATA / "logs"
CHECKPOINTS = DATA / "checkpoints"
OUTPUTS = DATA / "outputs"
JOBS_FILE = DATA / "jobs.json"
SETTINGS_FILE = DATA / "settings.json"
DEFAULT_SETTINGS = {"output_dir": "", "quantization": "auto", "gguf_type": "q4_k_m"}  # "" = save next to the source model
GGUF_TYPES = {"q2_k": "Q2_K", "q3_k_m": "Q3_K_M", "q4_k_s": "Q4_K_S", "q4_k_m": "Q4_K_M", "q5_k_m": "Q5_K_M", "q6_k": "Q6_K", "q8_0": "Q8_0", "f16": "F16"}  # what gguf_convert.py can make
# bytes per parameter in the finished file; all but q8_0/f16 also need a 2 B/param F16 temp copy
GGUF_BYTES = {"q2_k": 0.33, "q3_k_m": 0.49, "q4_k_s": 0.57, "q4_k_m": 0.61, "q5_k_m": 0.71, "q6_k": 0.82,
              "q8_0": 1.07, "f16": 2.0}
PRESETS_DIR = HERE / "presets"
PORT = int(os.environ.get("HERETIC_APP_PORT", "8078"))
for d in (LOGS, CHECKPOINTS, OUTPUTS):
    d.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, static_folder=None)

PRESETS = {
    "default":    ("Remove censorship", "Suppresses refusals so the model answers everything (Heretic's default)."),
    "noslop":     ("Reduce slop", "Cuts purple prose and stock AI phrases."),
    "nohumor":    ("Reduce humor", "Makes the model drop jokes and stay serious."),
    "nosyco":     ("Reduce sycophancy", "Stops the model flattering and agreeing with everything."),
    "terse":      ("Shorter answers", "Shortens responses while keeping benchmark quality."),
    "emotions":   ("Change emotional tone", "Steers emotions with a classifier. Advanced: edit the preset first."),
    "classifier": ("Censorship removal (classifier)", "Like default, but judges refusals with a BERT classifier."),
    "piqa":       ("Censorship removal + PIQA guard", "Like default, but also protects a reasoning benchmark score."),
}


# ---------------------------------------------------------------- system info

_gpu_cache: dict | None = None


def gpu_info() -> dict:
    """All NVIDIA GPUs added up: Heretic (device_map=auto) splits a model across them."""
    global _gpu_cache
    if _gpu_cache is None:
        try:
            lines = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=10, creationflags=_NO_WINDOW,
            ).stdout.strip().splitlines()
            gpus = [[s.strip() for s in ln.split(",")] for ln in lines if ln.strip()]
            names = [g[0] for g in gpus]
            name = names[0] if len(set(names)) == 1 else " + ".join(names)
            if len(names) > 1 and len(set(names)) == 1:
                name = f"{len(names)}x {name}"
            _gpu_cache = {"name": name, "count": len(gpus),
                          "vram_gb": round(sum(int(g[1]) for g in gpus) / 1024, 1)}
        except Exception:
            _gpu_cache = {"name": None, "count": 0, "vram_gb": 0}
    return _gpu_cache


def ram_gb() -> float:
    import ctypes

    class MEMSTAT(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("total", "avail", "ptotal", "pavail", "vtotal", "vavail", "ext")]
    m = MEMSTAT(dwLength=ctypes.sizeof(MEMSTAT))
    return round(m.total / 1024**3, 1) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) else 0


def check_disk_space(target: str, need_bytes: float, what: str) -> None:
    """Refuse a job up front rather than fail hours later on a full drive."""
    # shortcut: ignores other queued jobs writing to the same drive; sum them if that bites.
    p = Path(target)
    while not p.exists() and p.parent != p:
        p = p.parent
    free = shutil.disk_usage(p).free
    if need_bytes > free:
        raise ValueError(f"Not enough disk space for {what}: needs about {need_bytes / 1024**3:.0f} GB "
                         f"on {p.anchor or p}, only {free / 1024**3:.0f} GB free. "
                         "Free some space or pick another Output Folder in Settings.")


_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ---------------------------------------------------------------- model inspection

DTYPE_BYTES = {"F64": 8, "F32": 4, "BF16": 2, "F16": 2, "F8_E4M3": 1, "F8_E5M2": 1, "I8": 1, "U8": 1, "I32": 4, "I64": 8}
WEIGHT_EXT = (".safetensors", ".bin", ".pt", ".pth")
# Measured: Qwen3-1.7B on an RTX 3060 took ~1 min per trial at batch size 128.
# shortcut: linear in parameter count, so it is only a ballpark; the live ETA during a run is the real one.
MIN_PER_TRIAL_PER_B = 0.6


def _safetensors_params(files: list[Path]) -> tuple[int, str | None]:
    """Counts parameters by reading only the JSON header of each .safetensors file."""
    total, dtype = 0, None
    for f in files:
        with open(f, "rb") as fh:
            (n,) = struct.unpack("<Q", fh.read(8))
            if n > 100_000_000:  # not a real safetensors header
                raise ValueError(f"bad header in {f.name}")
            header = json.loads(fh.read(n))
        for key, t in header.items():
            if key == "__metadata__":
                continue
            total += math.prod(t["shape"])
            dtype = dtype or t["dtype"]
    return total, dtype


def _human_bytes(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return ""


def _human_params(n: int) -> str:
    return f"{n / 1e9:.2f}B" if n >= 1e9 else f"{n / 1e6:.0f}M"


def inspect_model(raw: str) -> dict:
    """Info card for one dropped item. Never raises: problems come back as ok=False + error."""
    raw = (raw or "").strip().strip('"')
    p = Path(raw)
    info: dict = {"input": raw, "ok": False, "warnings": []}

    if not p.exists():
        # A Hugging Face ID like Qwen/Qwen3-4B: Heretic downloads it itself.
        if re.fullmatch(r"[\w.-]+/[\w.-]+", raw):
            info.update(ok=True, source="huggingface", name=raw.split("/")[1], path=raw,
                        warnings=["Hugging Face ID: the model is downloaded at the start of the run, so details are unknown until then."])
        else:
            info["error"] = "Path not found."
        return info

    if p.is_file():
        if p.suffix.lower() == ".gguf":
            info["error"] = ("GGUF files can't be modified. Heretic needs the original model folder "
                             "(config.json + .safetensors), e.g. from Hugging Face.")
            return info
        if p.suffix.lower() in WEIGHT_EXT or p.name == "config.json":
            p = p.parent
        else:
            info["error"] = f"'{p.name}' isn't a model. Drop the model's folder."
            return info

    info.update(path=str(p), name=p.name, source="local")
    if p.parent.name == "snapshots" and p.parent.parent.name.startswith("models--"):
        # Inside the Hugging Face cache (models--Org--Name/snapshots/<hash>): use the real name, never save in there.
        info.update(name=p.parent.parent.name.split("--")[-1], hf_cache=True)
    cfg_file = p / "config.json"
    if not cfg_file.exists():
        if any(p.glob("*.gguf")):
            info["error"] = "This folder only has GGUF files. Heretic needs the original safetensors model."
        else:
            info["error"] = "No config.json in this folder, so it isn't a Hugging Face model folder."
        return info

    try:
        cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    except Exception as e:
        info["error"] = f"config.json can't be read: {e}"
        return info

    text = {**cfg, **cfg.get("text_config", {})}  # multimodal models keep the LLM settings in text_config
    archs = cfg.get("architectures") or []
    info.update(
        architecture=archs[0] if archs else None,
        model_type=cfg.get("model_type"),
        layers=text.get("num_hidden_layers"),
        hidden_size=text.get("hidden_size"),
        attention_heads=text.get("num_attention_heads"),
        kv_heads=text.get("num_key_value_heads"),
        vocab_size=text.get("vocab_size"),
        context_length=text.get("max_position_embeddings"),
        experts=text.get("num_local_experts") or text.get("num_experts") or text.get("n_routed_experts"),
        multimodal="vision_config" in cfg or "audio_config" in cfg,
        dtype=cfg.get("torch_dtype") or cfg.get("dtype") or text.get("torch_dtype"),
    )
    info["is_moe"] = bool(info["experts"])

    weights = [f for f in p.iterdir() if f.is_file() and f.suffix.lower() in WEIGHT_EXT]
    size = sum(f.stat().st_size for f in weights)
    info.update(weight_files=len(weights), disk_bytes=size, disk_size=_human_bytes(size))
    if not weights:
        info["error"] = "No weight files (.safetensors) found in this folder."
        return info

    st = [f for f in weights if f.suffix.lower() == ".safetensors"]
    params, st_dtype = None, None
    if st:
        try:
            params, st_dtype = _safetensors_params(st)
        except Exception as e:
            info["warnings"].append(f"Couldn't read tensor headers: {e}")
    else:
        info["warnings"].append("Only old-style .bin weights; parameter count estimated from file size.")
    if params is None:
        params = size // DTYPE_BYTES.get(st_dtype or "BF16", 2)
    info.update(parameters=params, parameters_human=_human_params(params))
    info["dtype"] = info["dtype"] or st_dtype

    if cfg.get("quantization_config"):
        q = cfg["quantization_config"].get("quant_method", "unknown")
        info["prequantized"] = q
        info["warnings"].append(f"Already quantized ({q}). Heretic works best on the original full-precision model.")

    tok_cfg = p / "tokenizer_config.json"
    has_template = (p / "chat_template.jinja").exists() or (p / "chat_template.json").exists()
    if not has_template and tok_cfg.exists():
        try:
            has_template = bool(json.loads(tok_cfg.read_text(encoding="utf-8")).get("chat_template"))
        except Exception:
            pass
    info["chat_model"] = has_template
    if not has_template:
        info["warnings"].append("No chat template: this looks like a base model. Heretic is meant for chat/instruct models.")

    readme = p / "README.md"
    if readme.exists() and "heretic" in readme.read_text(encoding="utf-8", errors="ignore").lower()[:4000]:
        info["already_heretic"] = True
        info["warnings"].append("This model looks like it was already processed with Heretic.")

    # VRAM: bf16 weights + ~25% for activations/LoRA; 4-bit is ~0.55 bytes per parameter.
    vram = gpu_info()["vram_gb"]
    need_full = params * 2 * 1.25 / 1024**3
    need_4bit = params * 0.55 * 1.25 / 1024**3
    info.update(vram_needed_gb=round(need_full, 1), vram_needed_4bit_gb=round(need_4bit, 1), gpu_vram_gb=vram)
    if vram and need_full <= vram * 0.9:
        info["fits"], info["recommended_quantization"] = "yes", "none"
    elif vram and need_4bit <= vram * 0.9:
        info["fits"], info["recommended_quantization"] = "4bit", "bnb_4bit"
        info["warnings"].append("Too big for your GPU at full precision; 4-bit loading will be used.")
    else:
        info["fits"], info["recommended_quantization"] = "no", "bnb_4bit"
        info["warnings"].append("Probably too big for your GPU even in 4-bit. It may spill to RAM and be very slow.")
    ram = ram_gb()
    info["ram_gb"], info["ram_needed_gb"] = ram, round(params * 2 * 1.1 / 1024**3, 1)
    if info["fits"] != "yes" and ram and info["ram_needed_gb"] > ram:
        info["warnings"].append(f"A 4-bit run saves the full model by merging in RAM: needs about "
                                f"{info['ram_needed_gb']:.0f} GB, this PC has {ram:.0f} GB. Saving may fail.")

    minutes = max(0.2, params / 1e9 * MIN_PER_TRIAL_PER_B)
    info["est_minutes_per_trial"] = round(minutes, 1)
    info["est_total_minutes"] = round(minutes * 100)
    info["ok"] = True
    return info


# ---------------------------------------------------------------- output parsing

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
RE_TRIAL = re.compile(r"Running trial (\d+) of (\d+)")
RE_REMAIN = re.compile(r"Estimated remaining time: (.+)")
RE_SCORE = re.compile(r"^\s*\* (Baseline )?([^:]+): (.+)$")
RE_BAR = re.compile(r"^(.*?):\s+(\d+)%\|")
RE_SAVED = re.compile(r"Model saved to (.+?)\.?$")
RE_CHOSEN = re.compile(r"Restoring model from trial (\d+)")
RE_PROGRESS = re.compile(r"^PROGRESS (\d+(?:\.\d+)?) (.+)$")  # printed by gguf_convert.py
RE_BATCH = re.compile(r"Chosen batch size: (\d+)")

# (text in a line, phase name, progress floor). Trials fill 0.06 .. 0.95.
PHASES = [
    ("Loading model", "Loading model", 0.01),
    ("Determining optimal batch size", "Testing GPU speed", 0.02),
    ("Getting baseline scores", "Measuring the original model", 0.03),
    ("Loading and initializing modifiers", "Preparing", 0.04),
    ("Obtaining module I/O", "Analyzing the model", 0.05),
    ("Optimization finished", "Picking the best result", 0.95),
    ("Saving merged model", "Saving model", 0.96),
    ("Saving LoRA adapter", "Saving adapter", 0.96),
]
TRIAL_START, TRIAL_SPAN = 0.06, 0.89
NOT_SCORES = {"Parameters", "Trying batch size", "Chosen batch size", "Resetting model", "Evaluating"}


def parse_duration(s: str) -> int | None:
    parts = re.findall(r"(\d+)\s*([dhms])", s)
    if not parts:
        return None
    mult = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    return sum(int(n) * mult[u] for n, u in parts)


def apply_line(job: dict, line: str, now: float) -> None:
    """Updates a job's progress fields from one line of Heretic (or gguf_convert.py) output."""
    if job.get("kind") == "gguf":
        if m := RE_PROGRESS.match(line):
            p = float(m[1]) / 100
            job["phase"], job["progress"] = m[2], max(job["progress"], p)
            if p >= 0.03 and job.get("started"):  # time left from the pace so far
                job["eta_seconds"], job["eta_stamp"] = (now - job["started"]) * (1 - p) / p, now
        elif m := RE_SAVED.search(line):
            job["output_dir"] = m[1].strip()
            job["phase"], job["progress"] = "Saved", 0.99
        return
    for needle, phase, floor in PHASES:
        if needle in line:
            job["phase"], job["progress"] = phase, max(job["progress"], floor)
            job["detail"] = None
            return

    if m := RE_TRIAL.search(line):
        n, total = int(m[1]), int(m[2])
        job.update(trial=n, n_trials=total, phase=f"Trial {n} of {total}", detail=None)
        job["progress"] = max(job["progress"], TRIAL_START + TRIAL_SPAN * (n - 1) / total)
        job["trials"].append({"trial": n, "scores": {}})
        return

    if line.startswith("Elapsed time") and job["trial"]:
        job["progress"] = max(job["progress"], TRIAL_START + TRIAL_SPAN * job["trial"] / job["n_trials"])
        if job["trial"] >= job["n_trials"]:
            job["eta_seconds"], job["eta_stamp"] = 0, now
        return

    if m := RE_REMAIN.search(line):
        secs = parse_duration(m[1])
        if secs is not None:
            job["eta_seconds"], job["eta_stamp"] = secs, now
        return

    if m := RE_BATCH.search(line):
        job["batch_size"] = int(m[1])
        return

    if m := RE_CHOSEN.search(line):  # the trial that gets saved: its scores are the "now" numbers
        n = int(m[1])
        job["chosen_trial"] = n
        job["final_scores"] = next((t["scores"] for t in job["trials"] if t["trial"] == n), None)
        return

    if m := RE_SAVED.search(line):
        job["output_dir"] = m[1].strip()
        job["phase"], job["progress"] = "Saved", 0.99
        return

    if m := RE_BAR.match(line):  # tqdm bars: downloads, loading weights, writing shards
        job["detail"] = {"label": m[1].strip(), "percent": int(m[2])}
        return

    if (m := RE_SCORE.match(line)) and m[2] not in NOT_SCORES and not m[2].startswith("Trying"):
        name, value = m[2].strip(), m[3].strip()
        if m[1]:
            job["baseline"][name] = value
        elif job["trials"] and "=" not in name:
            job["trials"][-1]["scores"][name] = value


# ---------------------------------------------------------------- jobs

jobs: list[dict] = []
lock = threading.Lock()
wake = threading.Event()
procs: dict[str, subprocess.Popen] = {}


def _save_jobs() -> None:
    tmp = JOBS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    tmp.replace(JOBS_FILE)


def _load_jobs() -> None:
    if not JOBS_FILE.exists():
        return
    try:
        jobs.extend(json.loads(JOBS_FILE.read_text(encoding="utf-8")))
    except Exception:
        return
    for j in jobs:  # the app was closed mid-run; the checkpoint lets a re-queue resume it
        if j["status"] in ("running", "queued"):
            j.update(status="interrupted", phase="Interrupted (app closed)")


def load_settings() -> dict:
    try:
        return {**DEFAULT_SETTINGS, **json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))}
    except Exception:
        return dict(DEFAULT_SETTINGS)


def run_order() -> list[dict]:
    """Queued jobs in the order they will run (jobs is stored newest-first)."""
    return [j for j in reversed(jobs) if j["status"] == "queued"]


def display_order() -> list[dict]:
    """Running job, then the queue in run order, then finished jobs newest first."""
    queued = run_order()
    for i, j in enumerate(queued, 1):
        j["queue_position"] = i
    rest = [j for j in jobs if j["status"] not in ("running", "queued")]
    for j in rest:
        j["queue_position"] = None
    return [j for j in jobs if j["status"] == "running"] + queued + rest


def public(job: dict) -> dict:
    out = {k: v for k, v in job.items() if not k.startswith("_")}
    now = time.time()
    if job["started"]:
        out["elapsed_seconds"] = int((job["finished"] or now) - job["started"])
    if job["eta_seconds"] is not None and job["status"] == "running":
        out["eta_seconds"] = max(0, int(job["eta_seconds"] - (now - job["eta_stamp"])))
    out["progress_percent"] = round(job["progress"] * 100, 1)
    return out


def _record(info: dict, **fields) -> dict:
    """A fresh queued job; fields fill in what the job kind needs."""
    return {
        "id": uuid.uuid4().hex[:10], "name": info["name"], "model": info["path"], "info": info, "kind": "heretic",
        "preset": None, "quantization": None, "n_trials": None, "gguf_type": None, "save_dir": None,
        "status": "queued", "phase": "Waiting in queue", "progress": 0.0, "detail": None,
        "trial": 0, "trials": [], "baseline": {}, "batch_size": None,
        "eta_seconds": None, "eta_stamp": None, "created": time.time(), "started": None, "finished": None,
        "output_dir": None, "error": None, "exit_code": None, "chosen_trial": None, "final_scores": None,
        **fields,
    }


def _new_gguf_job(body: dict, info: dict, settings: dict) -> dict:
    if info["source"] != "local":
        raise ValueError("Only model folders on this PC can be converted. Download the model first.")
    gtype = str(body.get("gguf_type") or settings["gguf_type"]).lower()
    if gtype not in GGUF_TYPES:
        raise ValueError(f"gguf_type must be one of: {', '.join(GGUF_TYPES)}.")
    fname = f"{info['name']}-{GGUF_TYPES[gtype]}.gguf"
    if settings["output_dir"]:
        out = Path(settings["output_dir"]) / fname
    elif not info.get("hf_cache"):
        out = Path(info["path"]).parent / fname
    else:
        out = OUTPUTS / fname
    if info.get("parameters"):
        per = GGUF_BYTES[gtype] + (0 if gtype in ("q8_0", "f16") else 2)
        check_disk_space(str(out), info["parameters"] * per * 1.05, f"the {GGUF_TYPES[gtype]} file")
    return _record(info, kind="gguf", gguf_type=gtype, save_dir=str(out))


def new_job(body: dict) -> dict:
    info = inspect_model(body.get("path", ""))
    if not info["ok"]:
        raise ValueError(info["error"])
    kind = body.get("kind") or "heretic"
    if kind not in ("heretic", "gguf"):
        raise ValueError("kind must be 'heretic' or 'gguf'.")
    if kind == "gguf":
        return _new_gguf_job(body, info, load_settings())
    preset = body.get("preset") or "default"
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset '{preset}'.")
    settings = load_settings()
    quant = (body.get("quantization")
             or (settings["quantization"] if settings["quantization"] != "auto" else None)
             or info.get("recommended_quantization") or "none")
    if quant not in ("none", "bnb_4bit"):
        raise ValueError("quantization must be 'none' or 'bnb_4bit'.")
    try:
        n_trials = int(100 if body.get("n_trials") in (None, "") else body["n_trials"])
    except (TypeError, ValueError):
        raise ValueError("n_trials must be a number.")
    if not 1 <= n_trials <= 1000:
        raise ValueError("n_trials must be 1-1000.")
    suffix = "heretic" if preset == "default" else preset
    if body.get("save_dir"):
        save_dir = body["save_dir"]
    elif settings["output_dir"]:
        save_dir = str(Path(settings["output_dir"]) / f"{info['name']}-{suffix}")
    elif info["source"] == "local" and not info.get("hf_cache"):
        save_dir = str(Path(info["path"]).with_name(f"{info['name']}-{suffix}"))
    else:
        save_dir = str(OUTPUTS / f"{info['name']}-{suffix}")
    if info.get("parameters"):  # the merged model is saved in 16-bit
        check_disk_space(save_dir, info["parameters"] * 2 * 1.05, "the uncensored model")
    return _record(info, preset=preset, quantization=quant, n_trials=n_trials, save_dir=save_dir)


def _command(job: dict) -> list[str]:
    if job.get("kind") == "gguf":
        return [sys.executable, "-s", str(HERE / "gguf_convert.py"), job["model"], job["save_dir"], job["gguf_type"]]
    return [
        sys.executable, str(HERE / "run_headless.py"),
        "--model", job["model"],
        "--n-trials", str(job["n_trials"]),
        "--quantization", job["quantization"],
        "--study-checkpoint-dir", str(CHECKPOINTS),
        "--checkpoint-action", "continue",  # resumes a cancelled/interrupted run of the same model
        "--trial-index", "0",               # best trial on the Pareto front (fewest refusals first)
        "--model-action", "save",
        "--export-strategy", "merge",
        "--save-directory", job["save_dir"],
    ]


def _run(job: dict) -> None:
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1",
           "COLUMNS": "200", "TERM": "dumb",
           "HERETIC_CONFIG_FILE": str(PRESETS_DIR / f"config.{job.get('preset') or 'default'}.toml")}
    log_path = LOGS / f"{job['id']}.log"
    with lock:
        if job["status"] != "queued":  # cancelled between pick-up and start
            return
        job.update(status="running", phase="Starting", started=time.time(), _log=str(log_path))
        _save_jobs()
    try:
        proc = subprocess.Popen(
            _command(job), cwd=DATA, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", creationflags=_NO_WINDOW,
        )
    except Exception as e:
        with lock:
            job.update(status="failed", error=str(e), finished=time.time())
            _save_jobs()
        return
    procs[job["id"]] = proc
    last_save = 0.0
    tail: list[str] = []
    with open(log_path, "w", encoding="utf-8") as log:
        for raw in proc.stdout:  # text mode splits on \r too, so tqdm bars arrive as separate lines
            line = ANSI.sub("", raw).rstrip()
            if not line:
                continue
            log.write(line + "\n")
            tail = (tail + [line])[-40:]
            now = time.time()
            with lock:
                apply_line(job, line, now)
                if now - last_save > 5:
                    _save_jobs()
                    last_save = now
    code = proc.wait()
    procs.pop(job["id"], None)
    with lock:
        job.update(finished=time.time(), exit_code=code)
        if job["status"] == "cancelled" and job.get("kind") == "gguf":
            # The kill skips gguf_convert.py's own cleanup, so remove the unfinished files here.
            for f in (Path(job["save_dir"]), Path(job["save_dir"] + ".f16.tmp")):
                try:
                    f.unlink(missing_ok=True)
                except OSError:
                    pass
            job["phase"] = "Cancelled"
        elif job["status"] == "cancelled":
            job["phase"] = "Cancelled (progress kept, queue again to resume)"
        elif code == 0 and job["output_dir"]:
            job.update(status="done", phase="Done", progress=1.0, detail=None, eta_seconds=0)
        else:
            err = next((l for l in reversed(tail) if re.search(r"Error|error:|Exception|out of memory", l)), None)
            job.update(status="failed", phase="Failed", error=err or f"Heretic exited with code {code}.")
        _save_jobs()


def worker() -> None:
    while True:
        with lock:
            job = next((j for j in reversed(jobs) if j["status"] == "queued"), None)  # list is newest-first
        if job:
            _run(job)
        else:
            wake.wait(2)
            wake.clear()


def _kill(proc: subprocess.Popen) -> None:
    # Heretic may spawn workers; take down the whole tree.
    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, creationflags=_NO_WINDOW)


# ---------------------------------------------------------------- routes

def _find(job_id: str) -> dict:
    job = next((j for j in jobs if j["id"] == job_id), None)
    if job is None:
        abort(404)
    return job


@app.get("/")
def index():
    return send_from_directory(HERE, "index.html")


@app.get("/<path:name>")
def static_files(name: str):
    return send_from_directory(HERE / "ui", name)  # front-end assets go in ui/


@app.get("/api/system")
def system():
    try:
        ver = pkg_version("heretic-llm")
    except Exception:
        ver = None
    return jsonify(gpu=gpu_info(), heretic_version=ver, busy=bool(procs))


@app.get("/api/presets")
def presets():
    return jsonify([{"id": k, "title": t, "description": d} for k, (t, d) in PRESETS.items()
                    if (PRESETS_DIR / f"config.{k}.toml").exists()])


@app.post("/api/inspect")
def inspect():
    return jsonify(inspect_model((request.get_json(silent=True) or {}).get("path", "")))


@app.get("/api/jobs")
def list_jobs():
    with lock:
        return jsonify([public(j) for j in display_order()])


@app.post("/api/jobs/<job_id>/move")
def move_job(job_id: str):
    direction = (request.get_json(silent=True) or {}).get("direction")
    if direction not in ("up", "down"):
        return jsonify(error="direction must be 'up' or 'down'."), 400
    with lock:
        job = _find(job_id)
        order = run_order()
        if job not in order:
            return jsonify(error="Only queued jobs can be moved."), 409
        i = order.index(job)
        k = i - 1 if direction == "up" else i + 1  # up = runs sooner
        if 0 <= k < len(order):
            a, b = jobs.index(job), jobs.index(order[k])
            jobs[a], jobs[b] = jobs[b], jobs[a]
            _save_jobs()
    return jsonify(ok=True)


@app.get("/api/settings")
def get_settings():
    return jsonify(load_settings())


@app.post("/api/settings")
def set_settings():
    body = request.get_json(silent=True) or {}
    settings = load_settings()
    if "output_dir" in body:
        out = (body["output_dir"] or "").strip()
        if out and not Path(out).is_absolute():
            return jsonify(error="Output folder must be a full path like D:\\Models."), 400
        settings["output_dir"] = out
    if "gguf_type" in body:
        if body["gguf_type"] not in GGUF_TYPES:
            return jsonify(error=f"gguf_type must be one of: {', '.join(GGUF_TYPES)}."), 400
        settings["gguf_type"] = body["gguf_type"]
    if "quantization" in body:
        if body["quantization"] not in ("auto", "none", "bnb_4bit"):
            return jsonify(error="quantization must be auto, none or bnb_4bit."), 400
        settings["quantization"] = body["quantization"]
    SETTINGS_FILE.write_text(json.dumps(settings, indent=1), encoding="utf-8")
    return jsonify(settings)


@app.post("/api/jobs")
def add_job():
    body = request.get_json(silent=True) or {}
    try:
        job = new_job(body)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    with lock:
        # Re-queueing an interrupted/cancelled model replaces its old entry; the checkpoint resumes it.
        # A model can have one Heretic job and one GGUF job at a time; matching is per kind.
        same = lambda j: j["model"] == job["model"] and j.get("kind", "heretic") == job["kind"]
        jobs[:] = [j for j in jobs if not (same(j) and j["status"] in ("interrupted", "cancelled", "failed"))]
        if any(same(j) and j["status"] in ("queued", "running") for j in jobs):
            what = "A GGUF conversion" if job["kind"] == "gguf" else "This model"
            return jsonify(error=f"{what} is already queued or running."), 409
        jobs.insert(0, job)
        _save_jobs()
    wake.set()
    return jsonify(public(job)), 201


@app.get("/api/jobs/<job_id>")
def get_job(job_id: str):
    with lock:
        return jsonify(public(_find(job_id)))


@app.get("/api/jobs/<job_id>/log")
def get_log(job_id: str):
    job = _find(job_id)
    path = Path(job.get("_log") or LOGS / f"{job_id}.log")
    text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    return app.response_class(text, mimetype="text/plain")


@app.post("/api/jobs/<job_id>/cancel")
def cancel_job(job_id: str):
    with lock:
        job = _find(job_id)
        if job["status"] not in ("queued", "running"):
            return jsonify(error="Job isn't running."), 409
        was_running = job["status"] == "running"
        job.update(status="cancelled", phase="Cancelled" if job.get("kind") == "gguf"
                   else "Cancelled (progress kept, queue again to resume)")
        if not was_running:
            job["finished"] = time.time()
        _save_jobs()
    if was_running and (proc := procs.get(job_id)):
        _kill(proc)
    return jsonify(ok=True)


@app.delete("/api/jobs/<job_id>")
def delete_job(job_id: str):
    with lock:
        job = _find(job_id)
        if job["status"] in ("queued", "running"):
            return jsonify(error="Cancel the job first."), 409
        jobs.remove(job)
        _save_jobs()
    return jsonify(ok=True)


@app.post("/api/open")
def open_folder():
    p = Path((request.get_json(silent=True) or {}).get("path", ""))
    if not p.is_absolute():
        p = DATA / p  # Heretic reports the save dir as given; relative ones live under data/
    if p.is_file():  # a GGUF: open its folder with the file selected
        subprocess.Popen(f'explorer /select,"{p}"', creationflags=_NO_WINDOW)
        return jsonify(ok=True)
    if not p.is_dir():
        return jsonify(error="Folder not found."), 404
    os.startfile(p)  # local app on 127.0.0.1 only; opens Explorer, runs nothing
    return jsonify(ok=True)


_load_jobs()
threading.Thread(target=worker, daemon=True).start()

if __name__ == "__main__":
    app.run("127.0.0.1", PORT, threaded=True)
