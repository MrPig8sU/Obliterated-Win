# Obliterated

A drag-and-drop Windows app for [Heretic](https://github.com/p-e-w/heretic), the training-free tool that
removes censorship from language models (and can also reduce slop, humor, sycophancy or response length).

Drop a model folder on the window, check its info card, press **Start**. Obliterated runs Heretic in the
background and shows a progress bar, elapsed time, time left and the refusal score of every trial.
When it finishes, the modified model is saved as a normal Hugging Face model folder.

![Obliterated](docs/screenshot.png)

## Features

- **Drag and drop** model folders anywhere on the window, or use Browse.
- **Model info card** for each model: architecture, parameters, layers, context length, size, precision,
  mixture-of-experts and multimodal badges, whether it fits your GPU, and a rough time estimate.
  Unsupported drops (GGUF files, base models, random folders) get a plain explanation.
- **Live progress**: main bar, download and loading sub-bar, elapsed timer, time left, and a chart of scores per trial.
- **Queue**: jobs run one at a time, can be reordered, cancelled and resumed from their checkpoint.
- **Presets**: remove censorship (default), reduce slop, reduce humor, reduce sycophancy, shorter answers, and more.
- **4-bit mode** for models larger than your GPU's memory.
- **Make GGUF**: turn any model folder, or a finished result, into a GGUF file for LM Studio, Ollama or llama.cpp.
- Everything (jobs, logs, checkpoints, temp files) stays inside the app folder.

## Requirements

- Windows 10 or 11
- An NVIDIA GPU (CUDA). 8 GB of VRAM or more is recommended.
- [Python](https://www.python.org/downloads/) 3.10, 3.11 or 3.12 and [Git](https://git-scm.com/download/win), for setup only
- About 6 GB of disk space for the app, plus room for your models

## Install

```
git clone https://github.com/MrPig8sU/Obliterated-Win
cd Obliterated-Win
setup.bat
```

`setup.bat` creates a private Python environment in `runtime\`, installs PyTorch with CUDA and Heretic
(about 4 GB of downloads), creates the **Obliterated** shortcut and runs a quick self-check. Then double-click the
shortcut. To put it on your desktop, right-click it and choose **Send to > Desktop (create shortcut)**.

The shortcut starts the app with the Python that setup installed, which is signed by the Python Software Foundation,
so Windows doesn't flag it.

## Use

1. Drop a model folder (with `config.json` and `.safetensors` files) on the window.
   Chat or instruct models work best. GGUF files can't be modified.
2. Pick a preset and a trial count. 100 trials is Heretic's default; a few trials are enough to try the app.
3. Press **Start**. A small model (around 2B parameters) takes about an hour for 100 trials on an RTX 3060.
4. When the job is done, press **Open Folder**. The model is saved next to the original as `<name>-heretic`,
   or in the output folder you set.

Cancelling or closing the app keeps the progress. Start the same model again to resume.

## GGUF files

Press **Make GGUF** on a model card or on a finished job to save a GGUF copy for LM Studio, Ollama or
llama.cpp. Pick the size under **Settings > GGUF Format**:

| Format | Size compared to the original | Quality |
|---|---|---|
| Q2_K | about 17% | Tiny; noticeably worse, for squeezing in huge models |
| Q3_K_M | about 25% | Very small; some quality loss |
| Q4_K_S | about 29% | Small |
| Q4_K_M | about 30% | The popular choice for running on a PC |
| Q5_K_M | about 36% | A bit bigger, a bit better |
| Q6_K | about 41% | Very close to the original |
| Q8_0 | about 53% | Nearly identical to the original |
| F16 | 100% | Identical |

The file is saved next to the model folder as `<name>-Q4_K_M.gguf` (or in your output folder).
Every format except Q8_0 and F16 briefly needs room for a full-size temporary copy while it converts. Conversion runs on the CPU and
takes about a minute for a small model.

## Big models

Any size works if the PC can hold it. Rough needs per billion parameters (B):

| | Heretic run | GGUF conversion |
|---|---|---|
| GPU memory | about 2.5 GB, or 0.7 GB with 4-bit | none (runs on the CPU) |
| RAM | about 2.2 GB when saving a 4-bit run | a few GB |
| Disk | about 2 GB for the saved model | 0.33 (Q2_K) to 2 GB (F16), plus 2 GB temporary for the formats below Q8_0 |

So a 105B model needs about 75 GB of GPU memory in 4-bit, 230 GB of RAM to save it, and 210 GB of disk.
Several NVIDIA GPUs are added up and the model is split across them automatically. The app refuses a job
up front if the output drive is too small, and the model card warns when RAM or GPU memory looks short.

## Layout

| Path | What it is |
|---|---|
| `Obliterated.lnk` | Shortcut that starts the app (made by setup with `app\make_shortcut.ps1`) |
| `app\` | Backend (`server.py`), window (`app.py`), interface (`index.html`, `ui\`), Heretic presets |
| `runtime\` | Python environment with PyTorch and Heretic (built by setup) |
| `tools\llama.cpp\` | GGUF converter and llama-quantize from llama.cpp (downloaded by setup) |
| `data\` | Jobs, logs, checkpoints and temp files |

The backend's HTTP API is documented in [app/API.md](app/API.md). Run the self-check with
`runtime\Scripts\python.exe app\test_server.py`.

## Credits and license

- [Heretic](https://github.com/p-e-w/heretic) by Philipp Emanuel Weidmann and contributors does the actual work.
  The presets in `app\presets\` come from Heretic.
- GGUF conversion uses [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT license), downloaded at setup.
- The Cinzel font is licensed under the SIL Open Font License 1.1 (`app\ui\fonts\OFL.txt`).

Obliterated is licensed under the GNU Affero General Public License v3.0, the same license as Heretic. See [LICENSE](LICENSE).

You are responsible for how you use models you modify, and for following the license of each model.
