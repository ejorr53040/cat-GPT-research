#!/bin/bash
# Laptop stand-in for vLLM on the research VM: same port, model name and per-person keys.
set -euo pipefail

# One key per line; "# name" lines are comments. Lives outside the repo because it is secret.
KEYS=~/.config/catgpt/keys
[[ -s $KEYS ]] || { echo "no keys in $KEYS" >&2; exit 1; }

# -c is shared by the -np slots: 2 chats x 16k tokens each.
exec "${LLAMA_SERVER:-llama-server}" -m "${MODEL:-$HOME/models/gpt-oss-20b-MXFP4.gguf}" --alias gpt-oss-20b \
  --host 127.0.0.1 --port 8000 --api-key-file "$KEYS" \
  -c 32768 -np 2 -ngl 99 --n-cpu-moe 12
