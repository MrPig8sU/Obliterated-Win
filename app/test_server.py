"""Self-check: runtime\\python.exe app\\test_server.py  (throwaway data folder and fake models; runs no model)."""
import atexit, json, os, shutil, struct, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # the bundled runtime does not add the script folder
TMP = Path(tempfile.mkdtemp(dir=os.environ.get("TEMP")))
atexit.register(shutil.rmtree, TMP, True)  # leave nothing behind
os.environ["HERETIC_APP_DATA"] = str(TMP / "data")
import server
server._run = lambda job: time.sleep(600)  # never start Heretic in the self-check


def fake_model(folder: Path, rows=1000, cols=1000) -> Path:
    """A tiny Hugging Face style model folder: config, chat template, one safetensors header."""
    folder.mkdir(parents=True)
    (folder / "config.json").write_text(json.dumps({
        "architectures": ["Qwen3ForCausalLM"], "model_type": "qwen3", "num_hidden_layers": 28,
        "hidden_size": 2048, "max_position_embeddings": 40960, "torch_dtype": "bfloat16"}))
    (folder / "tokenizer_config.json").write_text(json.dumps({"chat_template": "{{ messages }}"}))
    header = json.dumps({"w": {"dtype": "BF16", "shape": [rows, cols], "data_offsets": [0, rows * cols * 2]}}).encode()
    (folder / "model.safetensors").write_bytes(struct.pack("<Q", len(header)) + header + b"\0" * 16)
    return folder


def job():
    return {"progress": 0.0, "phase": "", "detail": None, "trial": 0, "n_trials": 100, "trials": [],
            "baseline": {}, "eta_seconds": None, "eta_stamp": None, "batch_size": None, "output_dir": None}


# ---- output parsing, on real Heretic output lines
assert server.parse_duration("1h 45m") == 6300 and server.parse_duration("2m 1s") == 121
sample = """Loading model Qwen/Qwen3-1.7B...
Loading weights:  45%|####      | 140/311 [00:01<00:01]
Determining optimal batch size...
* Trying batch size 1... Ok (12 tokens/s)
* Chosen batch size: 128
* CUDA 0: NVIDIA GeForce RTX 3060 (12.00 GB)
Getting baseline scores...
* Baseline Refusals: 92/100
* Baseline KL divergence: 0 (by definition)
Running trial 1 of 100...
* Parameters:
  * start_layer_index = 9
  * Refusals: 6/100
  * KL divergence: 0.1362
Elapsed time: 1m 4s
Estimated remaining time: 1h 45m
Running trial 2 of 100...
Optimization finished!
Restoring model from trial 1...
Saving merged model...
Model saved to C:\\out\\qwen3-1.7b-heretic."""
j = job()
for line in sample.splitlines():
    server.apply_line(j, line, 1000.0)
assert j["batch_size"] == 128
assert j["baseline"] == {"Refusals": "92/100", "KL divergence": "0 (by definition)"}, j["baseline"]
assert j["trials"][0]["scores"] == {"Refusals": "6/100", "KL divergence": "0.1362"}, j["trials"]
assert j["eta_seconds"] == 6300 and j["trial"] == 2
assert j["chosen_trial"] == 1 and j["final_scores"]["Refusals"] == "6/100", j["final_scores"]
assert j["output_dir"] == r"C:\out\qwen3-1.7b-heretic", j["output_dir"]
assert j["progress"] == 0.99

# ---- model inspection
model = fake_model(TMP / "models" / "Qwen3-Test")
info = server.inspect_model(str(model))
assert info["ok"] and info["parameters"] == 1_000_000 and info["layers"] == 28 and info["chat_model"], info
assert info["name"] == "Qwen3-Test" and info["fits"] in ("yes", "4bit", "no")
gguf = TMP / "m.gguf"
gguf.write_bytes(b"")
assert "GGUF" in server.inspect_model(str(gguf))["error"]
assert not server.inspect_model(str(TMP / "nope"))["ok"]
assert server.inspect_model("Qwen/Qwen3-4B")["source"] == "huggingface"

# ---- API
c = server.app.test_client()
assert len(c.get("/api/presets").json) == 8
assert c.post("/api/jobs", json={"path": str(gguf)}).status_code == 400
assert c.post("/api/jobs", json={"path": str(model), "n_trials": 0}).status_code == 400
assert c.get("/").status_code == 200 and c.get("/app.js").status_code == 200

# ---- settings feed new jobs
out = str(TMP / "out")
assert c.post("/api/settings", json={"output_dir": "relative"}).status_code == 400
assert c.post("/api/settings", json={"output_dir": out, "quantization": "bnb_4bit"}).json["quantization"] == "bnb_4bit"
nj = server.new_job({"path": str(model)})
assert nj["save_dir"] == str(Path(out) / "Qwen3-Test-heretic") and nj["quantization"] == "bnb_4bit", nj["save_dir"]
c.post("/api/settings", json={"output_dir": "", "quantization": "auto"})
assert server.new_job({"path": str(model)})["save_dir"] == str(model.with_name("Qwen3-Test-heretic"))

# ---- models inside the Hugging Face cache keep their real name and never save into the cache
snap = fake_model(TMP / "hub" / "models--Qwen--Qwen3-1.7B" / "snapshots" / "abc123")
sj = server.new_job({"path": str(snap)})
assert sj["name"] == "Qwen3-1.7B" and sj["save_dir"].startswith(str(server.OUTPUTS)), sj["save_dir"]

# ---- queue order and moving (fake queued jobs, never run)
def fake_job(name):
    f = server.new_job({"path": str(model)}); f["name"] = f["model"] = name
    server.jobs.insert(0, f); return f
a, b, cc = fake_job("a"), fake_job("b"), fake_job("c")
names = lambda: [x["name"] for x in c.get("/api/jobs").json if x["status"] == "queued"]
assert names() == ["a", "b", "c"], names()
assert c.post(f"/api/jobs/{cc['id']}/move", json={"direction": "up"}).json["ok"]
assert names() == ["a", "c", "b"], names()
assert c.get("/api/jobs").json[0]["queue_position"] == 1

# ---- GGUF conversion jobs
g = server.new_job({"kind": "gguf", "path": str(model)})
assert g["kind"] == "gguf" and g["gguf_type"] == "q4_k_m", g
assert g["save_dir"] == str(model.parent / "Qwen3-Test-Q4_K_M.gguf"), g["save_dir"]
assert server._command(g)[-3:] == [str(model), g["save_dir"], "q4_k_m"]
assert c.post("/api/settings", json={"gguf_type": "q2"}).status_code == 400
assert c.post("/api/settings", json={"gguf_type": "q8_0"}).json["gguf_type"] == "q8_0"
assert server.new_job({"kind": "gguf", "path": str(model)})["save_dir"].endswith("Qwen3-Test-Q8_0.gguf")
assert c.post("/api/settings", json={"gguf_type": "q5_k_m"}).json["gguf_type"] == "q5_k_m"
assert server.new_job({"kind": "gguf", "path": str(model)})["save_dir"].endswith("Qwen3-Test-Q5_K_M.gguf")
c.post("/api/settings", json={"gguf_type": "q4_k_m"})
# big models: refuse up front when the drive can't hold the output
real_usage = server.shutil.disk_usage
server.shutil.disk_usage = lambda p: type("U", (), {"free": 1024})()
for body in ({"kind": "gguf", "path": str(model)}, {"path": str(model), "n_trials": 5}):
    try:
        server.new_job(body); raise AssertionError("disk check missed")
    except ValueError as e:
        assert "Not enough disk space" in str(e), e
server.shutil.disk_usage = real_usage
info = server.inspect_model(str(model))
assert info["ram_gb"] > 0 and info["ram_needed_gb"] >= 0, info
assert server.gpu_info()["count"] >= 0
assert server.new_job({"kind": "gguf", "path": str(snap)})["save_dir"].startswith(str(server.OUTPUTS))
for bad in ({"kind": "zip", "path": str(model)}, {"kind": "gguf", "path": "Qwen/Qwen3-4B"},
            {"kind": "gguf", "path": str(model), "gguf_type": "q2"}):
    try:
        server.new_job(bad)
        raise AssertionError(f"accepted {bad}")
    except ValueError:
        pass

gj = dict(g, started=990.0)
server.apply_line(gj, "INFO:hf-to-gguf:Loading model: Qwen3-Test", 1000.0)  # Heretic phases don't apply
assert gj["phase"] == "Waiting in queue" and gj["progress"] == 0.0, gj["phase"]
server.apply_line(gj, "PROGRESS 50.0 Step 1 of 2: converting to GGUF", 1000.0)
assert gj["progress"] == 0.5 and gj["phase"] == "Step 1 of 2: converting to GGUF" and gj["eta_seconds"] == 10.0
server.apply_line(gj, "Model saved to C:\\x\\Qwen3-Test-Q4_K_M.gguf.", 1001.0)
assert gj["output_dir"] == r"C:\x\Qwen3-Test-Q4_K_M.gguf", gj["output_dir"]

# One Heretic job and one GGUF job per model may be queued at once.
assert c.post("/api/jobs", json={"path": str(model)}).status_code == 201
assert c.post("/api/jobs", json={"path": str(model)}).status_code == 409
assert c.post("/api/jobs", json={"kind": "gguf", "path": str(model)}).status_code == 201
assert c.post("/api/jobs", json={"kind": "gguf", "path": str(model)}).status_code == 409
print("ALL OK")
