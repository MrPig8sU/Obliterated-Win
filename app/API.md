# Heretic app backend API

Install layout: Obliterated.lnk, app\, runtime\ (Python + heretic + torch, built by setup.bat), data\.

Server: `http://127.0.0.1:8078` (same origin as the page, so plain `fetch("/api/...")`).
Front-end files: `index.html` at the root, other assets in `ui/` (served at `/<name>`).

## Window hooks (pywebview)
- **Drag and drop:** the app catches drops on the whole window and calls `window.hereticDropped(paths)`
  with an array of full paths. Define that function in the page.
- **Browse buttons:** `await window.pywebview.api.pick_model_folder()` and `pick_save_folder()` return a path or `null`.

## Endpoints
| Method | Path | Body | Returns |
|---|---|---|---|
| GET | /api/system | | `{gpu:{name, count, vram_gb (all GPUs added up)}, heretic_version, busy}` |
| GET | /api/presets | | `[{id, title, description}]` |
| POST | /api/inspect | `{path}` | model info card (below) |
| GET | /api/jobs | | jobs in display order: running, then queue in run order, then finished newest first |
| POST | /api/jobs | `{path, preset?, n_trials?, quantization?, save_dir?}` or `{kind: "gguf", path, gguf_type?}` | the job, or `{error}` with 400/409 |
| GET | /api/jobs/:id | | one job |
| GET | /api/jobs/:id/log | | plain-text console log |
| POST | /api/jobs/:id/cancel | | `{ok}` |
| DELETE | /api/jobs/:id | | `{ok}` (finished jobs only) |
| POST | /api/jobs/:id/move | `{direction: "up"\|"down"}` | `{ok}`; up = runs sooner (queued jobs only) |
| GET | /api/settings | | `{output_dir, quantization, gguf_type}` |
| POST | /api/settings | `{output_dir?, quantization?, gguf_type?}` | saved settings, or `{error}` |
| POST | /api/open | `{path}` | opens the folder in Explorer (for a file: its folder, with the file selected) |

Settings (saved in data/settings.json): `output_dir` "" means next to the source model, otherwise a full path;
models are saved there as `<model>-heretic`. Models dropped from the Hugging Face cache save to data\outputs instead. `quantization` is "auto" (picked from VRAM), "none" or "bnb_4bit".
For the 4-bit switch: on = "bnb_4bit", off = "auto" (a too-big model still gets 4-bit, it can't load otherwise).
Values sent with POST /api/jobs override the settings.

Defaults when starting a job: preset `default` (remove censorship), 100 trials, quantization picked from VRAM,
output folder next to the source model named `<model>-heretic`. Only one job runs at a time; the rest queue.
A cancelled or interrupted job resumes from its checkpoint when queued again.

## Model info (`/api/inspect`)
Always has `ok`, `input`, `warnings` (list of plain sentences to show). When `ok` is false, show `error`.
When ok: `name, path, source ("local"|"huggingface"), architecture, model_type, parameters, parameters_human,
layers, hidden_size, attention_heads, kv_heads, vocab_size, context_length, dtype, experts, is_moe, multimodal,
chat_model, prequantized?, already_heretic?, weight_files, disk_bytes, disk_size, gpu_vram_gb, ram_gb, ram_needed_gb, vram_needed_gb,
vram_needed_4bit_gb, fits ("yes"|"4bit"|"no"), recommended_quantization, est_minutes_per_trial, est_total_minutes`.
Hugging Face IDs (e.g. `Qwen/Qwen3-4B`) only get `name, path, source`.

## GGUF jobs
`kind: "gguf"` converts a local model folder with app/gguf_convert.py (llama.cpp tools in tools\llama.cpp).
`gguf_type` is one of q2_k, q3_k_m, q4_k_s, q4_k_m, q5_k_m, q6_k, q8_0, f16 (default from settings). The file goes next to the model folder as
`<name>-<TYPE>.gguf`, or into `output_dir`. A model may have one Heretic job and one GGUF job queued at once.
GGUF jobs report `phase`, `progress_percent`, `elapsed_seconds`, `eta_seconds` and `output_dir` (the .gguf path);
the trial and score fields stay empty. Cancelling deletes the unfinished file.

## Job
`id, kind ("heretic"|"gguf"), name, model, info, preset, quantization, n_trials, gguf_type, save_dir, created, started, finished`
- `status`: queued, running, done, failed, cancelled, interrupted
- `phase`: plain text for the status line ("Loading model", "Trial 12 of 100", "Saving model", "Done")
- `progress_percent`: 0-100 for the main loading bar
- `detail`: `{label, percent}` or null, a sub-bar for downloads / loading weights / writing files
- `elapsed_seconds`: timer, counts while running
- `eta_seconds`: time left (counts down between updates; null until the first trial finishes)
- `trial`, `trials`: `[{trial, scores:{"Refusals":"6/100","KL divergence":"0.1362"}}]`, `baseline`: original model's scores
- `queue_position`: 1 = next to run (queued jobs), else null
- `chosen_trial`, `final_scores`: the trial that was saved and its scores, for the "78/100 → 4/100" line on completed jobs.
  Score values are strings like "6/100" or "0.1362"; use `parseFloat` for charts and percentages.
- `batch_size`, `output_dir` (set once saved), `error`, `exit_code`

Poll `/api/jobs` about once a second.
