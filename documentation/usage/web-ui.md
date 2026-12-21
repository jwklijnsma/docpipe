# Web UI

```bash
docpipe --ollama http://ollama.example.internal:11434 serve --root ~/git --open
```

It prints a link with an access token (`http://localhost:8770/?token=…`); open
it once and the token becomes a cookie.

[![The docpipe web UI: a generated page in Dutch](../assets/screenshots/docs-nl.png){ loading=lazy }](../assets/screenshots/docs-nl.png)

## What you can do

- **See every source** under `--root`: every chart, manifest folder, Argo CD
  repo, Ansible project or other project, with its type.
- **Upload a ZIP** (button or drag and drop) to document something that is not
  on the server. A GitHub "Download ZIP" works as-is.
- **Generate docs**: pick the language to write in and the ones to translate to,
  fast mode, rebuild, or a dry run. Jobs go into a **queue on the server** and
  keep running when you close the page. The **Jobs** button in the top bar
  shows progress, the log and a Cancel button, and you get a notification when
  they finish.
- **Read the docs** in the browser per language, with links between pages, or
  as Markdown.
- See the **QA warnings** of the last run.
- **Download** all docs as a ZIP (`docs/` + `mkdocs.yml`: unzip and
  `mkdocs serve`, or copy into your docs repo), or a single page.
- Pick the **model** in the top bar from what your Ollama has.

=== "Options"

    [![Options: write in Dutch, also translate to English](../assets/screenshots/options.png){ loading=lazy }](../assets/screenshots/options.png)

=== "Reference table"

    [![The values table, rendered from values.yaml; the password is redacted](../assets/screenshots/docs-values.png){ loading=lazy }](../assets/screenshots/docs-values.png)

=== "English"

    [![The same page, translated to English](../assets/screenshots/docs-en.png){ loading=lazy }](../assets/screenshots/docs-en.png)

=== "Run & QA"

    [![The last run: result, QA warnings and the pages written](../assets/screenshots/run-qa.png){ loading=lazy }](../assets/screenshots/run-qa.png)

## Workspaces and config

Each source gets its own workspace in `~/.cache/docpipe` (`--state-dir`) with
its cache and pages; the repositories themselves are only read.

`-c config.yaml` (house rules, glossary, languages, Ollama endpoints) is used as
the base for every run; its `sources` and `publish` sections are ignored here.

```bash
docpipe -c config.yaml serve --root ~/git
```

## Uploads

| Setting | Default |
|---|---|
| Largest ZIP | 100 MB (`--max-upload-mb`) |
| Kept for | 7 days (`--upload-keep-days`, `0` = keep) |
| Off | `--no-upload` |

Uploaded ZIPs are unpacked defensively: no paths outside the folder, no
symlinks, no `.git`, and zip-bomb limits.

## Security

- It listens on `127.0.0.1` by default, and every API call needs the token
  (`--token` or `$DOCPIPE_WEB_TOKEN`; a placeholder like `change-me` is refused).
- POSTs need a custom header and the same origin.
- Only folders under `--root` and uploads are reachable.
- The Ollama endpoints cannot be changed from the browser.
- `--no-auth` only works with a localhost `--bind`.

For remote use prefer an SSH tunnel (`ssh -L 8770:localhost:8770 gpu-box`) or a
TLS reverse proxy.

To run the UI as a service, see [Container and systemd](../deploy/container.md).

## Single sign-on behind a reverse proxy (authentik)

Put the web UI behind a reverse proxy that does forward auth (for example Traefik's
`forwardAuth` middleware with an authentik proxy provider) and tell docpipe which proxy to
trust. Requests from that proxy that carry the signed-in user's name are let in without
the access token; everything else still needs the token.

| Variable | Default | Meaning |
|---|---|---|
| `DOCPIPE_TRUSTED_PROXIES` | *(empty: SSO off)* | Comma-separated IPs/CIDRs of the reverse proxy, e.g. `192.168.1.10` |
| `DOCPIPE_SSO_HEADER` | `X-authentik-username` | Header the proxy sets to the signed-in user |
| `DOCPIPE_SSO_URL` | *(empty)* | Shown as **Sign in with SSO** on the token page, e.g. `https://docpipe.example.com/` |

Only trust a proxy that **overwrites** the header on every request (Traefik does this
for every header in `authResponseHeaders`), and make sure the app's port can't be
reached around the proxy by anything you don't trust.

### Token login off with single sign-on
While single sign-on (OIDC) is on, the login page shows only the SSO button: the token box, the `?token=` link and the
token cookie are off. Scripts and CI keep working with `Authorization: Bearer <token>`.

### Limit where the token works
| Variable | Default | Meaning |
|---|---|---|
| `DOCPIPE_API_ALLOWED_IPS` | *(empty: any address)* | Comma-separated IPs/CIDRs, e.g. `192.168.1.10, 10.0.0.0/8`. When set, a request that authenticates with the token from any other address is refused. An entry that is not an address or network is ignored and logged; a list with only such entries lets nobody in. A single sign-on session is not checked. |
| `DOCPIPE_TRUST_PROXY` | `0` | `1` behind a reverse proxy: the client address is then the **last** `X-Forwarded-For` entry (the one your proxy added). Only set it when every request passes through such a proxy. |
