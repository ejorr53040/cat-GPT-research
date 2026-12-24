# catgpt-orca

Production deployment for cat-GPT: gpt-oss served with vLLM behind a Flask API-key gateway.

Do not commit here. This repo is generated from the `deploy/` folder of [cat-GPT-research](https://github.com/ejorr53040/cat-GPT-research), where all research, docs, and development live. Changes go through research's `dev` -> `staging` (testbox) -> `prod`, then get pushed here as `main` (prod).

## Run it on a laptop

client → nginx (TLS, only `/v1/chat/completions` and `/v1/models`) → llama-server (API keys), standing in for vLLM.

One-time setup, kept outside the repo because it is secret:

```sh
umask 077; mkdir -p ~/.config/catgpt/tls
printf '# %s\ncat_%s\n' yourname "$(openssl rand -hex 24)" >> ~/.config/catgpt/keys
openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost,IP:127.0.0.1 \
  -keyout ~/.config/catgpt/tls/catgpt.key -out ~/.config/catgpt/tls/catgpt.crt
```

Start each in its own terminal, from this folder. Set `LLAMA_SERVER` if `llama-server` is not on your PATH, and `MODEL` to use a GGUF other than `~/models/gpt-oss-20b-MXFP4.gguf`.

```sh
./serve-local.sh
docker run --rm --name catgpt-nginx --network host \
  -v "$PWD/nginx.conf:/etc/nginx/conf.d/default.conf:ro" \
  -v "$PWD/mock-ui.html:/usr/share/nginx/html/mock-ui.html:ro" \
  -v ~/.config/catgpt/tls:/etc/nginx/tls:ro nginx:stable-alpine
```

For a chat page, open https://localhost:8443/mock, accept the self-signed certificate warning and paste a key. It is a development stand-in for the real frontend; leave out the `mock-ui.html` line and the page is a 404.

Then:

```sh
curl -N --cacert ~/.config/catgpt/tls/catgpt.crt https://localhost:8443/v1/chat/completions \
  --oauth2-bearer "$(sed -n 2p ~/.config/catgpt/keys)" \
  --json '{"messages":[{"role":"user","content":"hi"}],"stream":true}'
```

Check keys, blocked routes and streaming, here or on any other host:

```sh
export KEY=$(sed -n 2p ~/.config/catgpt/keys)
export CURL_CA_BUNDLE=~/.config/catgpt/tls/catgpt.crt   # self-signed certificate only
./smoke-test.sh https://localhost:8443
```
