# Element catalog: every component, process and data object in the architecture

A data dictionary for [architecture.mmd](architecture.mmd), the source of [architecture.excalidraw](architecture.excalidraw). It covers every box, every edge, the software processes behind them, and the data objects that move along them, with their shapes. It sits alongside [top-level-analysis.md](top-level-analysis.md), which covers transitions, weak points and failure modes. New to the technical terms? See the [glossary](#9-glossary-for-non-technical-readers) at the end, grouped by the section where each term first appears.

Sources are the sibling notes, which hold the primary citations: [vllm-gpt-oss-120b.md](vllm-gpt-oss-120b.md) (**V**), [flask-gateway-and-security.md](flask-gateway-and-security.md) (**G**), [test-box.md](test-box.md) (**T**), [../vacc/serving-an-llm.md](../vacc/serving-an-llm.md) (**S**), [../vacc/storage.md](../vacc/storage.md) (**ST**) and [../vacc/access.md](../vacc/access.md) (**A**). Markers:
- `[INFERENCE]`: a conclusion no source states.
- **Proposed**: a shape or rule that isn't built or decided yet. It's a design suggestion, not a fact.
- **Gap**: an element the diagram doesn't draw.
- **Finding**: a contradiction between the notes, scripts and sketches.

## Contents

0. [How to read an entry](#0-how-to-read-an-entry)
1. [Graph index: diagram element → catalog entry](#1-graph-index)
2. [Zones (subgraphs)](#2-zones)
3. [Components in the graph](#3-components-in-the-graph)
4. [Components not in the graph](#4-components-not-in-the-graph-gaps)
5. [Data objects and their shapes](#5-data-objects-and-their-shapes)
6. [Edges: what crosses each arrow](#6-edges)
7. [Cross-cutting invariants](#7-cross-cutting-invariants)
8. [Findings from building this catalog](#8-findings)
9. [Glossary for non-technical readers](#9-glossary-for-non-technical-readers)

---

## 0. How to read an entry

Each component entry has these fields:

| Field | Meaning |
| --- | --- |
| **Graph** | Node ID in `architecture.mmd`, its label, and the matching Component-guide node (`K1`–`K14`) |
| **What** | What the thing is |
| **Does** | Its job in the request or lifecycle |
| **Location** | Host, path, port or socket |
| **Ownership** | Who runs or administers it (operator), and who owns the data in it |
| **Processes** | OS processes behind it, and the operations you can run on it |
| **State held** | Data it keeps, with links to §5 for shapes |
| **Invariants** | Rules that must always hold. Breaking one is a bug or a security hole |

Owners used throughout: **Client** (API user), **Project** (cat-GPT team, running as the project's NetID), **SAA/ETS** (UVM Systems Architecture & Administration, which runs Silk and research VMs, S), **VACC** (cluster admins), **ISO** (UVM Information Security Office), **Upstream** (Hugging Face, Docker Hub, vLLM project).

Shape notation is TypeScript-like: `string`, `int`, `bytes[32]`, `T?` (optional), `A | B` (either), `[T]` (list), `"lit"` (literal). Sizes marked "(my arithmetic)" are derived.

---

## 1. Graph index

### Nodes

| Graph ID | Label (short) | Kind | Catalog entry | Guide node |
| --- | --- | --- | --- | --- |
| `OUT` | Outside | zone | [§2](#2-zones) | — |
| `CL` | API clients | component | [§3.1](#31-cl--api-clients) | `K1` |
| `HF` | Hugging Face Hub / Docker Hub | component | [§3.2](#32-hf--hugging-face-hub-and-docker-hub) | — |
| `APR` | UVM approvals | actor | [§3.3](#33-apr--uvm-approvals) | — |
| `CAMPUS` | ETS research VM, RTX A6000 | zone | [§2](#2-zones) | — |
| `NG` | nginx :443 TLS | component | [§3.4](#34-ng--nginx) | `K2` |
| `GU` | gunicorn 127.0.0.1:8080 | component | [§3.5](#35-gu--gunicorn) | `K3` |
| `FG` | Flask gateway | component | [§3.6](#36-fg--flask-gateway) | `K4`, `K6` (httpx inside it) |
| `KS` | API key store | store | [§3.7](#37-ks--api-key-store) | `K5` |
| `SEC` | secrets | store | [§3.8](#38-sec--gateway-secrets) | — |
| `TUN` | ssh -N -L tunnel | component | [§3.9](#39-tun--ssh-tunnel-client-side) | `K7` |
| `VL20` | vllm serve gpt-oss-20b (VM) | component | [§3.19](#319-vl20-w20--gpt-oss-20b-on-the-research-vm) | `K15` |
| `W20` | VM disk | store | [§3.19](#319-vl20-w20--gpt-oss-20b-on-the-research-vm) | — |
| `VACC` | VACC | zone | [§2](#2-zones) | — |
| `LOGIN` | login.vacc.uvm.edu :22 | component | [§3.10](#310-login--vacc-login-node-jump-host) | part of `K7` |
| `SLURM` | Slurm nvgpu | component | [§3.11](#311-slurm--slurm-on-vacc) | `K8` |
| `NODE` | GPU node, Slurm job | zone | [§2](#2-zones) | — |
| `APP` | Apptainer --nv -e | component | [§3.12](#312-app--apptainer-container) | `K9` |
| `VL` | vllm serve | component | [§3.13](#313-vl--vllm-server) | `K10`, `K11`, `K12`, `K13` |
| `UDS` | --uds socket | component | [§3.14](#314-uds--vllm-unix-socket) | — |
| `TMP` | per-job /tmp, /dev/shm | store | [§3.15](#315-tmp--per-job-tmp-and-devshm) | — |
| `GPFS` | GPFS | zone | [§2](#2-zones) | — |
| `W` | /gpfs1/pi/PI | store | [§3.16](#316-w--gpfs1-pi-directory) | `K14` |
| `SC` | scratch | store | [§3.17](#317-sc--scratch) | — |
| `FT` | fine-tune format? | decision | [§3.18](#318-ft-g1-g4--fine-tune-format-decision) | — |
| `G1` | 1x H200 TP1 | decision outcome | [§3.18](#318-ft-g1-g4--fine-tune-format-decision) | — |
| `G4` | 4x H200 TP4 | decision outcome | [§3.18](#318-ft-g1-g4--fine-tune-format-decision) | — |
| `GUIDE` | Component guide frame | legend | `K1`–`K15` restate the nodes above, each with a doc link | — |

### Not in the graph (Gap)

| Catalog ID | Element | Catalog entry |
| --- | --- | --- |
| `X1` | Quota/rate store (valkey) | [§4.1](#41-x1--quota-and-rate-store-valkey) |
| `X2` | Upstream record ("where is vLLM now") | [§4.2](#42-x2--upstream-record) |
| `X3` | Tunnel supervisor | [§4.3](#43-x3--tunnel-supervisor) |
| `X4` | Health prober | [§4.4](#44-x4--health-prober) |
| `X5` | Key admin tool | [§4.5](#45-x5--key-admin-tool) |
| `X6` | Node sshd (the far end of the tunnel) | [§4.6](#46-x6--compute-node-sshd) |
| `X7` | Relay job n+1 | [§4.7](#47-x7--relay-job-n1) |
| `X8` | Logs | [§4.8](#48-x8--logs) |

### Edges

`E1`–`E23` are numbered in source order. Each one's data is in [§6](#6-edges).

### Data objects

`D1`–`D22` are in [§5](#5-data-objects-and-their-shapes). Each lists the edges and nodes where it appears.

---

## 2. Zones

| Zone (graph ID) | Trust boundary | Operator | Contains | Notes |
| --- | --- | --- | --- | --- |
| `OUT` Outside | Untrusted | Clients, Upstream, UVM offices | `CL`, `HF`, `APR` | Anything from here is validated before use |
| `CAMPUS` UVM campus host | Project-trusted. Reachable from the internet only via `NG` | SAA/ETS (host), Project (app) | `NG`, `GU`, `FG`, `KS`, `SEC`, `TUN`, `VL20`, `W20` (plus `X1`, `X3`–`X5`, `X8`) | Two candidates: an **ETS research VM** (RHEL 8/9, free faculty VM: 12 cores, 48 GB RAM, 100 GB) or **Silk** (S). **Finding:** Silk runs Python apps under NGINX Unit, and apps "cannot be started as a service that directly listens for network requests" (S). So on Silk, `NG`/`GU` become NGINX Unit, and a long-running `TUN` process is doubtful. The diagram as drawn fits a research VM |
| `VACC` | VACC-administered. Multi-user | VACC | `LOGIN`, `SLURM`, `NODE`, `GPFS` | Project has only user rights |
| `NODE` GPU node, Slurm job | Shared with other users' jobs unless `--exclusive` (G §6) | VACC (node), Project (job) | `APP`, `VL`, `UDS`, `TMP` | Exists only while the job runs. The node name changes per job |
| `GPFS` | Group-readable PI space, backed up; scratch not backed up | VACC (FS), Project (data) | `W`, `SC` | Mounted on login and compute nodes |
| `GUIDE` | — (legend) | — | `K1`–`K14` | Not a runtime element |

---

## 3. Components in the graph

### 3.1 `CL` — API clients

- **Graph:** `CL` "API clients, openai SDK, base_url=gateway"; guide `K1`.
- **What:** Programs that call the service. Usually the official `openai` Python SDK (3.50.0 per G), or curl.
- **Does:** Sends chat-completion requests with a user API key and reads JSON or an SSE stream back.
- **Location:** Anywhere on the internet. They point `base_url` at `https://<gateway>/v1`.
- **Ownership:** Operator: Client. Data: the prompts and outputs belong to the client. The API key (`D1`) is issued by the Project and held by the client.
- **Processes:** The client's own. SDK operations used: `client.chat.completions.create(...)` (stream or not), `client.models.list()`.
- **State held:** `D1` (the user key), plus conversation history kept on the client side.
- **Invariants:**
  - Sends the key only in `Authorization: Bearer`, never in the query string. Gateway and nginx logs record the request line (G §4).
  - Sends only the fields the gateway accepts. Anything else is silently dropped (`FG` invariants).
  - Must not rely on `model`: the gateway overwrites it.
  - The SDK retries 2× by default on 408/409/429/5xx (G §7). Clients should set `max_retries=0` or accept that a retry can be charged twice.
  - Reads reasoning (if ever exposed) from `reasoning`, not `reasoning_content` (V §5). By design, reasoning is not exposed (`FG`).

### 3.2 `HF` — Hugging Face Hub and Docker Hub

- **Graph:** `HF` "Hugging Face Hub, Docker Hub (vllm-openai)"; edge `E15`.
- **What:** Public sources for the base weights (`openai/gpt-oss-120b`), the container image (`vllm/vllm-openai:v0.33.0`), and the tiktoken vocab files (served from `openaipublic.blob.core.windows.net`; not drawn, V §6).
- **Does:** Supplies artifacts once per release, before any job runs.
- **Location:** Internet. Pulled from a VACC login node.
- **Ownership:** Upstream. Licence: Apache 2.0 plus the gpt-oss usage policy (V §1).
- **Processes:** Run by the Project on `LOGIN`: `hf download openai/gpt-oss-120b --exclude 'original/*' 'metal/*'` (skips about 130 GB, V §6), `apptainer pull docker://vllm/vllm-openai:v0.33.0`, plus `curl` for the tiktoken files.
- **State held (upstream):** model repo (195.8 GB total, 65.25 GB needed), image (about 10.9 GB), tiktoken files.
- **Invariants:**
  - Never contacted at serve time: `HF_HUB_OFFLINE=1`, local paths, and `TIKTOKEN_ENCODINGS_BASE` set (V §6).
  - Pinned versions: image tag `v0.33.0`; record the model revision. **Proposed:** record the HF commit hash and the SIF sha256 next to the artifacts.

### 3.3 `APR` — UVM approvals

- **Graph:** `APR` "UVM approvals iso@ / vacchelp@ / saa@"; edge `E17` (dotted, to the `CAMPUS` zone).
- **What:** People, not software. **ISO** handles server approval and the prompt data class. **vacchelp** handles persistent-service permission, the network path, SSH and the driver. **SAA** handles the research VM or Silk, public DNS, and inbound 443 (S).
- **Does:** Gates the launch. Without approval, nothing in `CAMPUS` may be network-accessible (README decision 7).
- **Location:** Email.
- **Ownership:** UVM.
- **Processes:** Send the draft email (S, "Who to contact").
- **State held:** decisions. The answers decide the architecture (README "Blocking unknowns").
- **Invariants:** No public exposure before written approval. Prompt data stays within the approved data class.

### 3.4 `NG` — nginx

- **Graph:** `NG` "nginx :443 TLS, X-Accel-Buffering: no"; guide `K2`; edges `E1` in, `E2` out.
- **What:** TLS-terminating reverse proxy. nginx mainline (1.31.9 on the test box, T §9).
- **Does:**
  - Terminates TLS.
  - Forwards only two exact routes.
  - Caps body size and per-IP request rate.
  - Passes SSE through without buffering.
  - Returns 404 for everything else.
- **Location:** Campus host, `0.0.0.0:443`. Config `/etc/nginx/conf.d/catgpt.conf` (test box copy: [test-box-files/nginx/catgpt.conf](test-box-files/nginx/catgpt.conf)). TLS files `/etc/nginx/tls/*.crt|key`. Logs in `/var/log/nginx/`.
- **Ownership:** Operator: Project (on an SAA/ETS host). The TLS certificate comes from SAA/ETS for a real `*.uvm.edu` name (G Open question 6). The test box uses a self-signed cert.
- **Processes:** one master (root) plus worker processes (user `nginx`). Operations: `nginx -t`, `systemctl reload nginx`, log inspection. SELinux needs `httpd_can_network_connect=1` to reach `127.0.0.1:8080` (T §9).
- **State held:**
  - `limit_req_zone` shared memory: per-IP leaky-bucket state, 10 MB zone, keyed by `$binary_remote_addr` (4 bytes for IPv4).
  - access log lines (`D21`).
  - no request bodies.
- **Config fields that matter, with test-box values (T):**

  | Directive | Value | Meaning |
  | --- | --- | --- |
  | `listen` | `443 ssl` | Only inbound port. Port 80 closed |
  | `client_max_body_size` | `1m` | Larger bodies get 413 |
  | `limit_req_zone … rate` | `10r/s`, `burst=20 nodelay` | Per-IP limit. Excess gets 503 (nginx default status) |
  | `location ~ ^/v1/(chat/completions\|models)$` | proxied | The route allowlist |
  | `location /` | `return 404` | Everything else |
  | `proxy_http_version` | `1.1` | Needed for chunked streaming and keepalive |
  | `proxy_buffering` | `off` | SSE goes out as it arrives |
  | `proxy_read_timeout` | `300s` | Maximum **gap** between upstream reads |
  | `proxy_set_header` | `Host`, `X-Forwarded-For`, `X-Forwarded-Proto`, `Connection ""` | Headers passed to gunicorn |
  | `upstream catgpt_gateway` | `127.0.0.1:8080`, `keepalive 16` | Pooled connections to gunicorn |
- **Invariants:**
  - The only listener reachable from outside the host. `GU` and `VL` never are.
  - Exact allowlist; default 404.
  - `client_max_body_size` ≤ Flask `MAX_CONTENT_LENGTH` (G §9). **Finding:** test box nginx is 1 MiB, the G §8 sketch is 512 KiB. Either lower nginx or raise Flask; see §8.
  - `proxy_ignore_client_abort off` (the default), so client disconnects reach the gateway.
  - Never logs the `Authorization` header. The default `combined` format doesn't include it (G §4).
  - `proxy_read_timeout` is longer than the longest silent gap upstream. vLLM keep-alives every 15 s cover streaming only (top-level-analysis §4.1).

### 3.5 `GU` — gunicorn

- **Graph:** `GU` "gunicorn 127.0.0.1:8080 gthread or gevent workers"; guide `K3`; edges `E2` in, `E3` out.
- **What:** WSGI HTTP server (27.0.1 per G) hosting the Flask app.
- **Does:**
  - Accepts HTTP from nginx and builds a WSGI `environ` (`D2`).
  - Runs the Flask app.
  - Writes each yielded chunk of a streaming response.
  - Calls the iterator's `close()` when the client goes away (PEP 3333, G §5).
- **Location:** Campus host, `127.0.0.1:8080`. **Proposed:** a systemd unit, running as a non-root service user.
- **Ownership:** Project.
- **Processes:** one master plus `W` worker processes. With `-k gthread`, each worker has `T` threads. One open stream holds one thread for its whole life, so the maximum concurrent requests is W × T (G §5). Operations: `kill -HUP` (graceful reload; streams still running after `--graceful-timeout`, default 30 s, are cut), `kill -TERM`.
- **State held:** none of its own. Per-worker Flask globals: the httpx client and the loaded secrets.
- **Key settings:** `-k gthread --threads T` (or gevent), `--bind 127.0.0.1:8080`, `timeout` (a heartbeat for non-sync workers, not a request limit), `forwarded_allow_ips` (default `127.0.0.1,::1`, correct here).
- **Invariants:**
  - Never the `sync` worker (it streams badly and dies after 30 s), and never `flask run` (G §5–6).
  - Bound to loopback only, never `0.0.0.0`, so nginx can't be bypassed.
  - Never root.
  - W × T ≥ the gateway's total concurrent-stream cap plus headroom for `/v1/models` and 401s. Otherwise excess requests hang in the socket backlog [INFERENCE].

### 3.6 `FG` — Flask gateway

- **Graph:** `FG` "Flask gateway: HMAC key check, allowlist, quotas, cache_salt, caps"; guide `K4`, plus `K6` (httpx); edges `E3` in, `E4`/`E5` (reads), `E6` out, `E16` (alt route).
- **What:** The project's own Python code (Flask 3.1.3, httpx 0.28.1 per G). It is not written yet. The reference sketch is G §8.
- **Does:** For each request:
  1. Authenticates the user key (`D1`) against `KS` (`D5`).
  2. Checks rate, concurrency and token quota in `X1` (`D7`), reserving tokens.
  3. Parses and validates the body (`D3`), allowlists fields, and overwrites `model`, the token cap, `cache_salt`, `stream_options` and `include_reasoning` (→ `D4`).
  4. Opens an upstream request to vLLM through `TUN` with the shared key (`D8`).
  5. Relays the response: SSE bytes verbatim (`D10`), or JSON (`D12`).
  6. Reads `usage` (`D11`) and settles the quota. If no usage arrives, it charges the full reservation.
  7. Maps errors to a generic body (`D13`) and logs metadata only (`D21`).
- **Location:** Inside the gunicorn workers on the campus host. Code in a project repo (**Proposed**). Config from environment variables (`D6`).
- **Ownership:** Project. It handles client data in transit and stores none of it.
- **Processes:** none of its own (runs inside `GU`). Routes:

  | Route | Method | Behaviour |
  | --- | --- | --- |
  | `/v1/chat/completions` | POST | Steps 1–7 |
  | `/v1/models` | GET | Auth, then return `{"object":"list","data":[{"id":"catgpt",...}]}`. Static, or proxied from vLLM. **Gap** in the sketch |
  | anything else | — | Never reached (nginx 404). Flask 404 as a backstop |
- **Config read at startup (from G §8):** `GATEWAY_PEPPER_HEX`, `CACHE_SALT_KEY_HEX`, `SERVED_MODEL_NAME`, `VLLM_URL`, `VLLM_API_KEY`, `MAX_OUT` (4096 in the sketch), `MAX_CONTENT_LENGTH` (512 KiB).
- **Invariants:**
  - **Auth:**
    - Each request authenticates against the key store: revoked and expiry checked every time.
    - Comparison is `hmac.compare_digest` on 32-byte digests.
    - A failure returns 401 and never says why.
  - **Field allowlist:** only `messages, temperature, top_p, stop, stream, tools, tool_choice, reasoning_effort, seed, max_tokens, max_completion_tokens` pass through (G §8). Every vLLM extension field is dropped (`n`, `chat_template*`, `cache_salt`, `min_tokens`, `stop_token_ids`, `structured_outputs`, `priority`, `kv_transfer_params`, `vllm_xargs`, `thinking_token_budget`, …).
  - **Server-set fields:**
    - `model = SERVED_MODEL_NAME`
    - `max_completion_tokens = min(asked, MAX_OUT)`; `max_tokens` is removed
    - `cache_salt = HMAC-SHA256(SALT_KEY, user_id)`
    - `stream_options = {"include_usage": true}` when streaming
    - `include_reasoning = false`. **Finding:** missing from the G §8 sketch.
  - **Validation:**
    - `messages` is a non-empty list of objects shaped like `D3.Message`.
    - Numbers are finite and in range: `temperature` in [0, 2], `top_p` in (0, 1]. Booleans are not accepted as ints. **Finding:** the sketch accepts `max_tokens: true`.
    - Message count and length are bounded.
  - **Upstream:** httpx with explicit timeouts (`connect 10 s`, `read 600 s`) and no retries. The upstream response is closed in `finally`. Client headers are never forwarded.
  - **Quota:** reserve before forwarding and settle exactly once (normal end, disconnect or error). Counters live in shared storage, never in-process (Flask-Limiter `memory://` is for development only, G §4).
  - **Errors:** clients always get OpenAI-shaped JSON (`D13`), never vLLM's raw body and never Flask's default HTML. **Finding:** `abort(4xx)` in the sketch produces an HTML page.
  - **Logging:** `key_id`, `user_id`, route, status, token counts and timings only (`D21`). No `Authorization`, no bodies.

### 3.7 `KS` — API key store

- **Graph:** `KS` "API key store, HMAC-SHA256 hashes"; guide `K5`; edge `E4` (lookup by `key_id`).
- **What:** A table of issued keys. The engine is not chosen yet. **Proposed:** SQLite on the gateway host (single host, low write rate), or a hash in valkey.
- **Does:** Answers `lookup_key(key_id)` with a `D5` row or nothing.
- **Location:** Campus host. **Proposed:** `/var/lib/catgpt/keys.db`, mode 0600, owned by the gateway user.
- **Ownership:** Project. Holds personal data (owner identity) but no secrets in usable form.
- **Processes:** none (embedded library) or the valkey server. Operations via `X5`: issue, list, revoke, expire, rotate.
- **State held:** `D5` rows.
- **Invariants:**
  - Holds digests only. The plaintext key exists only at issuance and in the client's hands.
  - `key_id` is unique.
  - A digest is useless without the pepper (`SEC`), and the pepper is never stored with the table (NIST, G §4).
  - Revocation takes effect on the next request. If a cache is added, its TTL is the revocation delay.

### 3.8 `SEC` — gateway secrets

- **Graph:** `SEC` "secrets: pepper, vLLM shared key"; edge `E5`.
- **What:** Server-side secrets the gateway needs (`D6`), plus the SSH key the tunnel uses (`D22`).
- **Does:** Feeds HMAC (pepper, salt key), upstream auth (vLLM key) and the tunnel credential.
- **Location:** Campus host. **Proposed:** a systemd `EnvironmentFile=/etc/catgpt/gateway.env` (0600, root-owned, read by systemd) and `~catgpt/.ssh/id_ed25519_tunnel`.
- **Ownership:** Project.
- **Processes:** none. Rotation is a manual procedure (**Proposed**: rotate the vLLM key on every relay job).
- **Invariants:**
  - Never in the repo or the logs. Never on a command line (`ps` shows arguments).
  - The pepper is backed up separately from `KS`. Losing it invalidates every key.
  - The vLLM key here equals the `VLLM_API_KEY` of the running job. A mismatch gives 401 on every request.
  - The salt key is different from the pepper.

### 3.9 `TUN` — SSH tunnel (client side)

- **Graph:** `TUN` "ssh -N -L tunnel 127.0.0.1:18000"; guide `K7`; edges `E6` in, `E7` out.
- **What:** One OpenSSH client process. It forwards a local TCP port to vLLM's Unix socket on the job's node, jumping through the login node.
- **Does:** Carries the gateway's HTTP bytes to the UDS and back, encrypted. Each httpx connection becomes one SSH channel inside a single SSH session.
- **Location:** Campus host. It listens on `127.0.0.1:18000` (loopback only). Command, from G §6 and T §9:
  `ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -J <netid>@login.vacc.uvm.edu -L 127.0.0.1:18000:<socket path> <netid>@<node>`
- **Ownership:** Project. Runs as the project NetID's credential.
- **Processes:** one `ssh` process, supervised by `X3`. Operations: start, kill, restart. Health is checked through `X4`.
- **State held:** the SSH session (keys in memory), the target node name fixed at start, and open channels.
- **Invariants:**
  - The local end binds only to `127.0.0.1`.
  - It targets the current job's node and socket (`X2`). It has to be rebuilt after every relay.
  - Its key can forward ports but can't run commands: `restrict,port-forwarding,command="/bin/false"` in `authorized_keys`, as on the test box (T §9). Whether VACC allows this is unknown.
  - Exits rather than half-working (`ExitOnForwardFailure`), so the supervisor sees failures.

### 3.10 `LOGIN` — VACC login node (jump host)

- **Graph:** `LOGIN` "login.vacc.uvm.edu :22 jump host only"; edges `E7` in, `E8` out.
- **What:** VACC's SSH entry point (examples: `vacc-login1`, `vacc-login4`; the number of nodes isn't documented, A).
- **Does:** Here, only relays TCP (the `ProxyJump`/`-W` style forward) to the compute node's sshd. Separately, it's where the Project stages artifacts (`E15`) and runs `sbatch`.
- **Location:** `login.vacc.uvm.edu:22`.
- **Ownership:** VACC.
- **Processes (VACC's):** sshd. Project operations: `sbatch`, `squeue`, `scancel`, `hf download`, `apptainer pull`.
- **Invariants (VACC policy, A):**
  - Login-node work stays under 5 minutes, under 5 GB and at most 2 CPUs. No services run here (route C ruled out, G §6).
  - Forwarding needs `AllowTcpForwarding` on this sshd. That, keys and Duo are all unknown (G Open questions 2–3).
- **Representation note:** edge `E8` "ssh -L to socket" is drawn from `LOGIN` to `UDS`. In reality the login node only forwards TCP to the **compute node's sshd** (`X6`), and that sshd connects to the socket. See §4.6.

### 3.11 `SLURM` — Slurm on VACC

- **Graph:** `SLURM` "Slurm nvgpu, 48 h max, relay: dependency after+2820"; guide `K8`; edges `E20` in (resource choice), `E11` out (starts the job).
- **What:** VACC's scheduler, Slurm 25.11.2 (also on the test box, T §8).
- **Does:** Allocates a GPU node for the job (`D14`), starts the batch script, enforces the walltime, and kills the job's cgroup at the end.
- **Location:** `slurmctld` on VACC infrastructure, `slurmd` on each node. Test box: single node `testbox`, partition `nvgpu`, `MaxTime=2-00:00:00`.
- **Ownership:** VACC. Project owns its jobs.
- **Processes:** `slurmctld`, `slurmd` (one per node), `slurmstepd` (one per job step). Project operations: `sbatch`, `squeue`, `scontrol show job`, `scancel`, `sacct` (VACC has accounting; the test box doesn't).
- **State held:** job records (`D14`), queue, accounting (CU use, A).
- **Invariants:**
  - Walltime ≤ 48 h on `nvgpu`. A request over the limit stays `PENDING (PartitionTimeLimit)` (seen on T §8).
  - The job sees only its allocated GPUs (`CUDA_VISIBLE_DEVICES`, cgroup `ConstrainDevices=yes`).
  - The constraint `GPU_SKU:H200` must match a feature that exists, otherwise "Invalid feature specification" (seen on T §8).
  - Relay: job n+1 is submitted with `--dependency=after:<n>+2820`. It becomes eligible 47 h into job n but still waits in the queue (S).

### 3.12 `APP` — Apptainer container

- **Graph:** `APP` "Apptainer --nv -e vllm/vllm-openai v0.33.0"; guide `K9`; edges `E11` in, `E10` out.
- **What:** Apptainer 1.3.x (1.3.4 on the test box) running the SIF built from the vLLM image (`D18`). VACC has no Docker.
- **Does:** Gives vLLM its userland (CUDA 13 libraries, Python, vLLM). `--nv` brings in the host driver. `-e` cleans the environment.
- **Location:** On the GPU node, inside the Slurm job. SIF at `/gpfs1/pi/<PI>/containers/vllm-openai_v0.33.0.sif`. Test box: `/gpfs1/pi/catgpt/...` with `--bind /home/gpfs1:/gpfs1` (T).
- **Ownership:** Project (runs as the user; no root inside or out).
- **Processes:** the `apptainer` starter, which then execs `vllm serve` (see `VL`).
- **Launch parameters (V §8, T §6):** `--nv`, `-e`, `--env CUDA_VISIBLE_DEVICES=…`, `HF_HOME`, `HF_HUB_OFFLINE=1`, `TIKTOKEN_ENCODINGS_BASE`, `VLLM_CACHE_ROOT`, `VLLM_API_KEY`, and `--bind` where needed. No `--net`, so it shares the host network.
- **Invariants:**
  - `CUDA_VISIBLE_DEVICES` is passed explicitly, because `-e` drops it (V §6).
  - The host driver is R580+ for the CUDA 13 image, or `VLLM_ENABLE_CUDA_COMPATIBILITY=1` (V §3).
  - Secrets go in through the environment, not arguments. **Finding:** the sketch and `serve-qwen.sh` use `--env VLLM_API_KEY="$(cat …)"`, which is an argument. See §8.
  - Default binds (`$HOME`, `/tmp`, `/dev/shm`) come from the host. `/tmp` and `/dev/shm` are job-private on VACC (ST).

### 3.13 `VL` — vLLM server

- **Graph:** `VL` "vllm serve MXFP4 base + LoRA, TP1"; guide `K10` (server), `K11` (`--api-key`), `K12` (LoRA), `K13` (base model); edges `E9` in, `E10` (container), `E12`/`E13`/`E14` (storage), `E16` (alt).
- **What:** vLLM 0.33.0's OpenAI-compatible server, serving gpt-oss-120b (MXFP4 MoE) with the `catgpt` LoRA adapter.
- **Does:**
  1. Loads weights (`D16`) and the adapter (`D17`) from GPFS at start, compiles (cache in `SC`), and allocates the KV cache.
  2. Accepts HTTP on the UDS and checks the shared key on `/v1/*`.
  3. Validates the body into `ChatCompletionRequest`.
  4. Renders it to a harmony prompt and tokens (`D9`).
  5. Batches requests on the GPU and samples tokens.
  6. Parses the harmony output channels into `reasoning` / `content` / `tool_calls`.
  7. Streams SSE (`D10`) with keep-alives, or returns JSON (`D12`).
  8. Cancels a request when its HTTP connection closes.
- **Location:** On the GPU node in the job, listening on `UDS` only (`--uds`; host and port are then ignored).
- **Ownership:** Project. Prompts are in GPU and host memory only while a request runs. No request logging (off by default).
- **Processes:** the API server process (`vllm serve`) and the `VLLM::EngineCore` child. With TP>1, more worker processes [INFERENCE]. On the test box, killing the tmux session left EngineCore alive holding about 6.5 GB of VRAM; it ignores SIGTERM and needed SIGKILL (T §6).
- **Flags (V §8 sketch, plus G checklist):**

  | Flag | Value | Why |
  | --- | --- | --- |
  | model path | `/gpfs1/pi/<PI>/models/gpt-oss-120b` | Local, offline |
  | `--served-model-name` | `gpt-oss-120b-base` | The base model's name |
  | `--enable-lora --lora-modules` | `catgpt=/gpfs1/pi/<PI>/adapters/catgpt-lora` | `model=catgpt` selects the adapter |
  | `--max-loras` / `--max-lora-rank` | `1` / adapter rank | LoRA buffers cost about 132.7 MB per rank per slot (V §2) |
  | `--tensor-parallel-size` | `1` | LoRA at TP4/8 is broken on ≤0.33.0 |
  | `--tool-call-parser openai --enable-auto-tool-choice` | — | Function calling; turns on the Harmony parser |
  | `--reasoning-parser openai_gptoss` | — | Separates `reasoning` from `content` |
  | `--max-model-len` | 32768 (placeholder) | Context limit per request |
  | `--uds` | `<0700 dir>/vllm.sock` | No TCP listener |
  | `--sse-keep-alive-interval` | `15` | Keeps idle streams alive through proxies |
  | `--disable-fastapi-docs` | — | Hides `/docs` |
  | `--override-generation-config` | `{"max_new_tokens": N}` | Hard output cap, a backstop for the gateway |
  | env `VLLM_API_KEY` | `D8` | Shared secret, `/v1` only |
- **HTTP surface on the socket:** `/v1/chat/completions` and `/v1/models` are used. `/metrics`, `/health`, `/tokenize`, `/invocations`, `/pause` and others are also served **without the key** (G §1; `/metrics` returned 200 without the key on T §6).
- **State held:** weights and adapter in VRAM. KV cache, which holds other users' prefixes (isolated by `cache_salt`). The in-flight request queue. No persistent state.
- **Invariants:**
  - Reachable only through the 0700 socket directory, so only the gateway can connect.
  - Version ≥0.33.0 (README decision 4).
  - No dangerous flags: runtime LoRA updating, `--tool-server demo`, `--grpc-port`, dev mode, prompt embeds, trust-request chat templates, request logging (G §9).
  - TP ∈ {1, 2} while LoRA is on.
  - Health means a real completion succeeds. `/health` alone can be green while the engine hangs (G §3, GHSA-4xqp).

### 3.14 `UDS` — vLLM Unix socket

- **Graph:** `UDS` "--uds socket in 0700 dir"; edges `E8` in, `E9` out.
- **What:** A Unix-domain stream socket file created by vLLM's `bind()`.
- **Does:** It is vLLM's only listener. File permissions on its directory restrict who can connect (G §6, unix(7)).
- **Location:** On the GPU node. Test box: `~/vllm-sock/vllm.sock`. On VACC `$HOME` is on GPFS (`/gpfs1/home/...`, ST), and whether a Unix socket works there and is visible to an ssh session outside the job is **unknown** (T open items). `/tmp` is job-private, so a socket there may be invisible to ssh.
- **Ownership:** Project. The directory is owned by the project NetID, mode 0700.
- **Processes:** none. The file is created by `VL` and removed by the launcher before the next start (`rm -f`, T script).
- **Shape:** a filesystem path (`string`, ≤ 107 bytes on Linux; `sun_path` is 108 bytes including the NUL [unix(7)]). Bytes on the socket are plain HTTP/1.1.
- **Invariants:**
  - Parent directory mode 0700 and owned by the project user.
  - No TCP listener exists alongside it (`ss -ltn | grep :8000` is empty; verified on T §6).
  - The path is stable within a job and published in `X2`.

### 3.15 `TMP` — per-job `/tmp` and `/dev/shm`

- **Graph:** `TMP` "per-job /tmp, /dev/shm wiped at job end"; edge `E14`.
- **What:** Job-private tmpfs or disk namespaces (VACC since 2026-06-10). Their size and backing aren't documented (ST).
- **Does:** Scratch space for vLLM and PyTorch: shared-memory IPC (matters more at TP>1), temp files, and the default tiktoken cache `/tmp/tiktoken-rs-cache` if `TIKTOKEN_ENCODINGS_BASE` is unset (V §6).
- **Location:** The GPU node, inside the job's mount namespace.
- **Ownership:** VACC (mechanism), Project (contents).
- **Invariants:** Nothing in it survives the job. Nothing needed at the next start may live here. The `/dev/shm` size must be enough for TP4 if the BF16 path is chosen (unknown; ask VACC).

### 3.16 `W` — `/gpfs1` PI directory

- **Graph:** `W` "/gpfs1/pi/PI: weights, adapter, SIF, hf cache, tiktoken"; guide `K14`; edges `E12` (read at start), `E15` (staged).
- **What:** The PI group's shared GPFS directory. Backed up (daily per user docs; about 3×/week per the cost page; a **Conflict**, ST). Tier 1 quota: 2 TB soft / 4 TB hard, 1M files soft (ST).
- **Does:** The persistent home for every artifact the job reads.
- **Location:** `/gpfs1/pi/<PI netid>/` on every VACC node. Test box: `/gpfs1 → /home/gpfs1`, bound into Apptainer. **Proposed** layout (paths from V §8 and T):

  ```
  /gpfs1/pi/<PI>/
    containers/vllm-openai_v0.33.0.sif      D18
    models/gpt-oss-120b/                    D16  (≈65.25 GB)
    adapters/catgpt-lora/                   D17  (Proposed: catgpt-<YYYYMMDD>/ + "current" symlink)
    hf/                                     HF_HOME cache
    tiktoken/{o200k_base,cl100k_base}.tiktoken  D19
    run/upstream.json                       X2 (Proposed)
  ```
- **Ownership:** VACC (filesystem), Project/PI group (data).
- **Invariants:**
  - Read-only at serve time. A job never writes artifacts.
  - Artifacts are immutable once published. A new version gets a new path, so a running job never sees a half-written file [INFERENCE].
  - Total size stays under the Tier quota (65 GB weights + 11 GB SIF + adapters fits comfortably).
  - Group-readable, so secrets never go here.

### 3.17 `SC` — scratch

- **Graph:** `SC` "scratch: vllm + apptainer caches"; edge `E13`.
- **What:** `/gpfs2/scratch/<netid>`, linked as `~/scratch`. **Not backed up**, and VACC may delete it "without notice" (ST).
- **Does:** Holds `APPTAINER_CACHEDIR` (image layer cache from `apptainer pull`) and `VLLM_CACHE_ROOT` (torch.compile artifacts, so restarts recompile less).
- **Location:** `~/scratch/apptainer-cache`, `~/scratch/vllm-cache` (V §8). The test box also keeps `serve-*.sh` and `vllm.log` here.
- **Ownership:** Project.
- **Invariants:** Only disposable things live here. Losing it costs startup time, not correctness. Cache keys must match the vLLM version; a new image means a cold cache [INFERENCE].

### 3.18 `FT`, `G1`, `G4` — fine-tune format decision

- **Graph:** `FT` "fine-tune format?" (diamond); `G1` "1x H200 TP1, LoRA or QAT-MXFP4"; `G4` "4x H200 TP4, BF16 merged, 234 GB"; edges `E18`, `E19` (dotted = not preferred), `E20`.
- **What:** A design decision drawn as a node. Not a runtime element.
- **Does:** Fixes the Slurm resource request and the vLLM flags.

  | Outcome | Artifact | GPUs | vLLM flags | MoE kernel | Notes (V §4, §8) |
  | --- | --- | --- | --- | --- | --- |
  | `G1` LoRA | MXFP4 base + PEFT adapter (`D17`) | 1× H200, TP1 (TP2 OK) | `--enable-lora …` | Marlin (forced) | Adapter trained on BF16, served on MXFP4; evaluate before release |
  | `G1` QAT-MXFP4 | One MXFP4 checkpoint (`D16` shape) | 1× H200, TP1 | no LoRA flags | OAI Triton | Extra QAT step with NVIDIA ModelOpt |
  | `G4` BF16 merged | BF16 checkpoint ≈233.7 GB | 4× H200, TP4 (`H200_SXM` preferred) | TP4 | Unquantized | No published recipe; smoke-test. 4× CU; relay overlap needs 8 GPUs |
- **Ownership:** Project.
- **Invariant:** The decision flows one way: `FT` → Slurm request (`E20`) → vLLM flags. Changing it means changing the job script, the GPU constraint and the relay cost together.

---

### 3.19 `VL20`, `W20` — gpt-oss-20b on the research VM

- **Graph:** `VL20` "vllm serve gpt-oss-20b, 127.0.0.1:8000, TP1, A6000"; `W20` "VM disk"; guide node `K15`.
- **What:** a second upstream for the gateway: gpt-oss-20b served by vLLM on the RTX A6000 (48 GB, sm_86) attached to the research VM, for students who can't run the model locally ([README.md § Research VM](README.md#research-vm-gpt-oss-20b-on-the-rtx-a6000)).
- **Does:** the same job as `VL` (§3.13) for the 20b model, without the tunnel, Slurm or walltime.
- **Location:** the `CAMPUS` VM. vLLM on 127.0.0.1:8000; weights, image and tiktoken files on the VM's disk.
- **Ownership:** SAA/ETS (VM, GPU attachment), Project (vLLM process, files).
- **Processes:** `vllm serve` with the recipe's parser flags plus `--host 127.0.0.1 --port 8000 --api-key`. Container runtime not decided.
- **State held:** model weights (13.76 GB), KV cache in GPU memory only.
- **Invariants:** bound to loopback only; `/v1` needs the shared key `D8`; offline at serve time; no prompts logged (§7 invariants 1, 2, 5).

## 4. Components not in the graph (gaps)

### 4.1 `X1` — quota and rate store (valkey)

- **What:** valkey (a Redis-compatible key-value server), installed on the test box (T §9). It doesn't appear in the diagram.
- **Does:** Counters shared by every gunicorn worker: request rate, concurrent streams, and token quota with reserve/settle (G §4).
- **Location:** Campus host, `127.0.0.1:6379` (valkey default port; the test box uses the stock config).
- **Ownership:** Project.
- **Processes:** `valkey-server` (systemd `valkey`). Operations: `valkey-cli ping`, `INCR`/`DECR`/`INCRBY`/`EXPIRE`, Lua for atomic reserve.
- **State held:** `D7`.
- **Invariants:**
  - Loopback only.
  - Reserve and settle are atomic per key.
  - Every reservation is settled or expires (TTL), so a crashed worker can't leak concurrency slots forever (**Proposed**).
  - If valkey is down, the gateway returns 503 (fail closed, **Proposed**).

### 4.2 `X2` — upstream record

- **What:** **Proposed.** A small JSON file (`D20`) that says which job, node and socket vLLM is on right now.
- **Does:** The job writes it after vLLM passes a real completion check. The tunnel supervisor reads it and points the tunnel at that node. The relay needs this (S, option 1: the job "publishes host:port").
- **Location:** `/gpfs1/pi/<PI>/run/upstream.json` (written on the node), read from the campus host over SSH (`cat`, if the tunnel key is allowed to) or pushed some other way. **Uncertain** until VACC answers the SSH questions.
- **Ownership:** Project.
- **Invariants:**
  - Single writer: only the job that is becoming active.
  - Written atomically (write a temp file, then `rename`).
  - `state` moves only `starting → ready → draining → gone`.

### 4.3 `X3` — tunnel supervisor

- **What:** **Proposed.** A systemd service on the campus host that runs `TUN` with `Restart=always` and rebuilds it when `X2` changes.
- **Invariants:** At most one tunnel per local port. Runs as the project service user. Uses `D22`.

### 4.4 `X4` — health prober

- **What:** **Proposed.** A periodic job (systemd timer or cron) that sends a 1-token `/v1/chat/completions` through the full path (`NG` → … → `VL`) with a dedicated internal key.
- **Invariants:** Its key has its own small quota and is excluded from user metrics. It never treats `/health` alone as healthy.

### 4.5 `X5` — key admin tool

- **What:** **Proposed.** A command-line tool on the campus host (not an HTTP route) that issues, lists, revokes and expires keys in `KS`. It uses `issue_key()` from the G §8 sketch.
- **Invariants:** Prints the plaintext key once and never stores it. Only reachable through a shell on the host.

### 4.6 `X6` — compute-node sshd

- **What:** The OpenSSH server on the GPU node. The diagram folds it into edge `E8`.
- **Does:** Ends the tunnel's SSH session and opens the `direct-streamlocal` connection to `UDS`.
- **Ownership:** VACC.
- **Invariants:** Only lets in users with a job on the node, if VACC uses `pam_slurm_adopt` (unknown, G Open question 2). Must allow stream-local forwarding (sshd `AllowStreamLocalForwarding`, default yes in OpenSSH) [INFERENCE].

### 4.7 `X7` — relay job n+1

- **What:** The next 48 h job, submitted by job n with `--dependency=after:$SLURM_JOB_ID+2820` (S).
- **Shape:** another `D14`. It runs the same script with a new node and a new socket.
- **Invariants:** It must not take over in `X2` until it passes a real completion check. Job n drains, then exits. The overlap needs a second GPU set (S).

### 4.8 `X8` — logs

- **What:** nginx access and error logs, gunicorn and gateway logs (`D21`), `~/scratch/vllm.log` (job stdout), and Slurm output files.
- **Invariants:** No keys and no prompt or output text. Log rotation is set up (**Proposed**).

---

## 5. Data objects and their shapes

Each object lists **Where** (nodes and edges), **Owner** and **Invariants**, then its shape and what each field means.

### D1 — user API key (plaintext)

- **Where:** created by `X5`, held by `CL`, sent on `E1`, parsed in `FG`.
- **Owner:** Client holds it; Project issues it.
- **Shape (G §4, §8):**

  ```
  key: string = "cat_" + key_id + "_" + secret     // 60 chars (my arithmetic: 4 + 12 + 1 + 43)
    prefix:  "cat"            // greppable type tag; makes leaked keys findable
    key_id:  string[12]       // secrets.token_hex(6): 12 lowercase hex chars; public lookup ID
    secret:  string[43]       // secrets.token_urlsafe(32): base64url, 256 bits; MAY contain "_" and "-"
  on the wire: header  Authorization: "Bearer " + key
  ```
- **Invariants:**
  - Split on `_` at most twice (the secret can contain `_`).
  - Never stored in plaintext by the Project.
  - Never in URLs or logs.
  - One key belongs to one `user_id`.

### D2 — inbound HTTP request (as seen by nginx and gunicorn)

- **Where:** `E1` (inside TLS), `E2`, `E3`.
- **Shape:**

  ```
  method:  "POST" | "GET"
  path:    "/v1/chat/completions" | "/v1/models"      // anything else stops at nginx (404)
  headers:
    Authorization:     "Bearer <D1>"
    Content-Type:      "application/json"
    Content-Length:    int ≤ 1 MiB (nginx) / ≤ 512 KiB (Flask sketch)
    X-Forwarded-For:   string   // added by nginx: client IP chain
    X-Forwarded-Proto: "https"  // added by nginx
    Host:              string   // the gateway's name; never forwarded to vLLM
  body:    bytes (UTF-8 JSON, shaped like D3)
  WSGI view (in gunicorn/Flask): environ dict (REQUEST_METHOD, PATH_INFO, HTTP_AUTHORIZATION, wsgi.input, ...)
  ```

### D3 — client chat request body

- **Where:** body on `E1`–`E3`. Parsed by `FG` into a Python `dict`.
- **Owner:** Client.
- **Shape (OpenAI chat schema; only the fields the gateway allows are listed):**

  ```
  {
    model?:                 string            // ignored; overwritten with "catgpt"
    messages:               [Message]         // required, non-empty
    stream?:                bool              // true → SSE (D10); else JSON (D12)
    max_completion_tokens?: int ≥ 1           // cap on reasoning + answer tokens
    max_tokens?:            int ≥ 1           // deprecated alias; used only if the above is absent
    temperature?:           float, finite, [0, 2]
    top_p?:                 float, finite, (0, 1]
    seed?:                  int
    stop?:                  string | [string]
    reasoning_effort?:      "low" | "medium" | "high"   // default medium
    tools?:                 [Tool]
    tool_choice?:           "auto"            // the only value vLLM supports for gpt-oss (V §5)
    // everything else (n, stream_options, cache_salt, chat_template*, response_format, ...) is DROPPED
  }
  Message = {
    role:          "system" | "developer" | "user" | "assistant" | "tool"
    content:       string | [ {type: "text", text: string} ] | null
    name?:         string
    tool_calls?:   [ {id: string, type: "function", function: {name: string, arguments: string /* JSON text */}} ]  // assistant only
    tool_call_id?: string                                                                                              // tool only
  }
  Tool = { type: "function", function: { name: string, description?: string, parameters: JSONSchema object } }
  ```
- **Meaning notes:**
  - `system`/`developer` become the harmony system/developer messages (`D9`).
  - The model's role priority is System > Developer > User > Assistant > Tool (V §1).
  - The text model accepts text content only. Image parts should be rejected by the gateway [INFERENCE].
- **Invariants:** all from `FG`: bounded count and length, finite numbers, no booleans used as ints.

### D4 — upstream request body (gateway → vLLM)

- **Where:** `E6`–`E9`. Built by `FG`, read by `VL`.
- **Owner:** Project (derived from client data).
- **Shape:** `D3` after filtering, plus server-set fields:

  ```
  { ...allowed fields of D3, minus max_tokens,
    model:                 "catgpt"                      // SERVED_MODEL_NAME → the LoRA adapter
    max_completion_tokens: int = min(asked, MAX_OUT)     // MAX_OUT = 4096 in the sketch
    cache_salt:            string[64]                    // hex(HMAC-SHA256(SALT_KEY, user_id)); 256 bits
    stream_options?:       { include_usage: true }       // only when stream = true
    include_reasoning:     false                         // Finding: missing from G §8 sketch
  }
  headers: Authorization: "Bearer <D8>", Content-Type: application/json, Host: <tunnel-local>
  ```
- **Invariants:**
  - Every vLLM-only field in here was set by the gateway, never copied from the client.
  - `cache_salt` is the same for every request from one user, different between users, and never shown to the user.

### D5 — key record (in `KS`)

- **Where:** `KS`, read on `E4`, written by `X5`.
- **Owner:** Project.
- **Shape (fields from G §4 "Show the full key once. Store …"; types Proposed):**

  ```
  KeyRecord {
    key_id:      string[12]  PRIMARY KEY      // matches D1.key_id
    digest:      bytes[32]                    // HMAC-SHA256(PEPPER, full D1 string)
    user_id:     string                       // stable owner ID (e.g. NetID or email); input to cache_salt
    owner_label: string?                      // human note: who/what the key is for
    created_at:  timestamp (UTC)
    expires_at:  timestamp (UTC) | null
    revoked:     bool                         // checked on every request
    limits: {
      rpm:              int                   // requests per minute
      max_concurrent:   int                   // open streams
      tokens_per_day:   int                   // completion-token quota (the window is Proposed)
    }
  }
  ```
- **Invariants:**
  - `digest` is computed over the **whole** key string, so changing the prefix or the `key_id` changes it.
  - Several keys can share a `user_id`, and then they share a `cache_salt` [INFERENCE].
  - A revoked or expired record never authenticates.

### D6 — gateway secrets and config (in `SEC`)

- **Where:** `SEC`, read on `E5` at worker start.
- **Shape (env vars from G §8):**

  ```
  GATEWAY_PEPPER_HEX:  string[64] hex → bytes[32]   // HMAC key for D5.digest; never stored with KS
  CACHE_SALT_KEY_HEX:  string[64] hex → bytes[32]   // HMAC key for D4.cache_salt; differs from the pepper
  VLLM_API_KEY:        string[43]                    // = D8; shared secret for /v1 on vLLM
  VLLM_URL:            "http://127.0.0.1:18000"      // the tunnel's local end
  SERVED_MODEL_NAME:   "catgpt"                      // the LoRA name in --lora-modules
  ```
- **Invariants:** file mode 0600. Not in the repo, `ps` output or logs. Changing `VLLM_API_KEY` needs a coordinated job restart.

### D7 — quota and rate counters (in `X1`)

- **Where:** `X1`, read and written by `FG` on every request. **Proposed** layout:

  ```
  rl:{key_id}:{epoch_minute}   int, TTL 120 s      // requests this minute; compare with limits.rpm
  conc:{key_id}                int                 // open streams; INCR at start, DECR in finally
  tok:{key_id}:{YYYYMMDD}      int, TTL 2 days     // completion tokens charged today
  resv:{request_id}            int, TTL 15 min     // reserved max_completion_tokens; deleted on settle
  ```
- **Meaning:** reserve = add `max_completion_tokens` to `tok` and record `resv`. Settle = adjust `tok` by (actual `usage.completion_tokens` − reserved) and delete `resv`. No usage arrived = leave the full reservation charged (G §4).
- **Invariants:**
  - `conc` ≥ 0.
  - Each `resv` is settled at most once.
  - The TTL on `resv` covers requests whose worker died before settling.

### D8 — vLLM shared key

- **Where:** `SEC` (gateway side) and `~/.vllm_key` (mode 600, VACC side). Passed to the job's `VLLM_API_KEY`. Sent on `E6`; checked by `VL` on `/v1/*`.
- **Shape:** `string[43]` from `secrets.token_urlsafe(32)` (T §6).
- **Meaning:** proves the caller is the gateway. It is **not** user auth, and it doesn't protect `/metrics`, `/invocations`, `/pause` and similar routes (G §1).
- **Invariants:**
  - The same value on both sides.
  - Never in argv. **Finding:** it currently is; see §8.
  - `~/.vllm_key` sits in `$HOME` on gpfs1, which is backed up (ST), so copies of the key end up in VACC backups. Rotating it limits the exposure [INFERENCE].

### D9 — harmony prompt and token IDs (inside `VL`)

- **Where:** inside `VL` only (renderer, then engine).
- **Shape:** text rendered in harmony format ([openai/harmony](https://github.com/openai/harmony)), tokenized with `o200k_harmony`:

  ```
  <|start|>system<|message|>…model identity… Reasoning: {effort} …<|end|>
  <|start|>developer<|message|>{system/developer instructions}{tool definitions}<|end|>
  <|start|>user<|message|>{text}<|end|>
  …earlier turns…
  <|start|>assistant
  token_ids: [int] with 0 ≤ id < 201,088     // vocab size (V §1)
  len(token_ids) + max_completion_tokens ≤ --max-model-len
  ```
- **Output side:** the model emits `<|channel|>analysis<|message|>…<|end|>` (reasoning), optional `commentary` messages (tool calls), then `<|channel|>final<|message|>…<|return|>` (the answer). The Harmony parser maps these to `D10`/`D12` fields.
- **Invariants:**
  - Reasoning from earlier assistant turns should be dropped from history (V §1).
  - The token limit is enforced before any GPU work.
  - The prefix-cache key includes `cache_salt`.

### D10 — SSE stream (vLLM → gateway → client)

- **Where:** `E9` back through `E6`, `E3`, `E2`, `E1`. Relayed byte for byte by `FG`.
- **Shape:**

  ```
  HTTP 200, Content-Type: text/event-stream, Cache-Control: no-cache, X-Accel-Buffering: no
  event stream = sequence of:
    "data: " + JSON(ChatCompletionChunk) + "\n\n"
    ": keep-alive\n\n"                  // vLLM comment every 15 s while idle; clients ignore it
    "data: [DONE]\n\n"                  // always last
  ChatCompletionChunk {
    id:      string                     // same for every chunk of one request
    object:  "chat.completion.chunk"
    created: int (unix seconds)
    model:   "catgpt"
    choices: [ { index: 0,
                 delta: { role?: "assistant", content?: string, reasoning?: string, tool_calls?: [ToolCallDelta] },
                 finish_reason: null | "stop" | "length" | "tool_calls" } ]
    usage?:  Usage | null               // only on the last chunk before [DONE], where choices = []
  }
  ToolCallDelta { index: int, id?: string, type?: "function", function: { name?: string, arguments?: string /* fragment */ } }
  ```
- **Meaning notes:**
  - `delta.reasoning` carries the `analysis` channel. With `include_reasoning: false` it is never sent.
  - `finish_reason: "length"` means `max_completion_tokens` ran out. With gpt-oss this can happen while still reasoning, before any `content`.
- **Invariants:**
  - Chunk boundaries on the wire don't match event boundaries, so readers must buffer to `\n\n`.
  - The usage chunk comes only if `include_usage` was forced. It is lost if the stream breaks.

### D11 — usage

- **Where:** last chunk of `D10`, or the top level of `D12`. Read by `FG` to settle `D7`.
- **Shape:**

  ```
  Usage { prompt_tokens: int, completion_tokens: int, total_tokens: int, prompt_tokens_details?: {cached_tokens?: int} | null }
  ```
- **Meaning:** `completion_tokens` counts reasoning and answer tokens together. `total_tokens = prompt_tokens + completion_tokens`. Seen on T §6: `{"prompt_tokens":14,"total_tokens":28,"completion_tokens":14}`.
- **Invariant:** the only trusted source for billing. On `/v1/responses` usage is all zeros, so that route isn't exposed (V §5).

### D12 — non-streaming response

- **Where:** reverse of `E9` … `E1` when `stream` is false.
- **Shape:**

  ```
  ChatCompletion {
    id: string, object: "chat.completion", created: int, model: "catgpt",
    choices: [ { index: 0,
                 message: { role: "assistant", content: string | null, reasoning?: string | null, tool_calls?: [ToolCall] },
                 finish_reason: "stop" | "length" | "tool_calls" } ],
    usage: Usage
  }
  ToolCall { id: string, type: "function", function: { name: string, arguments: string /* JSON text */ } }
  ```
- **Invariant:** no bytes are sent until generation ends, so nginx's 300 s read timeout covers the whole generation (top-level-analysis §4.1).

### D13 — error body

- **Where:** any hop back to `CL`.
- **Shapes seen or required:**

  ```
  vLLM auth failure:      401 {"error": "Unauthorized"}                         (G §1)
  vLLM/OpenAI-style:      {"error": {"message": string, "type": string, "param": string|null, "code": int|string|null}}
  nginx:                  404 / 413 / 503 / 502 / 504  HTML pages from nginx
  Flask abort() default:  HTML page   ← Finding: not OpenAI-shaped
  Required (Proposed) gateway shape to clients:
    {"error": {"message": "<generic text>", "type": "invalid_request_error" | "authentication_error" | "rate_limit_error" | "server_error",
               "param": null, "code": null, "request_id": string}}
  ```
- **Invariants:** no upstream internals (paths, stack traces, usernames; GHSA-hwrm). A `request_id` ties the error to the gateway log.

### D14 — Slurm job spec and job record

- **Where:** script submitted on `LOGIN` → `SLURM` (`E11`). The resource request comes from `E20`.
- **Spec shape (V §8 sketch):**

  ```
  #SBATCH --partition=nvgpu
  #SBATCH --gpus=1                     // 4 for G4
  #SBATCH --constraint=GPU_SKU:H200    // or H200_SXM for TP4
  #SBATCH --cpus-per-task=8
  #SBATCH --mem=128G
  #SBATCH --time=48:00:00              // nvgpu maximum
  relay:  sbatch --dependency=after:$SLURM_JOB_ID+2820 <same script>
  ```
- **Record (from `scontrol show job`; fields used here):** `JobId: int`, `JobName`, `UserId`, `Partition`, `JobState: PENDING|RUNNING|COMPLETING|COMPLETED|TIMEOUT|FAILED|CANCELLED`, `Reason` (for example `PartitionTimeLimit`, `Dependency`, `Resources`), `NodeList: string`, `StartTime`, `EndTime`, `TimeLimit`, `Features`, `Dependency`, `TRES` (cpu, mem, gres/gpu).
- **Job environment used:** `SLURM_JOB_ID: int` (also used for the port in the TCP variant: `20000 + id % 20000`), `CUDA_VISIBLE_DEVICES: "0"` (or a list), and the node name (from `SLURM_JOB_NODELIST` or `hostname`).
- **Invariants:** `TimeLimit` ≤ 48 h. `EndTime − now` decides when to drain. Cost: 1 GPU-minute = 1 CU (A).

### D15 — container launch environment

- **Where:** `APP` → `VL` (`E10`).
- **Shape:**

  ```
  CUDA_VISIBLE_DEVICES=<from Slurm>      // must be re-passed because -e drops it
  HF_HOME=/gpfs1/pi/<PI>/hf
  HF_HUB_OFFLINE=1
  TIKTOKEN_ENCODINGS_BASE=/gpfs1/pi/<PI>/tiktoken
  VLLM_CACHE_ROOT=$HOME/scratch/vllm-cache
  VLLM_API_KEY=<D8>                      // via APPTAINERENV_ or --env-file, not argv
  (optional) VLLM_ENABLE_CUDA_COMPATIBILITY=1
  ```

### D16 — base model directory

- **Where:** `W` → `VL` (`E12`), read once at start.
- **Shape (V §1):** 15 top-level `model-*.safetensors` files totalling 65,248,893,184 bytes, plus `config.json`, generation and tokenizer files. `config.json` key fields: `architectures: ["GptOssForCausalLM"]`, 36 layers, 128 experts with top-4 routing, `vocab_size: 201088`, `max_position_embeddings: 131072`, `quantization_config.quant_method: "mxfp4"` (MoE weights; attention, router, embeddings and `lm_head` stay BF16).
- **Invariants:**
  - `original/` and `metal/` are excluded.
  - For a merged BF16 checkpoint, `quantization_config` must **not** say `mxfp4` (V §4b).

### D17 — LoRA adapter directory

- **Where:** `W` → `VL` (`E12`). Named `catgpt` by `--lora-modules`.
- **Shape (PEFT `save_pretrained` output):** `adapter_config.json` (`r`, `lora_alpha`, `target_modules`, possibly `target_parameters` for the fused expert weights, `base_model_name_or_path`) plus `adapter_model.safetensors`.
- **Invariants:**
  - `r` ≤ `--max-lora-rank`, from the allowed set {1, 8, 16, 32, 64, 128, 256, 320, 512} (V §4).
  - Trained against the same base model.
  - Evaluated against the merged model before release.

### D18 — SIF image

- **Where:** `W` → `APP`.
- **Shape:** one SIF file, about 10.9 GB (the image size, V §6), built from `vllm/vllm-openai:v0.33.0` (`FROM nvidia/cuda:13.0.3-base-ubuntu24.04`). Runscript = `vllm serve`.
- **Invariant:** the version is in the filename. **Proposed:** record its sha256.

### D19 — tiktoken vocab files

- **Where:** `W` → `VL`.
- **Shape:** `o200k_base.tiktoken`, `cl100k_base.tiktoken` in `TIKTOKEN_ENCODINGS_BASE` (V §6).
- **Invariant:** present before the job starts. Otherwise startup fails offline with `HarmonyError`.

### D20 — upstream record (Proposed)

- **Where:** `X2`. Written by the job, read by `X3`.
- **Shape:**

  ```
  {
    "job_id":    int,
    "node":      string,            // e.g. compute node hostname
    "socket":    string,            // absolute path of the UDS
    "model":     "catgpt",
    "adapter":   string,            // adapter path/version actually loaded
    "sif":       string,            // SIF path (+ sha256)
    "started_at": ISO-8601, "ready_at": ISO-8601, "ends_at": ISO-8601,   // ends_at = Slurm EndTime
    "state":     "starting" | "ready" | "draining" | "gone"
  }
  ```

### D21 — gateway log line (Proposed)

- **Shape (fields from G §4):** `{ts, request_id, key_id, user_id, route, status, stream: bool, prompt_tokens, completion_tokens, reserved_tokens, ttfb_ms, duration_ms, upstream_status, finish_reason, client_disconnected: bool}`.
- **Invariant:** no `Authorization` header and no text from messages or outputs.

### D22 — tunnel SSH credential

- **Where:** `SEC` (private key) → `TUN`. Public key in `~/.ssh/authorized_keys` on VACC (if allowed).
- **Shape:** ed25519 keypair. The `authorized_keys` line is `restrict,port-forwarding,command="/bin/false" ssh-ed25519 AAAA… comment` (T §9).
- **Invariant:** it can forward but can't get a shell (verified on T: `whoami` gives no output and exit 1).

---

## 6. Edges

| Edge | mmd source line | From → To | Transport | Data | Invariant on this edge |
| --- | --- | --- | --- | --- | --- |
| `E1` | `CL == "HTTPS + Bearer user key" ==> NG` | client → nginx | TLS over TCP 443 | `D2` carrying `D1` and `D3`; back: `D10`/`D12`/`D13` | TLS only; key in the header only |
| `E2` | `NG == "HTTP/1.1 SSE proxy" ==> GU` | nginx → gunicorn | HTTP/1.1, loopback TCP 8080, keepalive | `D2` plus forwarded headers; back: `D10`/`D12` unbuffered | Allowlisted path, body ≤ cap, no buffering |
| `E3` | `GU ==> FG` | gunicorn → Flask | in-process WSGI call | `environ` → `flask.request`; back: a Response or generator | One thread per request for its whole life |
| `E4` | `FG -- "lookup hash" --> KS` | gateway → key store | library call / local socket | query `key_id` → `D5` | Lookup by `key_id`, then a constant-time digest compare |
| `E5` | `FG -- "read" --> SEC` | gateway → secrets | environment at worker start | `D6` | Read once; never logged |
| `E6` | `FG == "HTTP+JSON SSE, vLLM key" ==> TUN` | gateway → tunnel | HTTP/1.1, loopback TCP 18000 | `D4` with `D8`; back: `D10`/`D12` | No retries; read timeout 600 s; closed in `finally` |
| `E7` | `TUN == "ssh -J jump" ==> LOGIN` | tunnel → login node | SSH (TCP 22) | encrypted SSH session carrying a TCP forward to the node's sshd | One session for all channels; keepalive 30 s |
| `E8` | `LOGIN == "ssh -L to socket" ==> UDS` | login → (node sshd `X6`) → socket | SSH inner session to the node, then `direct-streamlocal` to the socket | opaque HTTP bytes | Socket directory 0700; drawn as one hop, really two |
| `E9` | `UDS ==> VL` | socket → vLLM | Unix stream socket | HTTP request `D4`; back: `D10`/`D12` | Shared key required on `/v1`; other routes open, so the socket must stay private |
| `E10` | `APP --> VL` | container → server | exec inside the container | `D15` environment and flags | `CUDA_VISIBLE_DEVICES` passed; secrets not in argv |
| `E11` | `SLURM -- "sbatch starts job" --> APP` | Slurm → container | slurmd/slurmstepd runs the batch script | `D14` allocation and environment | GPU constraint met; ≤ 48 h |
| `E12` | `VL -- "load at start, offline" --> W` | vLLM ← GPFS | POSIX reads | `D16`, `D17`, `D18` (via APP), `D19` | Offline; artifacts immutable |
| `E13` | `VL -- "compile cache" --> SC` | vLLM ↔ scratch | POSIX read/write | torch.compile cache | Disposable |
| `E14` | `VL --> TMP` | vLLM ↔ tmp/shm | tmpfs | IPC buffers, temp files | Wiped at job end; size unknown |
| `E15` | `HF -. "staged on login node" .-> W` | upstream → GPFS | HTTPS download on the login node | `D16`, `D18`, `D19` | Done before jobs run; versions recorded |
| `E16` | `FG -. "alt: direct route, if VACC opens" .-> VL` | gateway → vLLM directly | TCP to the node's private IP (vLLM `--host <ip>`) | `D4` / `D10` | Only if VACC firewalls the port from other users. Replaces `E6`–`E9` |
| `E17` | `APR -. "approval gates launch" .-> CAMPUS` | approvals → campus zone | email | decisions | No public exposure before approval |
| `E18` | `FT --> G1` | decision | — | — | Preferred outcome |
| `E19` | `FT -.-> G4` | decision | — | — | Fallback outcome |
| `E20` | `G1 -- "sets --gpus / --constraint" --> SLURM` | decision → Slurm | the job script | `D14` resource lines | Must match the vLLM TP size |
| `E21` | `FG == "loopback HTTP SSE, vLLM key" ==> VL20` | gateway → local vLLM | HTTP/1.1, loopback TCP 8000 | `D4` with `D8`; back: `D10`/`D12` | Same rules as `E6`; vLLM bound to 127.0.0.1 only |
| `E22` | `VL20 -- "load at start, offline" --> W20` | vLLM ← VM disk | POSIX reads | gpt-oss-20b weights, image, `D19` | Offline at serve time |
| `E23` | `HF -. "downloaded on the VM" .-> W20` | upstream → VM disk | HTTPS download | weights, image, `D19` | Done before serving; versions recorded |

The Component-guide edges (`K1 → … → K10` and others) repeat the data path for the legend. They carry no data of their own.

---

## 7. Cross-cutting invariants

1. **One public door.** Only `NG:443` is reachable from outside. `GU`, `X1`, `TUN`'s local port and `VL` are reachable only from their own host, or through a 0700 socket.
2. **Credential swap at the gateway.** The user key (`D1`) never goes past `FG`. The vLLM key (`D8`) never reaches the client.
3. **Server-owned fields.** `model`, the token cap, `cache_salt`, `stream_options` and `include_reasoning` are always set by `FG`, never by the client.
4. **Reasoning stays private.** No `reasoning` field reaches `CL`.
5. **No prompt data at rest.** Prompts and outputs exist only in memory along the path. No component logs them.
6. **Every reservation is settled once.** Normal end, client disconnect, upstream error and worker crash (TTL) all close it.
7. **Timeout order.** client timeout > nginx `proxy_read_timeout` (300 s, measured between reads) ≥ vLLM keep-alive interval (15 s, streaming only). httpx `read` (600 s) ≥ nginx's 300 s so the gateway isn't the first to give up [INFERENCE].
8. **Concurrency order.** per-key `max_concurrent` × active keys is limited by gunicorn W × T, which should stay ≤ vLLM's useful batch size.
9. **Single active upstream.** At most one job is `ready` in `X2` at any time.
10. **Artifacts are immutable and versioned.** A job reads exactly the versions recorded in `D20`.
11. **Secrets never in argv, repo, group-readable GPFS paths, or logs.**

---

## 8. Findings

Contradictions found while building this catalog, beyond those in [top-level-analysis.md §4](top-level-analysis.md#4-failure-modes):

1. **Body cap order.** G §9 requires nginx `client_max_body_size` ≤ the Flask limit. The test box has nginx `1m` ([catgpt.conf](test-box-files/nginx/catgpt.conf)) and the G §8 sketch has Flask 512 KiB. Bodies between 512 KiB and 1 MiB pass nginx and then get Flask's HTML 413. Either set nginx to `512k` or raise Flask.
2. **Flask `abort()` returns HTML.** The OpenAI SDK expects `{"error": {...}}` (`D13`). The gateway needs a JSON error handler.
3. **`include_reasoning: false` is missing** from the G §8 sketch (repeated from top-level-analysis because it breaks invariant 4).
4. **The vLLM key goes in as an argument** (`apptainer --env VLLM_API_KEY="$(cat …)"`) in the V §8 sketch and in `serve-qwen.sh`, against G §6. Use `export APPTAINERENV_VLLM_API_KEY="$(cat ~/.vllm_key)"` before `apptainer exec`, or `--env-file`. Not verified on testbox (unreachable while this was written).
5. **`~/.vllm_key` lives on backed-up gpfs1 home** (ST). That's acceptable if the key is rotated per job, but it should be a deliberate choice.
6. **Silk doesn't fit the diagram's campus box.** Silk apps can't run as their own listening service (S), so nginx, gunicorn and a persistent ssh tunnel can't be assumed there. Resolved: the campus box is the project's ETS research VM, which also hosts gpt-oss-20b on an RTX A6000 (`VL20`).
7. **Edge `E8` hides a hop.** The compute node's sshd (`X6`) is where `pam_slurm_adopt`, forwarding policy and socket visibility are decided. It deserves its own box.

---

## 9. Glossary


### Title, introduction and Contents

| Term | What it means | In this system |
| --- | --- | --- |
| **Gateway** | A program that sits at the entrance to a service. Every request passes through it, and it decides whether to let the request in, what to change, and where to send it. | The Flask gateway (`FG`): checks the user's key, enforces limits, cleans the request, and forwards it to the model server. |
| **Process** | One running program on a computer. A program file on disk does nothing until it is started as a process. One program can run as several processes. | nginx, gunicorn, ssh, vLLM, Slurm. Each box in the diagram is backed by one or more processes ("Processes" field in §3). |
| **Invariant** | A rule that must always be true while the system runs. If it's ever false, something is broken or insecure. | "vLLM is reachable only by the gateway", "the user's key never goes past the gateway" (§7). |
| **URL slug** | The short, readable part of a web address that names a specific page or section. It is usually lowercase with hyphens instead of spaces. | The Contents links use them. `#3-components-in-the-graph` is the slug GitHub makes from the heading "3. Components in the graph". |

### §0. How to read an entry

| Term | What it means | In this system |
| --- | --- | --- |
| **API** (Application Programming Interface) | A fixed set of requests one program can send to another, and the answers it gets back. It is a menu for programs instead of people. | cat-GPT offers an API that copies OpenAI's: programs send a chat request and get the model's reply. |
| **Port** | A numbered door on a machine. One computer has one address but up to 65,535 ports, and each running service listens on its own port. | 443 (nginx, public), 8080 (gunicorn, internal), 18000 (tunnel, internal), 22 (SSH), 6379 (valkey, internal). |
| **VACC** (Vermont Advanced Computing Center) | UVM's shared supercomputer cluster: many powerful machines, shared by many researchers, managed by VACC staff. | Where the model actually runs, on an H200 GPU machine (zone `VACC`). |

### §1. Graph index

| Term | What it means | In this system |
| --- | --- | --- |
| **The machines involved** | The physical or virtual computers the service spans. | **User machine:** whoever calls the API (laptop, server). **Campus host / research server:** a UVM virtual machine running nginx, gunicorn, Flask and the tunnel (zone `CAMPUS`). **VACC login node:** the cluster's front door, used only to pass the connection through. **VACC GPU node:** the machine with the GPU where vLLM runs, a different one every 48 hours. **GPFS storage:** VACC's shared disks. **Test box:** a local stand-in for all of the above, used for practice. |
| **TLS / SSL** | The encryption that puts the "S" in HTTPS. It scrambles traffic so no one in between can read or change it, and a **certificate** proves the server is who it claims to be. SSL is the old name; TLS is the current version. | nginx handles TLS on port 443. Everything between the user and nginx is encrypted. |
| **HTTP ports (80, 443)** | The standard doors for web traffic: 80 for plain HTTP, 443 for encrypted HTTPS. | Only 443 is open. 80 is closed on purpose. |
| **Localhost / loopback (`127.0.0.1`)** | A special address that always means "this same machine". Traffic sent there never leaves the computer, so nothing outside can reach a service that only listens on it. | gunicorn (`127.0.0.1:8080`) and the tunnel (`127.0.0.1:18000`) listen only on loopback. |
| **Flask** | A popular Python toolkit for writing web services. | The gateway is written in Flask (version 3.1.3). |
| **API key** | A long secret string that works like a password for a program. Whoever presents it is treated as that user. | Each cat-GPT user gets one (`D1`). It also identifies whose usage to count. |
| **Secret** | Any value that must stay hidden because knowing it gives power: passwords, keys, peppers. | The pepper, the salt key, the vLLM shared key, and the tunnel's SSH key (`SEC`, `D6`, `D8`, `D22`). |
| **SSH** (Secure Shell) | An encrypted way to log in to or connect to another machine. It can also carry other traffic inside its encrypted connection; that is a **tunnel**. | The tunnel (`TUN`) carries the gateway's requests through VACC's login node to the GPU node. |
| **Slurm / job** | VACC's scheduler. You ask it for resources (for example "1 GPU for 48 hours") and it decides when and where your **job** (the program you asked to run) runs. | The model server runs as a Slurm job that has to be replaced every 48 hours. |
| **GPU** (Graphics Processing Unit) | A chip with thousands of small cores that do math in parallel. It was built for graphics and is now the standard hardware for AI models. | The model runs on an NVIDIA H200 (141 GB of GPU memory). The test box has an RTX 3070. |
| **Container** (Apptainer) | A sealed package holding a program plus everything it needs (libraries, settings), so it runs the same on any machine. Apptainer is the container tool VACC allows (it has no Docker). | vLLM runs inside an Apptainer container (`APP`) made from the official vLLM image. |
| **Server** | Either a program that waits for requests and answers them, or the computer it runs on. | vLLM is the "model server"; nginx is a "web server". |
| **Unix socket** | A connection point that is a file on the machine's disk instead of a numbered port. Only users allowed to open that file's folder can connect. | vLLM listens on a socket in a folder only the project can open (`UDS`), so other people on the shared GPU machine can't reach it. |
| **Filesystem / GPFS** | Where files are stored. GPFS is VACC's shared storage system, visible from every VACC machine. | Model weights, the adapter and the container image live on GPFS (`W`); caches live on scratch (`SC`). |
| **Multi-GPU systems / tensor parallelism (TP)** | Splitting one model across several GPUs that work on every request together. "TP4" means 4 GPUs share the work. It's needed when the model doesn't fit on one GPU. The GPUs are connected by fast links (NVLink/NVSwitch). | The LoRA plan uses 1 GPU (TP1). A full BF16 fine-tune would need 4 GPUs (TP4), costing 4 times as much (§3.18). |
| **Quota** | An allowance that runs out, such as "50,000 tokens per day". | Per-key token and request limits, tracked in valkey (`X1`, `D7`). |
| **Daemon (names ending in "d")** | A program that runs in the background all the time, waiting to do its job. Unix names often end in "d" for daemon. | `sshd` (accepts SSH connections), `slurmd`/`slurmctld` (Slurm on each node / the central controller), `munged` (Slurm's authentication helper). nginx and valkey are daemons too, without the "d". |

### §3.1 `CL` — API clients

| Term | What it means | In this system |
| --- | --- | --- |
| **SDK** (Software Development Kit) | A ready-made library that makes an API easy to use from code, so programmers don't have to build raw requests by hand. | Users call cat-GPT with OpenAI's official Python SDK and just point it at our address. |
| **URL** (web address) | The full address of something on the web. Parts: `https://` (protocol), `testbox` (host), `:443` (port, usually hidden), `/v1/chat/completions` (path), optional `?a=b` (query) and `#section` (fragment). | Users set `base_url = https://<gateway>/v1`. Keys must never go in the query part, because servers log it. |
| **HTTP / HTTPS** | The language browsers and programs use to ask web servers for things: a **method** (GET = fetch, POST = send), a path, **headers** (labelled extra details) and a **body** (the content). HTTPS is HTTP inside TLS encryption. | Every hop up to vLLM speaks HTTP (`D2`); the public hop is HTTPS. |
| **Model** | The trained AI system that turns input text into output text. "Model" can also mean the name a request uses to pick which one answers. | gpt-oss-120b plus the cat-GPT fine-tune. Requests always end up using the name `catgpt`, because the gateway sets it. |
| **Authorization header / Bearer** | The labelled line in a request that carries credentials. "Bearer" means "whoever bears (holds) this token is allowed in". Strictly, **authentication** is proving who you are and **authorization** is what you're allowed to do; this header serves the first. | `Authorization: Bearer cat_…`. The gateway checks it and then replaces it with the internal vLLM key. |
| **JSON** | A plain-text format for structured data: `{"name": "value", "list": [1, 2]}`. | Requests and responses are JSON (`D3`, `D4`, `D12`). |
| **SSE / streaming** | Server-Sent Events: instead of one reply at the end, the server sends a series of small messages as soon as each piece is ready, so text appears word by word. | With `stream: true`, the answer arrives as many `data: {...}` messages ending in `data: [DONE]` (`D10`). |

### §3.2 `HF` — Hugging Face Hub and Docker Hub

| Term | What it means | In this system |
| --- | --- | --- |
| **Weights** | The billions of numbers learned during training. They *are* the model's knowledge, stored as large files. | gpt-oss-120b's weights are about 65 GB (`D16`). The fine-tune adds a small adapter (see LoRA). |
| **Hashing / SHA-256** | A hash function turns any input into a fixed-size "fingerprint". The same input always gives the same fingerprint, but you can't work backwards from the fingerprint to the input. SHA-256's fingerprint is 32 bytes (64 hex characters). | Used to fingerprint files (to prove a download is unchanged) and, keyed with the pepper, to store API keys safely (see HMAC). |

### §3.4 `NG` — nginx

| Term | What it means | In this system |
| --- | --- | --- |
| **Proxy** | A middleman that receives a request on someone's behalf and passes it on. | Several hops here are proxies: nginx, the gateway, and the SSH tunnel. |
| **Reverse proxy** | A proxy that stands in front of *servers* (rather than in front of users). The outside world only ever talks to it, and it forwards allowed requests to the hidden servers behind it. | nginx (`NG`): the only public-facing program. It forwards two allowed paths to gunicorn and answers everything else with 404. |
| **HTTP route** | A path on a server that does something specific, such as `/v1/chat/completions`. An **allowlist** of routes means only listed paths are accepted. | Only `/v1/chat/completions` and `/v1/models` get through. vLLM's risky routes (`/metrics`, `/pause`, …) are never reachable from outside. |
| **IP address** | A machine's number on a network, like a street address. IPv4 form: four numbers 0–255, e.g. `100.87.154.14`. | nginx limits requests per client IP. The test box is `100.87.154.14` on Tailscale. The direct-route option (`E16`) would use the GPU node's private IP. |
| **Buffer / buffering** | Temporarily holding data before passing it on, to send it in bigger pieces. Good for efficiency, bad for live streaming, because the user waits for the buffer to fill. | Buffering is turned **off** in nginx (`proxy_buffering off`, `X-Accel-Buffering: no`) so each word reaches the user immediately. |
| **HTTP status codes** | Three-digit result numbers on every reply. 2xx = success, 4xx = the caller's mistake, 5xx = a server-side problem. | **200** OK. **401** bad or missing key. **404** no such path. **413** request too big. **429** over your limit. **502** the next hop is down. **503** temporarily unavailable or rate-limited (nginx). **504** the next hop took too long. |
| **State** | Information a component remembers between requests. "Stateless" means it remembers nothing. | nginx keeps only per-IP rate counters. The gateway is stateless; its state lives in the key store and valkey. vLLM holds the model in memory but nothing permanent ("State held" fields). |
| **Rate limit** | A cap on how often someone may make requests, e.g. 10 per second. | nginx limits per IP address; the gateway limits per key. |
| **Timeout** | How long a program waits before giving up. Several hops each have their own timeout, and the shortest one wins. | nginx gives up after 300 s of silence, the gateway's connection to vLLM after 600 s. vLLM sends an empty "keep-alive" every 15 s while streaming so silence never gets that long. |

### §3.5 `GU` — gunicorn

| Term | What it means | In this system |
| --- | --- | --- |
| **WSGI** (Web Server Gateway Interface) | The Python standard for how a web server hands requests to a Python web app and gets replies back. It lets you combine any WSGI server with any WSGI app. | gunicorn (the server) runs Flask (the app) through WSGI. |
| **Threads** | Several lines of work inside one process that run at the same time. Here each thread looks after one request from start to finish. | gunicorn's `gthread` mode: W processes × T threads = the maximum number of requests (including open streams) at once. |
| **Events / event loop** (gevent) | A different way to juggle many connections: one worker keeps switching to whichever connection has something to do, instead of tying up a thread per connection while it waits. | gunicorn's `gevent` mode is the option if many slow users must be held open at once. |
| **systemd** | The Linux service manager. It starts background services at boot and restarts them if they crash. | Proposed home for gunicorn, the tunnel supervisor and the health prober. |

### §3.6 `FG` — Flask gateway

| Term | What it means | In this system |
| --- | --- | --- |
| **Key structure** | API keys are built from parts, so they can be looked up quickly and recognised if leaked. | `cat_` + **key_id** (12 characters, public, used to find the record) + `_` + **secret** (43 random characters, 256 bits). 60 characters in total (`D1`). |
| **HMAC** | A hash mixed with a secret key, so only someone holding that key can produce or check the fingerprint. | The stored form of each API key, and each user's cache salt. |
| **Salting** | Mixing an extra value into data before hashing it, so identical inputs don't give identical fingerprints and fingerprints can't be compared across contexts. | Here it means vLLM's `cache_salt`: a per-user value (64 characters, from HMAC) that stops one user from guessing another user's prompts by timing how fast cached text comes back. |
| **Cache** | A store of recent results kept so they can be reused instead of recomputed. | vLLM caches the work done on prompt text it has seen before (the "prefix cache"); the compile cache on scratch speeds up restarts. |
| **Token** | The unit models read and write: a word or piece of a word (roughly ¾ of an English word on average). Limits and usage are counted in tokens. | Each request has an output cap (4,096 in the sketch) and usage is billed per token (`D11`). "Token" can also mean a credential string, as in "Bearer token". |
| **Environment variable** | A named setting handed to a program when it starts, outside its code, such as `VLLM_API_KEY=...`. | Secrets and settings reach the gateway and vLLM this way (`D6`, `D15`). |

### §3.7 `KS` — API key store

| Term | What it means | In this system |
| --- | --- | --- |
| **Pepper** | One secret value mixed into **every** stored key fingerprint and kept *separately* from the database. A stolen database is then useless without the pepper. | 32 random bytes in the gateway's secrets file (`D6`). Losing it invalidates every key, so it is backed up separately. |

### §3.8 `SEC` — gateway secrets

| Term | What it means | In this system |
| --- | --- | --- |
| **Command-line arguments (argv) / `ps`** | The words typed after a program's name when starting it. On Linux, any user on the machine can see them with the `ps` command. | That's why secrets must not be passed this way. Finding §8.4: the vLLM key currently is. |

### §3.9 `TUN` — SSH tunnel (client side)

| Term | What it means | In this system |
| --- | --- | --- |
| **TCP** | The basic internet method for a reliable two-way connection between two programs. Data arrives complete and in order. HTTP and SSH both run on top of it. | gateway → tunnel (port 18000), tunnel → login node (port 22), nginx → gunicorn (port 8080). |
| **Encryption** | Scrambling data so only someone with the right key can read it. | TLS encrypts user ↔ nginx; SSH encrypts gateway ↔ VACC. |

### §3.11 `SLURM` — Slurm on VACC

| Term | What it means | In this system |
| --- | --- | --- |
| **Queue** | A waiting line. Jobs or requests wait their turn when resources are busy. | Slurm's job queue (the next 48 h job may wait). vLLM's request queue when the GPU is full. gunicorn's waiting connections when all threads are busy. |
| **CUDA** | NVIDIA's software layer that lets programs use the GPU. The CUDA version inside the container must be supported by the GPU driver on the machine. | The vLLM 0.33.0 image uses CUDA 13, which needs NVIDIA driver R580 or newer on VACC (unconfirmed). |

### §3.13 `VL` — vLLM server

| Term | What it means | In this system |
| --- | --- | --- |
| **Batching** | Processing many requests together in one pass instead of one at a time. GPUs are much more efficient this way. | vLLM keeps adding and removing users' requests from a running batch, so many people share one GPU at once. |
| **LoRA** (Low-Rank Adaptation) | A small add-on file (an **adapter**) that adjusts a big model's behaviour without changing or copying its full weights. | The cat-GPT fine-tune is planned as a LoRA adapter named `catgpt` on top of gpt-oss-120b (`D17`). |
| **KV cache** | GPU memory where the model keeps its working notes about the text in each conversation so far. It sets how many conversations, and how long, can run at once. | Whatever GPU memory is left after the weights; it limits how many users and how much context fit (V §2). |

### §4.1 `X1` — quota and rate store (valkey)

| Term | What it means | In this system |
| --- | --- | --- |
| **Fail closed / fail open** | What a safety check does when it breaks. Fail closed refuses everything (safe but down); fail open lets everything through (up but unprotected). | If valkey is down, the gateway should refuse requests (503) rather than serve without limits (Proposed). |

### Background (not used in this document)

| Term | What it means | Relation to this system |
| --- | --- | --- |
| **MAC address** | A hardware ID burned into each network card, written like `a4:bb:6d:12:34:56`. It's only used inside one local network and never travels across the internet. | Not used by cat-GPT. On a home or campus network, the router may use it to hand out the same IP each time (the test box gets its campus IP from DHCP, which is based on its MAC). |
| **Subnet** | A block of neighbouring IP addresses that form one network, written as a start address plus size, e.g. `10.11.104.0/24` (256 addresses). | `127.0.0.0/8` is the loopback block. Tailscale gives devices addresses from `100.64.0.0/10`, which is why the test box is `100.87.154.14`. VACC's GPU nodes sit on a private subnet not reachable from campus, which is why the design needs a tunnel (or a VACC firewall opening, `E16`). |
