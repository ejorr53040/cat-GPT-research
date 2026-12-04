# Top-level analysis: data transitions, weak points, failure modes

First pass over [architecture.mmd](architecture.mmd). For each hop it records what crosses it, the form the data takes, and what changes. Then it lists structural weak points and a failure-mode table. Facts come from the other notes, which hold the citations: [vllm-gpt-oss-120b.md](vllm-gpt-oss-120b.md) (**V**), [flask-gateway-and-security.md](flask-gateway-and-security.md) (**G**), [test-box.md](test-box.md) (**T**) and [../vacc/serving-an-llm.md](../vacc/serving-an-llm.md) (**S**). `[INFERENCE]` marks conclusions that no source states. **Gap** marks things the diagram or the §8 gateway sketch doesn't cover yet.

## 1. Planes

The diagram mixes four flows with different lifetimes. Most failures sit at the boundaries between them.

| Plane | Lifetime | Path | Diagram coverage |
| --- | --- | --- | --- |
| **Request (data)** | seconds to minutes per request | client → nginx → gunicorn/Flask → httpx → ssh tunnel → login jump → UDS → vLLM → back | Drawn (thick edges) |
| **Serving lifecycle** | 48 h per job | sbatch → Slurm → Apptainer → vLLM load from GPFS → socket ready → tunnel attaches → relay job n+1 → switch-over → job n exits | Partly: start only. **Gap:** no relay job n+1, no switch-over, no "where is vLLM now" record |
| **Identity and metering** | key lifetime (months); quota windows (day/month) | key issuance → HMAC digest in key store → per-request lookup → reserve tokens → settle from `usage` | Key store drawn. **Gap:** the quota/rate store (valkey on the test box, T §9) and the admin/issuance path are missing |
| **Artifacts** | per fine-tune release | HF Hub / Docker Hub → login node → GPFS (weights, adapter, SIF, tiktoken) → read at job start | Drawn (dotted). **Gap:** no versioning or rollback of adapter/SIF |

The research-VM path (gpt-oss-20b on the VM's RTX A6000, `VL20` in the diagram, [README.md](README.md#research-vm-gpt-oss-20b-on-the-rtx-a6000)) has no tunnel and no Slurm, so the tunnel and serving-lifecycle failure modes below (§4.2, §4.3) don't apply to it. vLLM restarts and the edge, gateway, model and policy rows (§4.1, §4.4, §4.5) do. `[INFERENCE]`

## 2. Request path: data type at each hop

### 2.1 Inbound

| # | Hop | Transport | Data form | What changes / who decides |
| --- | --- | --- | --- | --- |
| 1 | client → nginx | HTTPS (TLS 1.2/1.3), port 443 | HTTP request: `Authorization: Bearer cat_<key_id>_<secret>`, JSON body (OpenAI chat schema) | Nothing yet. The client SDK picks `stream`, `max_tokens`/`max_completion_tokens`, `reasoning_effort`, `tools`. The SDK retries 2× on 408/409/429/5xx by default (G §7) |
| 2 | nginx (TLS end) | — | Plaintext HTTP bytes | TLS stripped. Route allowlist (exact `/v1/chat/completions`, `/v1/models`, else 404). Body cap (`client_max_body_size`, 413). Per-IP rate limit (`limit_req`, 503 by default). Adds `X-Forwarded-For/Proto` |
| 3 | nginx → gunicorn | HTTP/1.1 over loopback TCP `127.0.0.1:8080`, keepalive | Same bytes | gunicorn parses them into a WSGI `environ` and gives one thread (gthread) to the request for its whole life, stream included (G §5) |
| 4 | gunicorn → Flask | in-process | `environ` → `flask.request`. Body → Python `dict` (`get_json`) | **Identity transition:** bearer string → split into `prefix/key_id/secret` → key-store row (`digest, revoked, user_id`) → HMAC compare. From here on identity is `key_id`/`user_id`, not the key |
| 5 | Flask (policy) | in-process | `dict` → filtered `dict` | **Schema transition:** client fields cut to the `ALLOWED` set. Server overwrites `model` (client `model` ignored → `catgpt`), `max_completion_tokens = min(asked, MAX_OUT)`, `cache_salt = HMAC(SALT_KEY, user_id)`, `stream_options.include_usage = true`. **Quota transition:** token reservation written to the shared store |
| 6 | Flask → httpx → tunnel | HTTP/1.1 over loopback TCP `127.0.0.1:18000` | `dict` → JSON bytes. New `Authorization: Bearer <vLLM shared key>` | **Credential swap:** user key dropped, vLLM key added. Client headers aren't forwarded, so the client `Host` never reaches vLLM (G §6) |
| 7 | ssh `-L` → `-J login` → node | SSH channel (encrypted), two TCP legs, then `direct-streamlocal` to a Unix socket | Opaque byte stream | One TCP connection from httpx = one SSH channel. All channels share **one** SSH session [INFERENCE from ssh(1) multiplexing]. The node name is fixed when the tunnel starts |
| 8 | UDS → vLLM API server | Unix socket in a 0700 dir | HTTP bytes → FastAPI → pydantic `ChatCompletionRequest` | vLLM auth middleware checks the shared key (`/v1` only). Pydantic validates types; vLLM-specific fields are allowed if present (so the gateway allowlist matters, G §4) |
| 9 | vLLM render | in-process (renderer thread) | `messages[]` → **harmony** prompt (system message carries `Reasoning: <effort>`; tools rendered into the developer message) → `o200k_harmony` token IDs (vocab 201,088) | **Biggest transition.** JSON messages become one token sequence. The adapter is chosen by `model=catgpt`. `cache_salt` joins the prefix-cache key. Context limit check against `--max-model-len` (V §5) |
| 10 | vLLM engine | GPU | token IDs → KV blocks → sampled token IDs | Batched with other users' requests. MXFP4 base + LoRA via Marlin MoE (V §4a). Output token cap = min(context left, request cap, `max_new_tokens` override) |

### 2.2 Outbound

| # | Hop | Data form | What changes |
| --- | --- | --- | --- |
| 11 | vLLM detokenize + Harmony parser | token IDs → text split into channels: `analysis` (CoT), `commentary` (tool calls), `final` (answer) | **Channel → field mapping:** `analysis` → `delta.reasoning` (non-stream: `message.reasoning`), `final` → `delta.content`, `commentary` tool calls → `delta.tool_calls`. Needs `--tool-call-parser openai` or `--reasoning-parser openai_gptoss`; without either, no parser runs (V §5) |
| 12 | vLLM → UDS | SSE: `data: {chat.completion.chunk}\n\n` lines; `: keep-alive` comments every 15 s while idle; final chunk with `usage` and empty `choices`; then `data: [DONE]` | Non-stream: one JSON object with `usage` |
| 13 | tunnel → httpx | Same bytes, in pieces whose boundaries don't match SSE event boundaries | The gateway must rebuffer to find event boundaries (the sketch splits on `\n\n`) |
| 14 | Flask relay | **Two copies:** raw bytes yielded to the client unchanged, and a parsed copy read only for `usage` | **Metering transition:** `usage.completion_tokens` (reasoning + answer) settles the reservation. No usage chunk (disconnect, upstream error) → charge the full reservation (G §4) |
| 15 | gunicorn → nginx → client | chunked HTTP/1.1, then TLS; `X-Accel-Buffering: no` and `proxy_buffering off` so tokens aren't held back | nginx `proxy_read_timeout` counts the gap between reads. Keep-alive comments reset it |
| 16 | client SDK | SSE → `ChatCompletionChunk` objects | Fields the SDK doesn't know (`reasoning`) are kept as extras. Clients that read `reasoning_content` see nothing from vLLM 0.33.0 (llama.cpp on T §7 still uses `reasoning_content`) |

### 2.3 Units that change name or meaning along the path

| Quantity | Client side | Gateway | vLLM | Note |
| --- | --- | --- | --- | --- |
| Model | any string | forced to `SERVED_MODEL_NAME` (`catgpt`) | LoRA name → adapter; base name → no adapter | Typo in env → requests go to the base model with no error, or 404 [INFERENCE] |
| Output cap | `max_tokens` (deprecated) or `max_completion_tokens` | `min(asked, MAX_OUT)` as `max_completion_tokens` | min(context left, request, `max_new_tokens` override) | Includes reasoning tokens. At high effort a 4,096 cap can run out before any `final` text is produced (high-effort CoT averages 16k+ tokens on AIME, V §7) [INFERENCE] |
| Effort | `reasoning_effort` | passed through | rendered into the harmony system message | Unset → medium |
| Identity | bearer key | `key_id` → `user_id` → `cache_salt` | only `cache_salt` (vLLM has no user concept; `user` field is ignored) | Logs on the vLLM side can't be tied to a user. Correlate by request ID from the gateway |
| Tokens | — | reserved (`max_completion_tokens`) → settled (`usage`) | counted by the o200k_harmony tokenizer | `/v1/responses` usage is all zeros, which is why it isn't exposed (V §5) |
| Errors | OpenAI error JSON | sketch passes vLLM's body through | FastAPI/pydantic errors can include internals (GHSA-hwrm) | **Gap:** map to generic errors + request ID |

## 3. Structural weak points

Ranked by how much of the service each one takes down [INFERENCE: ranking is judgment].

1. **The SSH tunnel is a single choke point with an external dependency.** Every request rides one SSH session through `login.vacc.uvm.edu`. If the session drops, every in-flight stream dies and nothing new connects until it is rebuilt. Rebuilding needs an unattended credential, and whether VACC allows SSH keys without Duo is not documented (G Open questions 2–3). Whether SSH into a running job's node is allowed is also unknown, and the UDS design depends on it.
2. **Upstream location changes every 48 h, and nothing in the diagram tracks it.** The node name (and possibly the socket path) changes with every job. The tunnel's `-J … node` target is fixed at launch. **Gap:** a small "current upstream" record (for example a file on GPFS that the job writes once `/v1/models` answers; S's relay option 1 has the job publish `host:port`) and a supervisor (systemd unit) on the gateway host that reads it and rebuilds the tunnel.
3. **Relay hand-off has three ways to cause downtime.**
   - Job n+1 becomes eligible at 47 h but must still win the queue. Queue wait over 60 min = gap.
   - Startup time on H200 (65 GB from GPFS, torch.compile, CUDA graphs, LoRA buffers) is unmeasured. The 1.7B stand-in took about 60 s on the test box (T §6).
   - In-flight streams on job n are cut at walltime unless the gateway stops sending new requests to n well before its end (drain window ≥ longest request).
   The overlap also needs a second GPU set and adds ~2.1% CU (S).
4. **One GPU job = one replica.** No failover. Maintenance windows (next 2027-01-05), node faults, preemption and engine crashes are all full outages. No SLA from VACC (README decision 5).
5. **Gateway host is single.** nginx, gunicorn, key store, quota store, secrets and the tunnel all live on one campus VM. Reboot = outage, and the tunnel must come back without a human (the Duo question again).
6. **Approval gate.** Network-accessible server approval (ISO) and VACC's permission for a persistent service are prerequisites. A "no" changes the architecture, not a component (README decision 7).
7. **Concurrency is capped in three places that don't know about each other:** gunicorn threads (workers × threads = max open streams), vLLM `--max-num-seqs` and KV capacity, and per-key caps in the gateway. When the gunicorn pool is full, new requests wait in the socket backlog with no feedback; the client just sees a hang [INFERENCE].
8. **Fine-tune format decides the GPU count.** LoRA on MXFP4 → 1× H200; merged BF16 → 4× H200 (and 8× during relay overlap). This choice changes CU cost, queue wait for the relay, and `/dev/shm` needs (README decision 1).

## 4. Failure modes

Status: **Seen** = observed on the test box; **Doc** = documented in a source; **Inf** = inferred, needs a test; **Unk** = depends on a VACC answer.

### 4.1 Edge and gateway

| Failure | What the client sees | Detect | Mitigate | Status |
| --- | --- | --- | --- | --- |
| Gunicorn not running / crashed | 502 from nginx | nginx error log; synthetic probe | systemd `Restart=always` | Seen (502 before Flask existed, T §9) |
| Wrong worker class (sync) | Streams hang, worker killed after 30 s | — | `-k gthread` (or gevent); config test | Doc (G §5) |
| All gthread threads busy | Request hangs until a slot frees | gunicorn backlog / latency metrics | Per-key concurrent-stream cap below the thread count; return 429 fast | Inf |
| Gateway timeout order wrong | Long requests cut mid-way | 504 in nginx log; usage not settled | Keep: client timeout > nginx `proxy_read_timeout` (300 s) > vLLM keep-alive (15 s) and httpx `read` (600 s) > gap between chunks. See 4.5 for non-streaming | Inf |
| **Non-streaming long request** | 504 after 300 s. Keep-alives apply only to streaming responses (V/G: `--sse-keep-alive-interval`), so a non-stream request sends no bytes until it's done | nginx 504 | Either stream upstream always and assemble the JSON in the gateway, or raise the timeouts. At a decode rate of R tok/s a 16k-token reasoning run takes 16000/R s; it breaks the 300 s limit when R < 53 tok/s (my arithmetic). R per user on H200 under load is unmeasured | Inf |
| Client disconnects mid-stream | — | gateway log (usage missing) | `finally:` closes upstream so vLLM cancels; charge reservation. Whether gunicorn notices the disconnect before the next write is undocumented | Inf (G Open question 10) |
| SDK retries on 5xx/429 | Duplicate generations, double quota use | repeated request bodies per key | Document `max_retries=0` for clients, or rate-limit retries; gateway uses httpx without retries | Doc (G §7) |
| Quota store (valkey) down | Depends on choice: fail-open (unmetered) or fail-closed (503) | probe `PING` | Decide fail-closed for auth+quota; health check | Inf, **Gap** (not in diagram) |
| Key store unreadable / pepper lost | Every key → 401 | spike in 401 rate | Back up the pepper, stored apart from the DB as NIST requires; test a restore | Inf |
| Reasoning leaks to users | Users see chain of thought in `delta.reasoning` | inspect a streamed response | **Gap in G §8 sketch:** it allowlists `reasoning_effort` but never sets `include_reasoning: false`, and relays bytes verbatim. Add it to `body.update(...)` (README decision 3 requires it) | Doc gap |
| Unvalidated numeric fields | 400/500 from vLLM; historically NaN reached GPU kernels | — | **Gap in sketch:** `temperature`/`top_p` not range-checked; `isinstance(True, int)` lets `max_tokens: true` through. Validate types and ranges | Doc gap |
| Upstream error body passed through | Leaks vLLM internals | — | Replace with generic error + request ID (G §8 note) | Doc |
| Large `tools`/`messages` within 1 MB | Slow render, long prefill; one heavy user stalls the renderer thread for everyone (GHSA-542m class) | TTFT p99 | Cap message count/length and tools count in the gateway | Doc (fixed ≥0.32.0) + Inf |

### 4.2 Tunnel and network

| Failure | What the client sees | Detect | Mitigate | Status |
| --- | --- | --- | --- | --- |
| SSH session drops (network blip, login node reboot, idle timeout) | All in-flight streams end abruptly; new requests 502 | `ExitOnForwardFailure`, `ServerAliveInterval 30`; supervisor sees ssh exit | systemd-supervised ssh with restart; gateway returns 503 + `Retry-After` while the tunnel is down | Inf |
| Unattended login blocked by Duo / no keys allowed | Service can't (re)start without a human | tunnel never comes up | Ask vacchelp first; fallback is route B (direct private network) | Unk |
| SSH into job node not allowed (`pam_slurm_adopt` absent) | `-L … node:/socket` fails | — | Fallback: `--host <node ip>` + firewall, or run the tunnel endpoint inside the job (reverse tunnel), if allowed | Unk |
| UDS path not visible from the SSH session (job-private `/tmp`) or UDS on GPFS doesn't work | Connection refused | — | Put the socket in a 0700 dir in `$HOME`; test on VACC | Unk (T open items) |
| Stale socket file from a previous job | `bind` fails at vLLM start, or tunnel connects to nothing | vLLM log | `rm -f` socket before start (serve-qwen.sh does this) | Seen (handled in T script) |
| Tunnel points at old node after relay | 502 or connection refused | probe through tunnel | Upstream record + supervisor (§3.2) | Inf, **Gap** |
| Shared key visible in process list | Co-tenant on the node reads the key and calls `/v1` directly | `ps -eo args` on the node | **Inconsistency:** G §6 says keep `VLLM_API_KEY` off command lines, but the V §8 sketch and `test-box-files/scripts/serve-qwen.sh` pass it as `apptainer --env VLLM_API_KEY="$(cat …)"`, which is an argument. Use `APPTAINERENV_VLLM_API_KEY` exported in the script or `--env-file` (0600). Not verified on the box yet (testbox was unreachable at time of writing) | Inf, verify |

### 4.3 Slurm and the serving lifecycle

| Failure | What the client sees | Detect | Mitigate | Status |
| --- | --- | --- | --- | --- |
| Job hits 48 h walltime | Streams cut at the boundary; outage until the next job is ready | `squeue` end time; supervisor | Relay with a drain window; ask about reservation/QOS | Doc (S) |
| Relay job n+1 stuck in queue | Outage after job n ends | `squeue -o %r` on n+1 | Submit earlier than +2820; reservation | Doc + Inf |
| Two jobs both live and the gateway uses both or neither | Inconsistent routing | upstream record shows two | Upstream record has one writer; switch only after n+1 passes a real completion check | Inf |
| Maintenance window / node failure | Full outage | VACC announcements | Status page / 503 message; no SLA | Doc |
| Wrong GPU (constraint missing) | OOM at load or slow kernels | vLLM startup log | Keep `--constraint=GPU_SKU:H200` in the script; test-box override is command-line only | Seen (feature override, T §8) |
| `CUDA_VISIBLE_DEVICES` dropped by `apptainer -e` | vLLM sees wrong/all GPUs | startup log | Pass it explicitly (V §6) | Doc |
| Orphaned `VLLM::EngineCore` holds VRAM after stop | Next start OOMs | `nvidia-smi --query-compute-apps` | On the test box: `kill -KILL`. Under Slurm, job-end cgroup kill should clean up [INFERENCE] | Seen (T §6) |

### 4.4 vLLM, model and artifacts

| Failure | What the client sees | Detect | Mitigate | Status |
| --- | --- | --- | --- | --- |
| Host driver < R580 with CUDA 13 image | vLLM won't start | `nvidia-smi` in a GPU job | `VLLM_ENABLE_CUDA_COMPATIBILITY=1` or v0.32.0-cu129 | Unk (V §3) |
| Harmony vocab download fails offline | `HarmonyError` at startup | job log | `TIKTOKEN_ENCODINGS_BASE` on GPFS | Doc (V §6) |
| HF tries the network | Startup hangs/fails | job log | `HF_HUB_OFFLINE=1`, local paths | Doc |
| GPFS slow/unavailable at start | Long or failed startup | job log; startup duration | Retry; weights only read at start, so a running server mostly survives [INFERENCE] | Inf |
| Engine hang while `/health` stays green | Requests time out; health looks fine | real 1-token completion as the probe, not `/health` | Probe through the full path | Doc (GHSA-4xqp class) |
| EngineCore crash from a bad request | All in-flight requests fail; server down | process exit | Gateway field allowlist; vLLM ≥0.33.0; Slurm/script restarts vLLM in the same job [INFERENCE] | Doc |
| KV cache full | TTFT grows, requests queue in vLLM | `/metrics` (via tunnel, not public) | Lower `--max-model-len`; per-key concurrency cap; keep-alives keep the stream open | Doc |
| `max_completion_tokens` spent on reasoning | Empty `content`, `finish_reason: length` | finish_reason stats | Pick MAX_OUT per effort level, or limit effort | Inf |
| Adapter/base mismatch (BF16-trained LoRA served on MXFP4; Marlin path) | Quality drop, no error | evals | Run GPQA/AIME low-effort against adapter vs merged before release | Doc (V §4) |
| LoRA at TP4/TP8 on ≤0.33.0 | Silently wrong outputs | evals | TP1/TP2 only until PR #65825 ships | Doc |
| Merged checkpoint still says `quant_method: mxfp4` | Wrong loader / garbage or crash | inspect `config.json` | Check artifact before upload | Doc (V §4b) |
| Wrong adapter/SIF version on GPFS | Silent behaviour change | — | Versioned paths (`adapters/catgpt-<date>`), symlink switch, record the SIF digest | Inf, **Gap** |
| Prefix-cache timing side channel | Cross-user prefix inference | — | Per-user `cache_salt` (in sketch) | Doc |

### 4.5 Policy and data

| Failure | Effect | Mitigate | Status |
| --- | --- | --- | --- |
| No server approval / persistent service not allowed | Project can't go live in this shape | Send the vacchelp/ISO email before building more | Unk |
| Prompt data class above what VACC allows | Some users can't use it | Terms of use; no prompt logging (vLLM request logging off, gateway logs metadata only) | Unk |
| Key leaked by a user | Quota theft | Greppable prefix, revoke flag checked per request, per-key quotas | Doc |

## 5. What the diagram should gain

**Gap** items above, as candidate additions to [architecture.mmd](architecture.mmd):

1. Quota/rate store (valkey) on the gateway host, shared by gunicorn workers.
2. Upstream record (job writes node + socket when ready) and a tunnel supervisor on the gateway host.
3. Relay job n+1 beside job n, with the drain/switch step.
4. Health prober that runs a 1-token completion through the full path.
5. Admin path: key issuance/revocation, separate from the public routes.
6. Versioned artifact paths on GPFS.

## 6. Next steps that can run on the test box

Each item tests a row above without VACC access.

1. Write the Flask gateway with the sketch gaps fixed (`include_reasoning: false`, numeric validation, generic errors, concurrency cap) and run the T "Status" end-to-end check.
2. Kill the tunnel mid-stream; record what the client gets and whether usage is settled.
3. Disconnect the client mid-stream; check that vLLM aborts the request (vLLM log) under gthread.
4. Non-stream request with a large `max_tokens` against the 300 s nginx timeout (lower the timeout to make it fast to test).
5. Fill gunicorn's thread pool; measure what request N+1 sees.
6. Stop valkey; confirm the chosen fail-closed behaviour.
7. Check `ps -eo args` for the vLLM key while serve-qwen.sh runs, then switch to `APPTAINERENV_VLLM_API_KEY`.
8. Simulate a relay on single-node Slurm: job n + job n+1 with `--dependency=after:<n>+N` on short times. The box has one GPU, so n+1 can't overlap. Use it to test the upstream record, supervisor and drain logic rather than real overlap.
