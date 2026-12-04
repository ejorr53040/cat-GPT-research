# Deploying a fine-tuned gpt-oss-120b on the VACC (vLLM + Flask gateway)

Index of the deployment notes and the decisions they imply. Citations are in the notes. VACC background: [../vacc/README.md](../vacc/README.md).

| Note | Covers |
| --- | --- |
| [../vacc/serving-an-llm.md](../vacc/serving-an-llm.md) | VACC/UVM policy, networking, the 48 h walltime, hosting alternatives, CU cost, data classification, draft email to vacchelp |
| [vllm-gpt-oss-120b.md](vllm-gpt-oss-120b.md) | Model facts, memory sizing, kernels per VACC GPU, fine-tune formats, `vllm serve` flags, Apptainer, sbatch sketch |
| [test-box.md](test-box.md) | Local RTX 3070 (8 GB) test box (2026-11-20): Rocky 9, NVIDIA driver, Apptainer 1.3.4, vLLM SIF + stand-in LoRA, llama.cpp gpt-oss-20b, single-node Slurm 25.11.2, nginx/valkey gateway side; install + verify steps per component |
| [flask-gateway-and-security.md](flask-gateway-and-security.md) | vLLM endpoint exposure, security advisories, API-key design, SSE streaming through gunicorn/nginx, gateway placement, code sketch, checklist |
| [element-catalog.md](element-catalog.md) | Data dictionary: every diagram node, edge, process and data object, with location, ownership, invariants, field-level shapes, and gaps |
| [top-level-analysis.md](top-level-analysis.md) | Hop-by-hop data transitions on the request path, structural weak points, failure-mode tables, diagram gaps, test-box experiments |

## Target architecture

Whiteboard: [architecture.excalidraw](architecture.excalidraw), generated from [architecture.mmd](architecture.mmd). Edit the `.mmd` and rerun the `to-whiteboard` converter; hand edits to the `.excalidraw` are overwritten. The "Component guide" frame explains each piece; box links (from the `.mmd` `click` lines) open primary docs.

Live notes board for the project (shared Excalidraw room, separate from the generated `.excalidraw` file): https://excalidraw.com/#room=e502e9292837b1627005,gKfhUyEqcwbmAt0t8KvyLw

```mermaid
flowchart LR
  U[API-key clients] -->|HTTPS| N[nginx TLS]
  N --> G[gunicorn gthread/gevent\nFlask gateway\nkey check, allowlist, quotas]
  G -->|vLLM shared secret\nloopback| V20[vLLM gpt-oss-20b\nsame research VM, RTX A6000]
  G -->|vLLM shared secret\nvia SSH tunnel or private route| V[vLLM in Slurm job\nApptainer, nvgpu, H200]
  V --> W[(weights + adapter\n/gpfs1/pi/PI)]
```

The gateway runs on the project's ETS research VM, off the VACC GPU node (login nodes are not allowed). The VM also has an RTX A6000 attached and serves gpt-oss-20b itself (next section). vLLM is not reachable by end users.

## Research VM: gpt-oss-20b on the RTX A6000

Purpose: serve gpt-oss-20b to students who don't have room to run it on their own machines. vLLM runs on the same VM as nginx, gunicorn and Flask, so the gateway reaches it over loopback; there is no tunnel, Slurm job or 48 h walltime on this path.

| Fact | Value | Source |
| --- | --- | --- |
| GPU | NVIDIA RTX A6000, 48 GB GDDR6 ECC, Ampere, compute capability 8.6 (same as the test box's RTX 3070) | [NVIDIA RTX A6000](https://www.nvidia.com/en-us/products/workstations/rtx-a6000/); [CUDA GPUs](https://developer.nvidia.com/cuda/gpus) |
| Model | gpt-oss-20b: 21B total / 3.6B active parameters, 32 experts (top-4), 24 layers, MXFP4 MoE weights, harmony format, "loads in ~16GB of VRAM". Safetensors total 13.76 GB ([test-box.md](test-box.md)) | [vLLM recipe](https://recipes.vllm.ai/openai/gpt-oss-20b.json); [HF card](https://huggingface.co/openai/gpt-oss-20b) |
| vLLM support | The A6000 is not on the recipe's verified list (H100/H200/B200 and AMD/Intel parts only). Ampere runs gpt-oss with Marlin MXFP4 MoE and `TRITON_ATTN` ([vllm-gpt-oss-120b.md §3](vllm-gpt-oss-120b.md#3-hardware-and-kernel-support-in-vllm)) | as cited |
| Recipe flags | `--tool-call-parser openai --reasoning-parser openai_gptoss --enable-auto-tool-choice`, TP1 | [vLLM recipe](https://recipes.vllm.ai/openai/gpt-oss-20b.json) |
| VM | ETS research VM, RHEL 8/9; the free faculty VM is 12 cores, 48 GB RAM, 100 GB disk ([../vacc/serving-an-llm.md](../vacc/serving-an-llm.md#alternatives-at-uvm)). The A6000 is attached to this project's VM (project fact, 2026-12) | as cited |

Decisions:

1. **Bind vLLM to loopback** (`--host 127.0.0.1 --port 8000`) with `--api-key` as the gateway↔vLLM shared secret (decision 2 above). `src/cat_gpt_research/startingpoint.py` works unchanged with `VLLM_URL=http://127.0.0.1:8000` and `SERVED_MODEL_NAME=gpt-oss-20b`. If other users get shell access to the VM, switch to `--uds` in a 0700 directory as on VACC.
2. **The same gateway rules apply**: user keys, field allowlist, server-set `model`, token cap, `cache_salt`, `include_reasoning: false`, quotas (decision 3).
3. **Memory** `[INFERENCE]`: about 14 GB of weights leaves roughly 29 GB of KV cache at vLLM's default `--gpu-memory-utilization 0.9` (0.9 × 48 GB − 14 GB), before CUDA graph and activation overhead. Measure the actual concurrency with `vllm bench serve`.
4. **Driver**: the vLLM v0.33.0 image needs CUDA 13, so an R580+ driver in the VM, or compatibility mode ([vllm-gpt-oss-120b.md §3](vllm-gpt-oss-120b.md#3-hardware-and-kernel-support-in-vllm)).
5. **Disk**: weights (13.76 GB) plus the vLLM image (8.4 GB SIF on the test box) fit the free VM's 100 GB, with room for caches.

Unknowns:

- Whether the A6000 is PCI passthrough or an NVIDIA vGPU profile. vGPU needs the guest driver that matches the host's vGPU manager and an NVIDIA license ([RTX A6000](https://www.nvidia.com/en-us/products/workstations/rtx-a6000/) lists vGPU support). Check with `nvidia-smi -q` in the VM. **Not found**; ask SAA.
- Container runtime on the VM (Apptainer as on VACC and the test box, Podman, or a pip venv). Not decided.
- One gateway routing to both upstreams by `model` is not in the §8 sketch (one `VLLM_URL`, one `SERVED_MODEL_NAME`). Until the 120b path exists, the gateway points only at the local 20b.

## Decisions that follow from the evidence

1. **GPU count depends on the fine-tune format.**
   - LoRA adapter on the MXFP4 base: **1× H200, TP1** (`--constraint=GPU_SKU:H200`). `--enable-lora` forces the slower Marlin MoE kernel. LoRA at TP4/TP8 gives wrong results in vLLM ≤ 0.33.0 (fixed by PR #65825, not yet released).
   - Full or merged fine-tune in BF16 (about 234 GB): **4× H200, TP4**, `H200_SXM` preferred. No published vLLM recipe serves gpt-oss-120b in BF16; smoke-test required.
   - QAT back to MXFP4 (NVIDIA Model-Optimizer): 1× H200 on the default fast path; most efficient serving.
   - RTX Pro 6000 runs the model but is not on vLLM's verified list. A100 40 GB does not fit. H100s are owner-restricted.
2. **vLLM's `--api-key` is not user auth.** It covers only `/v1`, `/v2`, `/inference` and `/cohere`; `/invocations`, `/pause` and `/update_weights` stay open. Without `--host`, vLLM binds **all interfaces**. Required: `--uds` in a 0700 directory, or `--host 127.0.0.1` on an `--exclusive` node, with `--api-key` used only as a gateway↔vLLM shared secret.
3. **The Flask gateway owns user keys.**
   - Store `HMAC-SHA256(pepper, key)`; compare with `hmac.compare_digest`.
   - Allowlist `/v1/chat/completions` and `/v1/models`, plus request fields.
   - Set `model`, the token cap and a per-user `cache_salt` server-side.
   - Force `stream_options.include_usage` so streamed tokens can be metered.
   - Strip reasoning or set `include_reasoning: false`.
   - `/v1/responses` cannot be metered: its usage counts are all zeros.
4. **vLLM ≥ 0.33.0 is required**: it fixes many request-field DoS bugs (the `Host`-header API-key bypass was fixed in 0.22.0). Its image is CUDA 13 only, which needs an R580+ host driver or compat mode; check with `nvidia-smi` in a GPU job.
5. **Uptime is limited by Slurm.** `nvgpu` caps jobs at 48 h, so 24/7 service needs about 183 hand-offs a year: overlapping relay jobs (`--dependency=after:<id>+2820`), or a VACC reservation, QOS or condo nodes. No SLA; maintenance windows (next 2027-01-05) take the service down.
6. **Cost is a flat tier fee.** One GPU all year = 525,600 CU (Tier 2, $1,000). One GPU for a 15-week semester fits free Tier 1. Four GPUs all year is still Tier 2.
7. **Approval is required first.** UVM's Data Classification Matrix requires "formal approval" for individuals or groups to run a network-accessible server; AUP §4.b.ix ("allowing others to use") also applies. Prompt data class conflicts between sources (VACC is Low-only in the Matrix, Low–Moderate on the AI tools page; non-health FERPA data is Moderate), so ask ISO.

## Blocking unknowns (send before building)

Send the draft email in [serving-an-llm.md § Who to contact](../vacc/serving-an-llm.md#who-to-contact-and-a-draft-email). The answers decide the architecture:

- whether VACC permits a persistent service, and whether `week` or a reservation offers GPUs beyond 48 h;
- the network path from a campus host to a compute node: inbound route, `AllowTcpForwarding`, SSH keys, Duo;
- whether SSH into a running job's node is allowed (the `--uds` tunnel depends on it);
- the host NVIDIA driver version and the per-job `/dev/shm` size;
- server approval and prompt data class from iso@uvm.edu.

## Things to measure once a job runs

- Marlin (LoRA) vs Triton MoE kernel on H200: `vllm bench serve`.
- Adapter on the MXFP4 base vs merged BF16 model: `python -m gpt_oss.evals`. vLLM's reference scores for the base model at low effort: GPQA 65.3 / AIME25 51.2.
- Whether gunicorn detects client disconnects mid-stream, so vLLM cancels the request.
