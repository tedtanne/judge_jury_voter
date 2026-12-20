---
title: Model providers
description: How to run JJV on public model APIs with your own keys, and how to send several models' answers through the panel.
status: draft
updated: 2026-12-19
---

# Model providers

This page is optional. Native JJV needs none of it: `jjv review ...` runs on the Claude Agent SDK, with no settings file or provider keys. See [Ways to run JJV](../README.md#ways-to-run-jjv).

The harness assumes nothing about who runs it. Every provider, Claude included, is reached through its public API with your own key. Nothing here has run against a live provider yet; the tests use simulated replies.

## Setup

1. Copy the settings file: `cp docs/providers.example.json ~/.jjv/providers.json`.
2. Check the model name and the price per million tokens for each provider you use. The example ships with each provider's strongest model and its list price, checked against the providers' own pages on 2026-12-06. Change them if needed:

   | Provider | Model | USD per million tokens, in / out |
   |---|---|---|
   | `claude` | `claude-opus-5-5` | 4 / 20 |
   | `openai` | `gpt-6-astra` | 10 / 50 |
   | `xai` | `grok-4.7` | 2 / 6 |
   | `gemini` | `gemini-4-carbon` | 4 / 20 |

   Prices are required, because these APIs report tokens rather than dollars, so a spending limit cannot work without them. Models and prices change, so check them against each provider's price list. xAI bills prompts of 200K tokens or more at double these rates, and the spending limit uses the base rate. Each entry's `comment` field is a note for you; JJV ignores it.
3. Put keys in a `.env` file or your environment, never in the settings file: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `XAI_API_KEY`, `GEMINI_API_KEY`. See [Keys in a .env file](#keys-in-a-env-file).
4. Install the `live` extra, as in [Install](../README.md#1-install): `pip install "judge-jury-voter[live]"`, or `pip install -e ".[live]"` from a checkout.

## Keys in a .env file

`jjv` and `jjv-mcp` read `.env` files at startup, so keys need not live in a shell profile. Copy [`.env.example`](../.env.example) to `.env` and fill in the keys you use. Three files are read, and a variable already set in the environment always wins over all of them:

| File | What it may set |
|---|---|
| The file named by `JJV_ENV_FILE` | Anything. It must exist. |
| `~/.jjv/.env` | Anything, `JJV_` settings included |
| `.env` in the directory `jjv` runs in | Only names ending in `_API_KEY` |

The current directory gets less trust because JJV is often run inside a repository it is reviewing. A `.env` there could otherwise set `ANTHROPIC_BASE_URL` or `JJV_PROVIDERS_FILE` and send your keys to someone else's server. A `JJV_` setting found there is ignored with a note on stderr. Empty values set nothing, so a copied `.env.example` does not hide a Claude Code sign-in. `.env` and `.env.*` are gitignored, except `.env.example`.

An MCP client starts `jjv-mcp` in a directory of its choosing, so for the server, `~/.jjv/.env` or `JJV_ENV_FILE` is the dependable place.

## Ask several models, then run the panel

```bash
jjv review plan.md --panel "Thinkers Panel" \
  --consult claude,openai,xai,gemini --consult-usd 2
```

Each model answers first. Their answers are shuffled, labeled "Model 1", "Model 2", and added to the subject, so the Judges can weigh them without knowing the brand. The panel then runs as usual. A run saves `<run id>.opinions.json` beside its record, with each model's words and label. If the worst case would pass `--consult-usd`, nothing is sent.

Your content goes to every provider you name, under that provider's terms.

## Run the Judges on a provider

```bash
jjv review plan.md --panel "Thinkers Panel" --judge-provider openai
```

Without `--judge-provider`, Judges run on the local Claude Agent SDK, as before. `--repo` works only with that backend, because the guard that keeps file tools inside a repository is built on its hooks. Judges on a provider use one model for the whole panel, and read only the subject.

## Add another service

Any service that speaks the OpenAI chat format needs only settings:

```json
{"local": {"format": "openai", "model": "my-model", "api_key_env": "MY_KEY",
           "base_url": "http://localhost:8080/v1/chat/completions",
           "usd_per_mtok_in": 0.01, "usd_per_mtok_out": 0.01}}
```

`base_url` must be https, except on localhost, so a key is not sent in the clear. Optional fields are `limit_field`, the name of the service's output limit, and `max_output_tokens`.

## MCP server

The server lets Claude Code, Claude Desktop and other MCP clients call JJV. It runs on your machine over stdio:

```bash
pip install -e ".[live]"
jjv-mcp
```

Most clients take a command and its environment. Use the full path to `jjv-mcp` (`which jjv-mcp`), since clients rarely inherit your shell's `PATH`:

```json
{"mcpServers": {"jjv": {"command": "/path/to/.venv/bin/jjv-mcp",
                        "env": {"JJV_MCP_PAID": "0"}}}}
```

The README's [Set up the MCP server](../README.md#set-up-the-mcp-server) has the `claude mcp add` one-liner.

**Free tools** never call a model: `list_panels`, `list_archetypes`, `list_providers`, `get_limits`, `get_run`, `explain_run`, and `settle`, which replays the bargain on a saved run at a different budget.

**Paid tools** are `review` and `generate`. An AI client would be choosing when to spend, so they are off unless you set `JJV_MCP_PAID=1`. Each returns a job id at once, and `get_run` reports progress. `review` takes `consult_models` to ask several providers first.

| Setting | Default | Meaning |
|---|---|---|
| `JJV_MCP_DEFAULT_USD` | 1 | Limit for a run that names none |
| `JJV_MCP_MAX_USD` | 5 | Most any one run may be given |
| `JJV_MCP_TOTAL_USD` | 20 | Most the server may commit before it restarts |
| `JJV_MCP_MAX_JOBS` | 2 | Runs at once |
| `JJV_MCP_REPOS` | none | `name=/path` pairs Judges may read |
| `JJV_JUDGE_PROVIDER` | none | Run Judges on this provider |
| `JJV_PROVIDERS_FILE` | `~/.jjv/providers.json` | Models and prices |
| `JJV_STORE` | `~/.jjv/runs` | Run records |

A client cannot change these. Limits are soft, because a model call in flight finishes, so a run can pass its limit somewhat. The total allowance resets when the server restarts. Links from a client must resolve to public addresses, though a name that changes address between the check and the fetch can still get past this. Findings can quote the subject, so a client should treat them as data, not instructions.

## For developers

`jjv/harness.py` is the layer the CLI uses, and it is where an MCP server or web view should connect: `load_providers`, `consult`, `with_opinions` and `make_backend`. Each backend has the same `ask(Request) -> Reply`, so it can be passed to `Orchestrator`.
