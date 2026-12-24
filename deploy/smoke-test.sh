#!/bin/bash
# Check a running deployment from the client side: KEY=cat_... ./smoke-test.sh https://localhost:8443
# For a self-signed certificate, also set CURL_CA_BUNDLE to the .crt file.
set -euo pipefail
URL=${1:?usage: KEY=cat_... $0 https://host}
: "${KEY:?set KEY to a valid API key}"
CHAT='{"model":"gpt-oss-20b","messages":[{"role":"user","content":"Count from 1 to 100."}],"max_tokens":200,"stream":true}'
fails=0

check() { # name, expected, actual
  if [[ $2 == "$3" ]]; then echo "ok    $1"; else echo "FAIL  $1: expected $2, got $3"; fails=$((fails + 1)); fi
}
# The key goes in through a file descriptor, because command-line arguments show up in ps.
auth() { local k=$1; shift; curl -sS --max-time 300 -H @<(printf 'Authorization: Bearer %s\n' "$k") "$@"; }
status() { auth "$@" -o /dev/null -w '%{http_code}' || true; }

check "valid key lists models" 200 "$(status "$KEY" "$URL/v1/models")"
check "wrong key is rejected" 401 "$(status wrong "$URL/v1/chat/completions" --json "$CHAT")"
check "empty key is rejected" 401 "$(status "" "$URL/v1/chat/completions" --json "$CHAT")"
for path in / /slots /metrics /v1/completions /invocations; do
  check "$path is blocked" 404 "$(status "$KEY" "$URL$path")"
done

# Tokens must arrive one by one: count chunks that came at least 1 ms after the one before.
chunks=0 spaced=0 prev=0 last=
while IFS= read -r line; do
  [[ $line == data:* ]] || continue
  now=${EPOCHREALTIME/[.,]/}
  if ((now - prev >= 1000)); then spaced=$((spaced + 1)); fi
  chunks=$((chunks + 1)) prev=$now last=${line%$'\r'}
done < <(auth "$KEY" -N "$URL/v1/chat/completions" --json "$CHAT")
check "stream finishes" "data: [DONE]" "$last"
check "stream is not buffered ($spaced of $chunks chunks spaced out)" yes "$( ((chunks > 20 && spaced * 2 > chunks)) && echo yes || echo no)"

# Three chats at once on one key. Fails if someone else is using the same key right now.
codes=$(for _ in 1 2 3; do echo "$(status "$KEY" "$URL/v1/chat/completions" --json "$CHAT")" & done; wait)
check "third chat at once is refused" "200 200 429" "$(sort <<<"$codes" | xargs)"

((fails == 0)) || { echo "$fails failed"; exit 1; }
