# Starting

## Run a model on your own machine first

Hugging Face hosts the model files: https://huggingface.co/ggml-org/gpt-oss-20b-GGUF (CLI docs: https://huggingface.co/docs/huggingface_hub/guides/cli). The commands below install the `hf` CLI and llama.cpp, then download and run a model. They are the same tools as our [test box](gpt-oss-deployment/test-box.md).

**Mac** (Apple Silicon)

```sh
curl -LsSf https://hf.co/cli/install.sh | bash   # hf CLI
brew install llama.cpp                           # llama-server
```

**Windows** (PowerShell)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://hf.co/cli/install.ps1 | iex"   # hf CLI
winget install llama.cpp                                                          # llama-server
```

**Download and run** (same on both):

```sh
hf download ggml-org/gpt-oss-20b-GGUF gpt-oss-20b-MXFP4.gguf --local-dir models
llama-server -m models/gpt-oss-20b-MXFP4.gguf --port 8080   # chat UI at http://localhost:8080
```

**Choosing a quantization.** A quantization stores the weights in fewer bits. A smaller file needs less memory and runs faster but gives slightly worse answers. Each quantization in a GGUF repo is its own file, listed on the repo's *Files* tab (`Q4_K_M`, `Q8_0`, and so on). Download only the one you want with `--include`, for example:

```sh
hf download unsloth/Qwen3-8B-GGUF --include "*Q4_K_M*" --local-dir models
```

`Q4_K_M` is the usual default. Go up to `Q5`/`Q8` if you have spare memory, or down to `Q3` if it won't fit. gpt-oss ships in MXFP4, which is already 4-bit, so use the MXFP4 file as-is.

**Will it fit on my device?**
- Add your hardware at https://huggingface.co/settings/local-apps. GGUF model pages then mark which quantizations fit your machine.
- Rule of thumb: the file size plus about 2 GB for context has to fit in GPU memory (VRAM). On a Mac, use about 70% of total RAM, since the CPU and GPU share it. gpt-oss-20b is 12.1 GB, so it needs a 16 GB+ GPU or a Mac with 24 GB+.
- If it doesn't fit, use a smaller model (e.g. Qwen3-8B or Qwen3-1.7B) or use the research VM. Running gpt-oss-20b for students who can't run it locally is what the VM is for.

## About the project

cat-GPT serves gpt-oss-20b with vLLM on an ETS research VM (RTX A6000 48 GB) behind a Flask API-key gateway. Students reach it from their own machines. We start here; fine-tuning gpt-oss-120b on VACC comes later. The work now is everything inside the **ETS research VM** box of the [architecture diagram](gpt-oss-deployment/architecture.excalidraw). We use a basic chat frontend until the real cat-GPT frontend lands. For the full overview, see [README.md](README.md).

## Tools and models

- **Antigravity** (Google): install from https://antigravity.google/download
- **Codex** (OpenAI): install from https://developers.openai.com/codex (CLI: `npm i -g @openai/codex`)
- **Models to use:**
  - Anthropic: **Opus 5.5**
  - Google: **Gemini 4 Neon**
  - OpenAI (Codex): **Sol** or **Astra**

## Where to read first

1. [gpt-oss-deployment/README.md](gpt-oss-deployment/README.md): the deployment plan
2. [vacc/README.md](vacc/README.md): the cluster we deploy on
3. [gpt-oss-deployment/test-box.md](gpt-oss-deployment/test-box.md): the local test box, the quickest way to run something real

## Tasks

Pick whatever looks interesting and assign yourself the issue. Work through it with a coding agent: have it explain the parts you don't know yet (web servers, proxies, SSE), but check its claims against the docs and real measurements.

**Get up to speed** (do these first)
- [#3](https://github.com/ejorr53040/cat-GPT-research/issues/3) Trace one request end to end: laptop → VPN → nginx → gunicorn → Flask → vLLM, and the stream back
- [#4](https://github.com/ejorr53040/cat-GPT-research/issues/4) Run the gateway stack locally against a local llama.cpp model

**Model serving and optimization**
- [#5](https://github.com/ejorr53040/cat-GPT-research/issues/5) Benchmark the capacity of one A6000 at 1/10/30/50 concurrent streams
- [#6](https://github.com/ejorr53040/cat-GPT-research/issues/6) Tune vLLM for a classroom workload (prefix caching, chunked prefill, context cap, reasoning effort)

**Many users at once**
- [#7](https://github.com/ejorr53040/cat-GPT-research/issues/7) Serve 50 open SSE streams without blocking (gunicorn gthread vs gevent)
- [#8](https://github.com/ejorr53040/cat-GPT-research/issues/8) Cancel generation on client disconnect and timeout

**Secure login**
- [#9](https://github.com/ejorr53040/cat-GPT-research/issues/9) Design and implement student login (per-student keys vs UVM SSO)
- [#10](https://github.com/ejorr53040/cat-GPT-research/issues/10) Threat-model the gateway

**Network traffic**
- [#11](https://github.com/ejorr53040/cat-GPT-research/issues/11) Lock down the network path on the research VM
- [#12](https://github.com/ejorr53040/cat-GPT-research/issues/12) Make SSE streaming survive nginx under load

**Scheduling 30–50 students**
- [#13](https://github.com/ejorr53040/cat-GPT-research/issues/13) Fair sharing: rate limits, quotas, concurrency cap, over-capacity behavior
- [#14](https://github.com/ejorr53040/cat-GPT-research/issues/14) Class-time scheduling
- [#15](https://github.com/ejorr53040/cat-GPT-research/issues/15) Live monitoring of the research VM

**Frontend and usefulness**
- [#16](https://github.com/ejorr53040/cat-GPT-research/issues/16) Basic chat frontend, until the real cat-GPT frontend lands
- [#17](https://github.com/ejorr53040/cat-GPT-research/issues/17) Course defaults for the gateway
