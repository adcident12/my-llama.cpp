# Llama Controller

A local control panel for `llama-server.exe` (llama.cpp) so you don't have to
open a terminal and retype the launch command every time. One always-on
background "control server" manages the actual model process; you talk to it
via a CLI command (`llama ...`), a web dashboard, or a system tray icon.

This copy is tuned specifically for **agentic coding** (opencode, Zed, Cline,
GitHub Copilot Chat, Open WebUI) against a local Qwen3.6-35B-A3B model on
2x RTX 5060 Ti (16GB each). Claude Code is deliberately not wired up — see
below.

Dashboard icon (`public/icon-dark.svg`) is the official llama.cpp mark from
[ggml-org/llama.brand](https://github.com/ggml-org/llama.brand), licensed
CC BY-NC 4.0 — used here under attribution, non-commercial personal project.

📊 [`docs/benchmark-report.html`](docs/benchmark-report.html) — a formatted
write-up of the 6-model MoE-vs-dense comparison below (open it in a browser
for the live version — GitHub strips the `<style>` that makes it look like
this; the image below is a screenshot for that reason):

<a href="docs/benchmark-report.html"><img src="images/benchmark-report.png" alt="Benchmark report: six local LLM profiles compared on speed, tool-calling reliability, and vision support" width="700"></a>

## In action

The dashboard, mid-session:

<img src="images/llama-controller.png" alt="Llama Controller dashboard showing the qwen3.6-mtp profile running, GPU memory usage on both cards, and a live startup log" width="800">

Benchmark run through opencode against this exact tuned setup:

<img src="images/summary.png" alt="opencode agentic coding benchmark: 9.9/10 overall, 49.6 tok/s average generate speed, 78.65% MTP draft acceptance, 99.9% cache/LCP similarity, 100% stability" width="600">

**9.9/10 overall** — 49.6 tok/s average generate speed (peak 63.9), 78.65%
average MTP draft acceptance, 99.9% cache/LCP similarity, **100% stability**
(zero OOM, zero errors) across a 102,530-token session with no context
truncation.

A real project built end-to-end through opencode in VS Code against this
model — a Laravel movie-streaming site (admin panel + public frontend):

<img src="images/vscode+opencode.png" alt="VS Code with opencode driving a coding session against Qwen 3.6 MTP (Local), 103k tokens / 84% context used, $0.00 spent" width="800">

<table>
<tr>
<td><img src="images/backend.png" alt="Laravel admin panel: Edit Movie form" width="280"></td>
<td><img src="images/frontend-1.png" alt="Movie streaming site homepage" width="280"></td>
<td><img src="images/frontend-2.png" alt="Movie detail page" width="280"></td>
</tr>
<tr>
<td align="center">Admin backend</td>
<td align="center">Public homepage</td>
<td align="center">Movie detail page</td>
</tr>
</table>

## Layout

- `config.json` — model profiles (path, port, context size, GPU layers, sampling, etc.)
- `server.js` + `lib/` — the control server (Node, no npm install needed). Runs
  on `http://0.0.0.0:4570`. Starts/stops/restarts `llama-server.exe`, tails its
  log, and reports GPU usage.
- `public/` — the web dashboard served by the control server.
- `cli/llama.ps1` / `cli/llama.cmd` — the `llama` command. Auto-starts the
  control server if it isn't already running.
- `tray/tray.ps1` — system tray icon (Start/Stop/Restart/Open, per-profile menu).
- `scripts/install.ps1` — adds `cli\` to your PATH and makes the tray icon
  launch automatically at login.

This repo is only the wrapper — the actual llama.cpp build and model files it
drives live outside it, at whatever `llamaDir`/`modelsDir` point to in
`config.json` (`C:\llama.cpp` on this machine):

```
C:\llama.cpp
├── llama-server.exe          <- the binary this wrapper actually launches
├── llama-cli.exe, llama-quantize.exe, llama-bench.exe, ...   (other llama.cpp tools, unused by this wrapper)
├── ggml-*.dll, llama*.dll, cublas64_13.dll, cudart64_13.dll  (CUDA/CPU backend libraries llama-server.exe needs alongside it)
└── models\
    ├── Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf              <- "qwen3.6-main" profile
    ├── mmproj-Qwen3.6-35B-A3B-F16.gguf              <- vision projector for "qwen3.6-main" only
    ├── Qwen3.6-35B-A3B-MTP-GGUF\
    │   └── Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf          <- "qwen3.6-mtp" profile (default)
    ├── Qwen3.6-27B-Fable-Fusion-711-MTP-GGUF\
    │   ├── Qwen3.6-27B-Fable-Fus-711-MTP-Q6_K.gguf  <- "fable-fusion-27b" profile (tested, not default - see below)
    │   └── mmproj-Fable-Fusion-711-F16.gguf         <- vision projector for "fable-fusion-27b"
    ├── Muse-Glimmer-30B-GGUF\
    │   ├── Muse-Glimmer-30B-UD-Q4_K_XL.gguf         <- "muse-glimmer-30b" profile - Unsloth's own GGUF conversion (~14.8GB)
    │   ├── dflash-kquant.gguf                       <- DFlash drafter - shared by both muse-glimmer-30b profiles
    │   └── mmproj-kquant.gguf                       <- vision projector - shared by both muse-glimmer-30b profiles
    ├── Muse-Glimmer-30B-Meta-GGUF\
    │   └── muse-glimmer-30B-kquant-dynamic.gguf     <- "muse-glimmer-30b-meta" profile - Meta's own official export (19.7GB)
    ├── Qwen3.6-27B-GGUF\
    │   └── Qwen3.6-27B-UD-Q4_K_XL.gguf              <- "qwen3.6-27b" profile - plain dense, no MTP
    ├── Qwen3.6-27B-MTP-GGUF\
    │   └── Qwen3.6-27B-UD-Q4_K_XL.gguf              <- "qwen3.6-27b-mtp" profile - plain dense + MTP
    ├── Qwen3.8-27B-GGUF-v3\
    │   ├── Qwen3.8-27B-UD-Q5_K_XL.gguf              <- "qwen3.8-27b-v3" AND "qwen3.8-27b-v3-mtp" profiles (Unsloth Dynamic V3.0)
    │   ├── mmproj-F16.gguf                          <- vision projector, shared by every qwen3.8-27b* profile
    │   └── MTP\
    │       └── mtp-Qwen3.8-27B-Q4_0.gguf            <- standalone MTP draft model for "qwen3.8-27b-v3-mtp"
    ├── Qwen3.8-27B-bartowski\Qwen3.8-27B-Q5_K_M.gguf          <- "qwen3.8-27b-bartowski" (quantizer comparison)
    ├── Qwen3.8-27B-ggml-org\Qwen3.8-27B-Q4_K_M.gguf           <- "qwen3.8-27b-ggml-org" (quantizer comparison)
    ├── Qwen3.8-27B-NVFP4-cdiamond\Qwen3.8-27B-iMatrix-NVFP4-MTP.gguf  <- "qwen3.8-27b-nvfp4" (quantizer comparison)
    ├── Flint-GGUF\flint-UD-Q4_K_XL.gguf             <- "flint-40b"
    ├── Swift-1.5-GSQ\                               <- "swift-1.5-mtp" (model with MTP head + its mmproj)
    ├── Underdog-Saluki-27B-1.0-IQ2-mix.gguf         <- "saluki-27b"
    └── mmproj-Underdog-Saluki-27B-1.0-Q8_0.gguf     <- vision projector for "saluki-27b"
```

**Removed 2026-10-12 to free disk space:** the `qwen3.6-coder` profile and
its file (it never loaded, see below), and the Unsloth Dynamic V2.0
Qwen3.8-27B files (`UD-Q5_K_XL` behind the `qwen3.8-27b`/`qwen3.8-27b-mtp`
profiles, plus the unused `UD-Q6_K_XL`), superseded by the V3.0 re-quant.
Their write-ups below are kept as history.

Each profile's `"model"` field in `config.json` is a path relative to
`modelsDir` — e.g. `qwen3.6-mtp`'s is
`Qwen3.6-35B-A3B-MTP-GGUF/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`, which resolves to
`C:\llama.cpp\models\Qwen3.6-35B-A3B-MTP-GGUF\Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`.
This wrapper never touches anything under `C:\llama.cpp` except to spawn
`llama-server.exe` (cwd set there so it finds its own DLLs) and read `.gguf`
files — no writes, no updates to the llama.cpp install itself.

### Upgrading llama.cpp itself

Currently on **build 12359** (`b1b770d90`, v1.0.0), upgraded from b9949 -> b10155 ->
b10355 -> b10430 -> b10448 -> b10456 -> b10549 -> b10566 -> b10621 -> b10809
-> b11146 -> b11560 -> b11669 -> b11960 -> b12359. There's no
auto-updater — llama.cpp ships as a plain zip of binaries. The process,
in case it needs repeating:

1. `llama stop` first — the exe/dlls are locked while running.
2. Find the binary release at
   [github.com/ggml-org/llama.cpp/releases](https://github.com/ggml-org/llama.cpp/releases).
   **As of 2026-08-21 llama.cpp switched to semantic versioning for its
   "stable" marker** (`vX.Y.Z`, e.g. `v0.2.0`) — that tag is now
   `releases/latest` on the GitHub API but carries **no platform
   binaries**, just a `nightly-tag.txt` asset. Open that release's notes
   for a line like `Nightly build: b10566` and download the `bNNNNN` tag
   it points to instead — that's the one with the actual
   `llama-b<N>-bin-win-cuda-*.zip` assets. (Older `bNNNNN` tags occasionally
   still have 0 assets for a while if their build/upload is still in
   progress; use the nightly tag named in the next `vX.Y.Z` release, or the
   one just before it, if so.)
3. Download **both** `llama-b<N>-bin-win-cuda-<X.X>-x64.zip` (the binaries)
   and `cudart-llama-bin-win-cuda-<X.X>-x64.zip` (CUDA runtime DLLs) matching
   the CUDA version your driver reports (`nvidia-smi` header, "CUDA Version")
   — this driver reports 13.4 (driver 617.14 prints it as "CUDA UMD Version"). **The exact `X.X` a release ships can change**
   (b11146/v0.5.0 dropped the 13.3 build entirely, shipping only 12.4 and
   13.4; b12359/v1.0.0 moved on to 12.4 and 13.5) — if your exact version
   isn't offered, pick the nearest newer one; CUDA's minor-version
   compatibility means a 13.3 driver runs a 13.4-built binary, and this 13.4
   driver runs the 13.5 build (both verified here, see upgrade history below), it's
   only a major-version driver bump that would actually require an
   NVIDIA driver update.
4. Back up first: move the current `*.exe`/`*.dll` files (not `models\`) into
   a dated subfolder like `_backup-b<old>\`, so there's an instant rollback if
   the new build regresses something.
5. Extract both zips into `C:\llama.cpp` (they unpack flat into the root, no
   nested folder).
6. Re-verify everything this README claims still holds — flags can be
   renamed/removed across versions. At minimum: `llama-server --help` for
   every custom flag in `config.json`'s `extraArgs`, then actually load each
   profile and re-test tool-calling + streaming + (for `qwen3.6-main`) vision,
   not just that the process starts. Don't trust a version bump silently.

A new upgrade isn't just routine maintenance — it's also required whenever a
new model's architecture is too recent for the installed build.
`muse-glimmer-30b` below failed with `unknown model architecture:
'muse-glimmer'` on b10155 simply because that model's llama.cpp support
(PR #26841) merged after b10155 was built. Check the target model's error
message for `unknown model architecture` before assuming something else is
wrong, and find the merge date on GitHub to pick a release published after it.

Upgrade history:
- **b9949 → b10155**: all custom flags (`--spec-type draft-mtp`,
  `--reasoning-budget`, `--no-reasoning-preserve`, `--api-key-file`,
  `--mmproj`, `--alias`) still present and working, tool-calling + streaming
  + vision all re-verified end-to-end, MTP draft acceptance still ~85-90%.
  `qwen3.6-coder` re-tested directly against the new build and still fails
  with the identical `rope.dimension_sections` error — confirms that's a
  permanent property of the file needing re-conversion, not a version
  window that happened to close.
- **b10155 → b10355** (to get `muse-glimmer-30b` loading at all): re-ran the
  `qwen3.6-mtp` tool-calling + MTP check first (72.3 tok/s, 75/90 draft
  accepted, unchanged) before trusting the new build for anything else.
- **b10355 → b10430**: routine catch-up (75 commits), but two fixes were
  directly relevant to this setup — `chat: tighten bare function parsing for
  Qwen models` (#26793, every Qwen3.6/3.8 profile here) and `chat: fix
  muse-glimmer detection of tool calls after EOM` (#26879, both
  `muse-glimmer-30b*` profiles). Re-verified `qwen3.6-mtp` (3/3 tool-calling,
  loads clean, no new warnings) and `muse-glimmer-30b` (4/4 tool-calling)
  before trusting the build for anything else. Also brought in `spec:
  auto-detect mtp draft model type` / `common: auto-detect spec type from
  draft GGUF metadata` (#27005, #26814) — didn't change any `extraArgs` here
  since explicit `--spec-type` still works and is clearer to read in
  `config.json`, but it's now optional going forward.
- **b10430 → b10448**: small catch-up (18 commits), the one directly
  relevant fix was `ggml: recurrent state rollback for ggml_ssm_scan`
  (#26623) — the exact op backing `qwen3.8-27b`/`qwen3.8-27b-mtp`'s Gated
  DeltaNet linear-attention layers. Re-tested both: tool-calling 3/3,
  vision still correct, speed unchanged (~17.2 tok/s, matching the ~16.85
  tok/s measured pre-upgrade) — no regression. Also updated `cpp-httplib`
  and `BoringSSL` (server's HTTP/TLS stack, worth noting since this server
  is bound to `0.0.0.0` on the LAN) and migrated the deprecated
  `--mmap`/`--no-mmap` flags to `--load-mode` internally (not used in any
  profile here, no `extraArgs` change needed).
- **b10448 → b10456**: small catch-up (8 commits), mostly built-in web UI
  (unused here) and SYCL-only fixes. The one worth re-checking was `chat:
  refactor handling supports_string_content / supports_typed_content` —
  touches how the server tells plain-string chat messages apart from
  typed/array content (i.e. vision messages). Re-tested `qwen3.8-27b`:
  vision still correctly described the test image (typed content) and
  tool-calling still 3/3 (plain string content) — no regression either way.
- **b10456 → b10549**: larger catch-up (93 commits). Confirmed `server:
  make models endpoints private when authentication is enabled` (#26347) —
  `/v1/models` now correctly returns 401 without the API key (previously
  may have leaked model names unauthenticated; this server is bound to
  `0.0.0.0` on the LAN, so this matters). Also landed a tensor-split fix
  that was then reverted in the same window (#26502 / #27433, net no
  change) and `common: gracefully fallback on unsupported regex patterns
  in JSON schema` (#26939, tool-call schema robustness). Re-verified
  `qwen3.6-mtp` (3/3 tool-calling, tensor-split still splits evenly across
  both GPUs, no new warnings) before trusting the build for anything else.
- **b10549 → b10566**: small catch-up (17 commits), all SYCL/OpenCL/ARM
  backend fixes plus the release-tooling changes that shipped this exact
  versioning switch (`llama.cpp: bump version to 0.2.0`, `scripts: add
  release.sh`) — nothing touching the CUDA path this setup runs on. This
  is also the release where `releases/latest` first became a `vX.Y.Z` tag
  instead of a `bNNNNN` one — see the note above on finding the actual
  binary tag going forward. Re-verified `qwen3.6-mtp` and `qwen3.8-27b-v3`
  tool-calling (3/3 each), no regression.
- **b10566 → b10621** (v0.3.0): landed via the same `vX.Y.Z` -> nightly-tag
  lookup as last time. Notable fixes for this setup: `common: fix
  draft-mtp with embeddings` (#27400/#26352/#27299) and a tensor-parallel
  meta-backend split-state propagation fix (#27574) — both land squarely
  on flags every profile here uses (`--spec-type draft-mtp`,
  `--tensor-split 1,1`). Also: `fit` moved out of the server and now
  accounts for `n_streams` (#27496) — doesn't change anything since every
  profile here hand-sets `ctxSize` rather than relying on `--fit`, but
  worth knowing if that's ever revisited. Re-verified `qwen3.6-mtp`
  (3/3 tool-calling, streaming, MTP draft acceptance ~87% - unchanged)
  and `qwen3.8-27b-v3-mtp` (3/3 tool-calling, vision, ~72.5-72.9% draft
  acceptance - matches the pre-upgrade 63.6-75.6% range) before trusting
  the build.
- **b10621 → b10809** (v0.4.0): large jump (~190 commits). **Behavior
  change worth knowing about**: `server: enable preserve_reasoning kwarg
  by default` (#28174) flips `--reasoning-preserve`'s default from
  "whatever the chat template says" to unconditionally **on**. Audited
  every profile in `config.json`: `qwen3.6-mtp`, `qwen3.6-main`,
  `qwen3.6-coder`, and `fable-fusion-27b` already pin
  `--no-reasoning-preserve` explicitly (unaffected). The other 8 -
  `muse-glimmer-30b`, `muse-glimmer-30b-meta`, `qwen3.6-27b`,
  `qwen3.6-27b-mtp`, and all four `qwen3.8-27b*` profiles - never set
  either flag, so they silently picked up the new default. Verified the
  mechanics with a real 2-turn request (echoing turn 1's
  `reasoning_content` back in turn 2): the old thinking trace got folded
  back into the prompt and served almost entirely from KV cache (229/233
  prompt tokens cached, only 4 new) - so it's not extra *compute*, but it
  does mean reasoning traces now accumulate in the context window across
  a long conversation instead of being dropped each turn. Left the 8
  affected profiles as-is for now (not a decision to make unilaterally -
  this changes real context-budget behavior on profiles this project
  otherwise hand-tunes carefully) - see if a `--no-reasoning-preserve` pass
  across them is wanted. Also relevant: `CUDA: Allow concurrent streams
  per split for multi-GPU` (#28198), which touches the exact
  `--tensor-split 1,1` setup every profile uses. Re-verified `qwen3.8-27b-v3`
  (3/3 tool-calling, vision correct) - no regression.

  **Resolved**: added `--no-reasoning-preserve` to all 8 affected profiles,
  making it consistent across every profile in `config.json`. The decision
  came down to asymmetric risk rather than certainty about client
  behavior - it's unconfirmed whether opencode/Zed/Cline actually echo
  `reasoning_content` back into subsequent turns for the
  `@ai-sdk/openai-compatible`-style provider these clients use (the AI SDK
  ecosystem does have "reasoning replay" handling for other providers like
  Anthropic/Bedrock, going by opencode's own changelog, so it's plausible).
  If they don't replay it, disabling this flag costs nothing. If they do,
  leaving the new default on would silently erode context budget over a
  long agentic session - exactly the failure mode `--reasoning-budget` and
  the careful 122880/8192 splits throughout this README exist to prevent.
  Re-verified `qwen3.8-27b-v3` after the change: loads clean (log reverts
  to the old "consider enabling it via --reasoning-preserve" phrasing,
  confirming it's off), tool-calling still works.
- **b10809 → b11146** (v0.5.0): very large jump (~340 commits). **Dropped
  the CUDA 13.3 Windows build entirely** in favor of 12.4/13.4 - installed
  the 13.4 build against this rig's 13.3 driver anyway (CUDA's
  minor-version compatibility within the same major version), and it works
  fine with no CUDA warnings in any profile's startup log - no driver
  update needed. Notable fixes checked against this setup's actual
  architecture tags (confirmed via direct GGUF inspection with the `gguf`
  Python package: `qwen3.6-mtp` is `qwen35moe`, `qwen3.8-27b*` is `qwen35`):
  `TP: fix split state and granularity for fused QKV gemma4, qwen35`
  (#28965) names this setup's exact dense-Qwen architecture and its
  `--tensor-split 1,1` usage; `chat: Fix Muse Glimmer tool-call first
  parser error` (#29242); `Enable CUDA graphs for MTP drafting` (#28549),
  relevant to every `--spec-type draft-mtp` profile. Re-verified
  `qwen3.6-mtp` (3/3 tool-calling, MTP draft acceptance 88.2-88.5% -
  matches/slightly above the historical 87-92% range, speed 74-76 tok/s),
  `qwen3.8-27b-v3` (3/3 tool-calling, vision correct, GPUs balanced evenly
  under the new TP fix), and `muse-glimmer-30b` (4/4 tool-calling) - no
  regressions anywhere.
- **b11146 → b11560** (v0.6.0, 2026-10-12, ~410 commits). Still only
  12.4/13.4 Windows CUDA builds; the 13.4 one runs on this 13.3 driver as
  before. The release dropped `libomp140.x86_64.dll` and
  `llama-template-analysis.exe` (nothing here uses either). `--help` diff
  against b11146: every flag in `config.json` is still there; new are
  `--moe-cache-mib` (GPU cache for MoE experts kept on the CPU) and
  `--spec-draft-sampling {greedy,probabilistic}` (default greedy, so MTP
  profiles behave as before); and **the default port changed 8080 → 9931**,
  which doesn't matter here because every profile passes its own `--port`.
  Re-verified `saluki-27b` (new, below) and `qwen3.8-27b-v3` on it: tool
  call, streamed tool call, a `read_file` → `get_weather` → answer loop and
  vision all pass, and 760 benchmark requests each (see "Three
  compressions of Qwen3.8-27B") produced no garbled output.
- **b11560 → b11669** (v0.7.0, 2026-10-16). The `v0.7.0` tag points at the
  same commit as `b11669` (620d2225c); its release notes have no "Nightly
  build" line any more, so match the tag's commit to a `bNNNNN` release
  instead. Same 55 files as b11560; `--help` diff: nothing removed, one new
  flag `--spec-draft-n-ubatch`. Every flag in `config.json` still present.
  Relevant notes: context checkpoints now survive slot save/restore (#26004),
  draft checkpoints no longer carry the full KV (#30514), and mainline now
  supports Prism Bonsai 2 27B (#29600; only the `Q2_0` packing, not the
  `PQ2_0` file; `bonsai2-27b` moved to mainline, see the Bonsai section). Re-verified
  `qwen3.8-27b-nvfp4-mtp`: `bench/validate.py` tool call, streamed call,
  tool loop and vision all OK. Speed (8k / 30k prompt, greedy, filler = this
  repo's code because `bench/data` was gone, so not byte-identical to the
  earlier run): prefill 1097 / 1076 tok/s (was 916 / 962), decode 31.2 /
  26.3 tok/s (was 34.6 / 25.7), MTP acceptance 0.69 / 0.64.
- **b11669 → b11960** (v0.8.0, 2026-11-04). The release notes name the build
  again (`Nightly build: b11960`, also in the `nightly-tag.txt` asset). Adds
  `llama-connect.exe`, nothing removed. `--help` diff: new `--connect`,
  `--connect-code`, `--models-memory-margin`; every flag in `config.json` still
  present. Flint support is in this build; Clover (#31306, merged 11-02) is not.
  Re-verified with `bench/validate.py` and `bench/regress.py` (thinking-off
  tool calls with a probe after each, looking for slashes):
  `qwen3.8-27b-nvfp4-mtp` 19/20, `bonsai2-27b` 15/15, `saluki-27b` 13/15,
  `qwen3.6-mtp` 14/15, none garbled, tool loop OK on all, vision OK on all that
  have it. `qwen3.8-27b-nvfp4-mtp`, greedy: decode 39.1 tok/s, acceptance 92.8%,
  8k / 30k prompt prefill 1100 / 1030 tok/s, wall 11.0 / 33.8 s. That is about
  level with b11669's prefill, so no clear speed gain from this release. Commit
  held at 30.1GB up to 46k tokens.
- **b11960 → b12359** (v1.0.0, 2026-11-14). Adopted from this release:
  `--load-mode dio` on every profile and `--ctx-checkpoints 8` on
  `qwen3.8-27b-nvfp4-mtp`, measured under Troubleshooting. Not adopted: the new
  `f8_e4m3` KV cache type (same 1 byte per value as q8_0, without q8_0's
  per-block scales), and the MoE expert cache (all MoE profiles here fit in VRAM).
  Notes still name the build
  (`Nightly build: b12359`). **Windows CUDA builds are now 12.4 and 13.5 only**:
  installed 13.5 on this 13.4 driver and it runs on both GPUs (same VRAM as
  before; this release's log no longer prints the device lines, so check VRAM
  or `/props` `build_info`). Same file set. `--help` diff: `--defrag-thold`
  removed (unused here); new `--moe-cache-cpu-share`, `--ple`/`--shard`,
  `--allow-unauthenticated-tools`, `--media-allow-private-urls`, `--tts-lang`,
  `--tts-voice`, and `f8_e4m3` as a KV cache type. Two security defaults changed:
  `image_url` media pointing at a local/private address is now refused unless
  `--media-allow-private-urls` (base64 images, as Open WebUI sends, are fine), and
  `--cors-origins localhost` now means same-origin only. Every flag in
  `config.json` still present; `/metrics` still served (Telegraf).
  Re-verified, validate + regress: `qwen3.8-27b-nvfp4-mtp` 19/20,
  `swift-1.5-mtp` 15/15, `flint-40b` 13/15, `bonsai2-27b` 15/15, `saluki-27b`
  13/15, `qwen3.6-mtp` 13/15, none garbled, tool loop OK on all, vision OK on all
  that have it. `qwen3.8-27b-nvfp4-mtp`, greedy: decode 39.8 tok/s, acceptance
  92.4%, 8k / 30k prefill **1326 / 1159 tok/s** (was 1100 / 1030), wall 9.5 / 30.9 s
  (was 11.0 / 33.8), likely the fused NVFP4 MMQ scale (#26048). Commit 29.9 →
  30.1GB up to 46k tokens.
- **b13468, side by side** (1.2.0-dev, 2026-12-19) in `C:\llama.cpp\_b13468`, used only
  by the profiles whose `llamaDir` points there. `C:\llama.cpp` stays on b12359: builds
  after ~b12827 refuse the cdiamond NVFP4 file because its tensors have no `.scale`
  companion ([#33297](https://github.com/ggml-org/llama.cpp/issues/33297)); b13026, b13368
  (v1.2.0) and b13468 all fail the same way. Windows Firewall rules name the exe path, so a
  build in a new folder needs its own inbound rule before other machines can reach it.

## Everyday commands (from any cmd.exe or PowerShell window)

```
llama start [profile]     start a model (defaults to config.json's defaultProfile)
llama stop                stop whatever is running
llama restart [profile]   stop + start (same profile if none given)
llama status              running? which profile/pid/port, GPU usage
llama logs [n]            last n lines of the current model's log (default 100)
llama profiles            list configured profiles
llama open                open the web dashboard in your browser
```

The first call to any `llama` command auto-starts the control server (hidden,
no console window) if it isn't already running. Web dashboard:
`llama open`, or browse to `http://localhost:4570`. Tray icon: right-click for
Start/Stop/Restart/Open; starts automatically after `scripts\install.ps1`, or
run manually with `powershell -WindowStyle Hidden -File tray\tray.ps1`.

---

## The model: Qwen3.6-35B-A3B-MTP

Read directly from the GGUF header and cross-checked against the
[official Unsloth model card](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF):

- **Architecture**: hybrid — 10 blocks of `3x (Gated DeltaNet -> MoE) + 1x (Gated Attention -> MoE)`,
  i.e. only 1 layer in 4 is full attention; the rest is Gated DeltaNet, a
  linear-attention/SSM-family method. This is why KV cache barely grows as
  context size increases (verified: 4k -> 128k context only cost a couple GB
  of extra VRAM).
- **MoE**: 256 experts, 8 routed + 1 shared active per token (~3B active
  params of 35B total — the "A3B" name).
- **Native trained context: 262,144 tokens**, extensible to ~1M via YaRN if
  ever needed. Our 131072 (128k) setting is well inside the native range —
  no extrapolation, no quality tax.
- **MTP (multi-token-prediction) head**: this specific `-MTP-GGUF` file has
  20 extra tensors (753 vs 733 in the plain variant) implementing a next-token
  draft head for self-speculative decoding. **Confirmed live**: a streamed
  request showed `draft_n: 106, draft_n_accepted: 96` (~90% acceptance) — this
  is a real, working speedup, not just a filename.
- **Sampling defaults are embedded in the GGUF itself** (`general.sampling.*`
  keys) by the model author, not llama.cpp fallbacks — confirmed by diffing
  against llama-server's actual hardcoded defaults, which differ.
- Tool calling / reasoning capabilities (from `/props`):
  `supports_tools`, `supports_tool_calls`, `supports_parallel_tool_calls`,
  `supports_preserve_reasoning` all `true`.

The plain `qwen3.6-main` profile is the same base model **without** the MTP
head (733 tensors) — `--spec-type draft-mtp` only works on the `-MTP-GGUF`
file and is not set on that profile.

**`qwen3.6-main` has vision, `qwen3.6-mtp` deliberately doesn't.** Added
`--mmproj models\mmproj-Qwen3.6-35B-A3B-F16.gguf` (downloaded separately from
[unsloth/Qwen3.6-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF),
~858 MiB — llama.cpp vision support needs this separate CLIP-projector file
alongside the main text model) to the `qwen3.6-main` profile only. Verified
end-to-end: generated a test image (blue circle on white), sent it through
`/v1/chat/completions` as an `image_url` data URI, got back "A blue circle."
— `/props` now reports `modalities: {vision: true, video: true}` for this
profile. VRAM cost was small (~26GB total across both cards afterward, still
comfortable headroom). **Not added to `qwen3.6-mtp`** because the model card
explicitly states MTP speculative decoding and `--mmproj` aren't supported
together — pick vision (`qwen3.6-main`) or the MTP speedup (`qwen3.6-mtp`),
not both, per profile.

## Tuning applied for agentic coding, and why

The flags below were added to `extraArgs` after finding a real,
reproducible problem: at the model's default embedded `temp=1.0`, the same
tool-calling prompt sent 3x sometimes finished in ~150 tokens of reasoning and
sometimes blew past 200+ tokens without ever emitting the tool call
(`finish_reason: "length"`, no `tool_calls` in the response at all). That's a
silent, intermittent failure for any agentic client with a modest
`max_tokens` setting.

| Flag | Why |
|---|---|
| `--reasoning-budget 2048` | Hard cap on thinking-token length so a response (and any tool call) is reached well before typical client `max_tokens` budgets. Verified: 4/4 successful tool calls at a realistic 1024-token client budget after this + the temp change below (down from intermittent failures before). |
| `--no-reasoning-preserve` | Agent sessions run many turns. Without this, every turn re-sends the full `<think>` trace of every prior turn, burning through the 128k context fast. Only the latest turn's reasoning is kept. |
| ~~`--cache-reuse 256`~~ | **Tried, doesn't apply here — removed.** Intended to let llama.cpp reuse a matching KV-cache chunk when something earlier in the conversation changed. Every single startup log showed `W cache_reuse is not supported by this context, it will be disabled` — this model's hybrid Gated DeltaNet/SSM layers don't have a shiftable KV cache the way pure-attention models do, so the flag was silently a no-op the entire time it was set. Caught by actually reading the full startup log (including warnings, not just errors) instead of only checking for a clean listen. |
| `--spec-type draft-mtp --spec-draft-n-max 2` (mtp profile only) | Activates the model's built-in MTP draft head — this is the official flag from the model card, without which the extra MTP tensors just sit unused. Confirmed working (~90% draft acceptance, ~74 tok/s vs ~60-66 tok/s baseline). Requires `--parallel 1` (`-np 1`), already set — the model card notes MTP does not support `-np > 1`. |
| `--temp 0.6 --top-p 0.95 --top-k 20 --min-p 0 --presence-penalty 0.0` | The model card gives **different** recommended sampling for "thinking mode - coding" (temp 0.6) vs "thinking mode - general" (temp 1.0, the embedded default). Since this box is used for coding, switched to the coding-specific recommendation. This is also what fixed the reasoning-length variance above — lower temperature made reaching the tool call far more consistent. |
| `--alias <profile-name>` | Without it, the model's `id` in `/v1/models` is the full Windows file path (`C:\llama.cpp\models\...gguf`), which is awkward/fragile to put in client configs. Now each profile reports a clean id: `qwen3.6-mtp`, `qwen3.6-main`, `qwen3.6-coder`. |
| `--api-key-file secrets\llama-api-key.txt` | Required auth for every client, generated once with `node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"`. The file lives outside `config.json`/git (see `.gitignore`) — the flag only points at a path, never the secret itself, so the repo stays safe to push. Verified: no/wrong key -> `HTTP 401`, correct key -> `HTTP 200`. |

`qwen3.6-coder` (`qwen36-a3b-claude-coder-q4_K_M.gguf`, profile and file
removed 2026-10-12) was marked `"broken": true` — it fails to load on the installed llama-server build with
`error loading model hyperparameters: key qwen35moe.rope.dimension_sections
has wrong array length; expected 4, got 3`. That file was converted with an
**older** llama.cpp conversion script (3-section RoPE) than what this build
expects (4-section). Fix: re-convert it from the original checkpoint with the
current `convert_hf_to_gguf.py` — an older llama-server build won't help since
the file itself needs re-converting, not the runtime.

## Alternative model tried: Fable-Fusion-711 (tested, not adopted for coding)

Tried [DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-...-MTP-GGUF](https://huggingface.co/DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-NEO-MAX-MTP-GGUF)
(Q6_K, `fable-fusion-27b` profile) out of curiosity. Not an official Qwen
release — a community merge/fine-tune stack plus an abliteration pass
("Heretic") that strips refusal behavior (99/100 refusals -> 4/100 per the
model card's own testing). Benchmark claims on the card (ARC-C/ARC-E/BoolQ,
self-reported, not independently verified) are general-reasoning scores with
**no coding-specific benchmark at all**, so they say nothing about fitness
for this setup's actual use case.

What testing actually found:
- **Base architecture is dense 27B**, not the sparse MoE the other profiles
  use — every token exercises all 27B params, no ~3B-active shortcut.
- Tool-calling works correctly (stream + non-stream, 3/3 runs), MTP draft
  acceptance is decent (~78-86%).
- **But raw speed is only ~26 tok/s vs ~74 tok/s** on `qwen3.6-mtp` — being
  dense costs far more per token than being sparse, even at a smaller total
  parameter count. This is the actual reason it's not the better choice,
  not the "uncensored" framing.
- `--fit` auto-picked only 8192 ctx (too conservative to be useful) because
  standard dense attention has real per-token KV cost, unlike the hybrid
  DeltaNet/SSM architecture the other models use. Tested by hand instead:
  65536 fits with solid headroom (~4.8GB free); 98304 triggered an actual
  CUDA OOM once during buffer allocation (auto-recovered by retrying without
  pipeline parallelism, but left under 800MB free on one card) — not a safe
  setting. Pinned `ctxSize: 65536` in `config.json` rather than trusting
  either extreme.
**Verdict**: works, but roughly 3x slower for agentic coding with a smaller
safe context ceiling than the default setup, in exchange for uncensored
output the coding use case doesn't need. Left configured as a profile,
`qwen3.6-mtp` stays default for coding.

**Now actually in use for Open WebUI chat + custom Tools** (data
fetch/analysis, not coding — the speed difference matters far less for
occasional Q&A than for rapid-fire agentic loops). Before trusting it for
that: stress-tested tool-calling at this model's default `temp=1.0` with a
tight 400-token budget, 5/5 succeeded — unlike `qwen3.6-mtp`, which had real
failures at temp=1.0 before being lowered to 0.6, this model didn't need a
temperature override. Added `--reasoning-budget`/`--no-reasoning-preserve`
anyway as cheap insurance for long chat sessions.

**Vision added afterward, with a genuine surprise**: the original Unsloth
`qwen3.6-mtp` model's card explicitly says MTP speculative decoding and
`--mmproj` aren't supported together (why `qwen3.6-main`/`qwen3.6-mtp` are
split into separate profiles above). This DavidAU merge has no such
restriction — loaded `--spec-type draft-mtp` and `--mmproj` at the same
time with zero conflict. Verified: the test image was correctly described
as "a blue circle" **and** MTP draft acceptance stayed ~82% in the same
request. VRAM got tighter (~28.5GB/32GB used, ~3.8GB free) but stable.

Only downside of switching to this profile: **this hardware runs one model
at a time**. While `fable-fusion-27b` is loaded for Open WebUI, it isn't
available to opencode/Zed/Cline/Copilot — switch back with
`llama restart qwen3.6-mtp` before coding again.

## Alternative model tried: Muse Glimmer-30B (tested, not adopted)

Tried [unsloth/Muse-Glimmer-30B-GGUF](https://huggingface.co/unsloth/Muse-Glimmer-30B-GGUF)
(`UD-Q4_K_XL`, `muse-glimmer-30b` profile). Unlike Fable-Fusion, this one is
a genuine **official release from Meta Superintelligence Lab** (confirmed
via the HF API `base_model` tag pointing at `meta-models/Muse-Glimmer-30B`,
not a community merge) — dense 29.6B with a dedicated ViT-G/14 perception
encoder, purpose-built for local agentic tasks, and its card explicitly
names OpenClaw as a supported scaffold.

**Needed a llama.cpp upgrade just to load** — b10155 didn't recognize the
`muse-glimmer` architecture at all (`unknown model architecture:
'muse-glimmer'`). Checked GitHub: support merged 2026-08-10 (PR #26841),
one day after our then-current build. Upgraded to b10355 (see "Upgrading
llama.cpp" above) — first real case of "the model is too new for the
installed build" as a reason to upgrade, distinct from routine maintenance.

Uses **DFlash speculative decoding** instead of MTP — a separate drafter
file (`dflash-kquant.gguf`, ~1.5 GiB) paired via `--spec-draft-model`,
predicting blocks of 16 tokens at once rather than MTP's per-token draft
head. Reasoning depth is controlled by a `Reasoning strength: <level>` line
in the system prompt rather than a CLI flag.

What testing actually found:
- Tool-calling reliable: 8/8 across two batches (including a tight
  400-token stress test at the card's own `temp=1.0`) — no reasoning-runaway
  issue like `qwen3.6-mtp` had before its temp was lowered.
- Vision works — `--mmproj` loads fine alongside `--spec-type draft-dflash`
  with no conflict (same pleasant surprise as Fable-Fusion had with MTP).
  Verified: test image correctly described as "a blue circle."
- **But raw speed is only ~30-34 tok/s** — slower than `qwen3.6-mtp`'s
  ~72-74 tok/s, and nowhere near the model card's claimed **3.1x speedup /
  233 tok/s**. That number was measured on an **RTX 5090**, a much more
  capable single card than this RTX 5060 Ti x2 setup — the marketing
  benchmark simply doesn't transfer to this hardware class. This is the
  clearest lesson from this whole evaluation: speculative-decoding speedup
  claims are hardware-specific and must be measured locally, not assumed
  from a vendor's benchmark GPU.
- `--fit` again auto-picked a too-small ctx (8192) despite ~12GB VRAM being
  free. Tested by hand: **131072 fits with ~10.3GB headroom to spare** —
  much cheaper than Fable-Fusion's dense attention because only 1 layer in
  4 is "Global" attention here, the rest are 2048-token sliding-window
  local layers (bounded KV cost regardless of total context).
- Model card's own benchmark table compares against Qwen3.6-27B specifically
  (not the 35B-A3B-MoE this setup runs day to day), with mixed results —
  ahead on agentic/tool benchmarks like MCP Atlas, behind on coding-specific
  ones like TerminalBench 2.1, OSWorld-Verified, and SWE-Bench Verified.

**Verdict**: loads and works correctly, tool-calling and vision both solid,
but not faster than the current setup on this hardware despite the
headline speculative-decoding claim. Kept as a profile in case its
purpose-built agentic design (failure recovery, native reasoning-strength
control) is worth it for a specific task, but `qwen3.6-mtp` stays default.

### Unsloth's GGUF vs Meta's own official GGUF: tested head-to-head

The `muse-glimmer-30b` profile above uses **Unsloth's own independent GGUF
conversion** (`UD-Q4_K_XL`, ~14.8GB). Digging into the model card's
"K-Quant-Dynamic / 0.2% degradation / 32GB VRAM" claim, neither Unsloth's
docs nor Meta's own model card (`meta-models/Muse-Glimmer-30B`) explicitly
names which file that refers to — so we checked Meta's *separate* official
GGUF repo, [meta-models/Muse-Glimmer-30B-GGUF](https://huggingface.co/meta-models/Muse-Glimmer-30B-GGUF).
It has a file literally named `muse-glimmer-30B-kquant-dynamic.gguf`
(19.7GB) — a different, larger quantization than Unsloth's, confirmed by
filename and exact byte-size match against the repo listing. **This is the
actual file Meta's 0.2% number was measured against**, not the one in the
`muse-glimmer-30b` profile.

Added it as `muse-glimmer-30b-meta` (reusing the same `dflash-kquant.gguf`/
`mmproj-kquant.gguf` — verified byte-identical between both repos before
downloading only the ~18.3GB text model) and ran the identical test battery
head-to-head against Unsloth's version:

| | Unsloth `UD-Q4_K_XL` (~14.8GB) | Meta official `kquant-dynamic` (19.7GB) |
|---|---|---|
| Tool-calling (tight-budget stress test) | 5/5 | 5/5 |
| Speed (DFlash active) | 27.7-34.3 tok/s | 27.7-34.7 tok/s |
| Draft acceptance | ~54-69% | ~54-67% |
| Vision test | "a blue circle" (correct) | "a blue circle" (correct) |
| 131072 ctx headroom | ~10.3GB free | ~6.8GB free (bigger weights) |

**No measurable difference** in tool-calling reliability, speed, or vision
correctness between the two quantizations in this setup's actual usage —
despite one being ~5GB larger and Meta's own validated 0.2%-degradation
number applying only to the larger one. Whatever quality gap that 0.2%
represents didn't surface in tool-calling/vision/speed testing; it would
need a real statistical benchmark (MMLU-style, many samples) to detect, not
casual manual comparison — both profiles are kept, `qwen3.6-mtp` still
stays default for coding either way.

### Two more added for a clean isolation test: plain Qwen3.6-27B, with and without MTP

The Muse Glimmer card's benchmark table compares against "Qwen3.6-27B
Thinking Mode" — a model this setup never actually had (Fable-Fusion is a
27B-based uncensored *merge*, not the pristine original). Added the real
thing from Unsloth: [Qwen3.6-27B-GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF)
(`qwen3.6-27b`, no MTP) and [Qwen3.6-27B-MTP-GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-MTP-GGUF)
(`qwen3.6-27b-mtp`) — same `UD-Q4_K_XL` quant, same sampling settings as
the other qwen3.6-* profiles for direct comparability. This also gives a
clean **A/B isolation of what MTP alone is worth**, same base model, only
difference is the MTP head.

### Full comparison (all 6 profiles, tested the same way, same day)

| | qwen3.6-mtp | qwen3.6-main | qwen3.6-27b | qwen3.6-27b-mtp | muse-glimmer (Unsloth) | muse-glimmer (Meta) |
|---|---|---|---|---|---|---|
| Params | 35B MoE (~3B active) | 35B MoE (~3B active) | 27B dense | 27B dense | 29.6B dense | 29.6B dense |
| Speculative decoding | MTP | none | none | MTP | DFlash | DFlash |
| Speed (1024-budget) | 66.5-81.4 tok/s | 70.4-74.1 tok/s | **20.2-20.4 tok/s** | 37.1-38.1 tok/s | 27.7-34.3 tok/s | 27.7-34.7 tok/s |
| Draft acceptance | 76-88% | n/a | n/a | **87-92%** | ~54-69% | ~54-67% |
| Tool-calling (1024 budget, 3 runs each) | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Tool-calling (tight 400 budget, 5 runs each) | 3/5 | 4/5 | **5/5** | 4/5 | 5/5 | 5/5 |
| Vision | no | yes | yes | yes (+MTP, 81% acceptance, no conflict) | yes | yes |
| VRAM headroom @131072 ctx | ~5.5GB | ~6.2GB | ~8.2GB | ~6.4GB | ~10.3GB | ~6.8GB |

**What this isolation test actually shows:**
- **MoE vs dense is the dominant speed factor, not MTP.** `qwen3.6-main`
  (MoE, zero acceleration) at 70-74 tok/s is already faster than
  `qwen3.6-27b-mtp` (dense, *with* MTP acceleration) at 37-38 tok/s. Being
  sparse matters more than any speculative-decoding trick on top of dense.
- **MTP's value depends heavily on the baseline it's accelerating.** On the
  already-fast MoE model, MTP added almost nothing measurable (66-81 vs
  70-74 tok/s — within noise). On the slow dense model, MTP nearly
  **doubled** throughput (20.3 -> 37.1-38.1 tok/s, a genuine ~1.85x) with
  much higher draft acceptance (87-92% vs 76-88% on the MoE model) — dense
  backbones apparently make for a more predictable MTP draft target.
- **The plain dense Qwen3.6-27B (no acceleration) was the most reliable at
  the tight 400-token budget (5/5)**, better than every accelerated
  profile including its own MTP variant (4/5). Speculative decoding
  changes generation *speed*, not how many tokens the model decides to
  spend reasoning before it acts — but this run's numbers suggest it isn't
  fully neutral to reliability either; sample size here is small (5 runs)
  and this specific ranking shouldn't be over-read.
- **MTP + vision coexist on `qwen3.6-27b-mtp` too** (81% draft acceptance
  in the same vision request, no conflict) — the same pleasant surprise as
  Fable-Fusion. Only the original 35B-A3B `qwen3.6-mtp` documents the
  two as incompatible; every dense Qwen3.6-27B-based MTP variant tested
  here (official and community merge alike) handles both together fine.

### A newer generation added: Qwen3.8-27B, with and without MTP

Added [Qwen3.8-27B-GGUF](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) —
a newer Qwen point release than everything above (architecture foundation is
Qwen3.5, not Qwen3.6), built on a hybrid **Gated DeltaNet + Gated Attention**
design: only 16 of its 64 layers carry a real KV cache, the rest use a cheap
recurrent linear-attention state, conceptually similar to Muse Glimmer's
sliding-window memory savings. Native context is 262,144 (extensible to 1M
via YaRN).

First tried `UD-Q6_K_XL` (25.9GB) for the higher-precision tier. **`--fit`
couldn't help pick a context size** (`n_gpu_layers already set by user to
999, abort`), and 131072 ctx — which every other 27B profile above fits
fine — hit a hard CUDA OOM allocating the vision projector buffer at that
quant. It only loaded at 65536, the tightest headroom of any profile in
this setup (~1.3-2.4GB free per GPU). Since full 131072 context matters
more here than the extra bit of precision, worked out from that failure's
memory math which smaller quant would still fit at full context without
giving up more capability than necessary, and re-tested with `UD-Q5_K_XL`
(20.2GB) — confirmed to load cleanly at the full 131072 with 2.1-3.5GB free
per GPU, and as a bonus it's also *faster* than the Q6 attempt (less
compute per token at a lighter quant). All numbers below are from this
final Q5_K_XL/131072 configuration.

A genuine surprise while reading the startup log: this GGUF's tensor list
includes `blk.64.nextn.*` (MTP head) tensors that are silently ignored
without `--spec-type` — **MTP is baked into the same file**, unlike
Qwen3.6-27B, which needed a separately-published `-MTP-GGUF` repo. That
made a `qwen3.8-27b-mtp` profile free to add — same file, one extra flag,
no additional download.

| | qwen3.8-27b | qwen3.8-27b-mtp |
|---|---|---|
| Params | 27B dense (hybrid DeltaNet/Attention) | 27B dense (hybrid DeltaNet/Attention) |
| Quant | UD-Q5_K_XL (20.2GB) | UD-Q5_K_XL (20.2GB, same file) |
| Speculative decoding | none | MTP |
| Speed | ~16.85 tok/s | ~28-30 tok/s (~1.7x) |
| Draft acceptance | n/a | 77-79% (mean accepted run length ~2.5-2.6) |
| Tool-calling (1024 budget, 3 runs) | 3/3 | 3/3 |
| Tool-calling (tight 400 budget, 5 runs) | 5/5 | not separately stress-tested (3/3 at 400 budget) |
| Vision | yes | yes (no conflict with MTP) |
| ctxSize | 131072 | 131072 |
| VRAM headroom | ~2.1-3.5GB per GPU | ~1.8-2.1GB per GPU |

**What this one shows:**
- **Slower than plain `qwen3.6-27b` despite being a newer generation.**
  ~16.85 vs ~20.3 tok/s unaccelerated — this model's own heavier per-token
  cost (partly offset here by dropping from Q6 to Q5) outweighs any
  generational improvement on raw throughput; this isn't a clean
  apples-to-apples quant comparison against the 3.6 numbers either way.
- **Lighter quant was a net win on every axis, not just a size/speed
  tradeoff.** Q5_K_XL over Q6_K_XL fit the full context Q6 couldn't, ran
  faster (~16.85 vs ~13.8 tok/s unaccelerated), and even came out with
  *better* MTP draft acceptance (77-79% vs 72%) — no measurable downside
  found in this setup's casual testing.
- **MTP's payoff here (~1.7x) lines up with `qwen3.6-27b-mtp`'s (1.85x)** —
  further evidence that on this hardware, MTP reliably buys dense models
  roughly a 1.7-1.85x speedup regardless of exact architecture, while MoE
  sparsity remains the bigger lever (`qwen3.6-mtp` still leads at ~74 tok/s).
- **Tool-calling improvements the model card advertises** ("parsing nested
  objects to make tool calling succeed more") held up in practice — 8/8
  across both budget levels on the non-MTP profile.
- Reinforces the emerging pattern that **MTP-and-vision-together is the
  norm for dense Qwen-derived models on this build**, not the exception —
  every dense profile tested so far (Fable-Fusion, `qwen3.6-27b-mtp`, now
  `qwen3.8-27b-mtp`) handles both simultaneously with no conflict.

### Unsloth re-quantized Qwen3.8-27B: Dynamic V2.0 vs V3.0, side by side

Five days after the above testing, Unsloth silently re-quantized the entire
`Qwen3.8-27B-GGUF` repo with their new **Dynamic V3.0** pipeline (up from
V2.0) — same filenames, genuinely different files: `UD-Q5_K_XL.gguf` is
20.88GB now vs 20.22GB before (confirmed via `content-length`, not
assumed). They also restructured the whole quant lineup into more granular
tiers and, for the first time, published a **standalone MTP draft model**
(`MTP/mtp-Qwen3.8-27B-Q4_0.gguf`, 1.37GB) instead of only the baked-in
`nextn.*` tensors from before.

Rather than overwrite the working `qwen3.8-27b`/`qwen3.8-27b-mtp` profiles,
the V3.0 files were added as two new ones — `qwen3.8-27b-v3` and
`qwen3.8-27b-v3-mtp` — so both generations can be compared and switched
between directly:

| | qwen3.8-27b (V2.0) | qwen3.8-27b-v3 (V3.0) | qwen3.8-27b-mtp (V2.0) | qwen3.8-27b-v3-mtp (V3.0) |
|---|---|---|---|---|
| Quant file size | 20.22GB | 20.88GB | 20.22GB (same file) | 20.88GB (same file) |
| MTP source | — | — | baked-in `nextn.*` tensors, 0 extra download | standalone gguf, 1.37GB download |
| Speed | ~16.85 tok/s | ~16.7 tok/s | ~28-30 tok/s | ~27-30 tok/s |
| Draft acceptance | n/a | n/a | 77-79% | 63.6-75.6% (more variable) |
| Tool-calling (1024/400 budget) | 8/8 | 8/8 | 3/3 | 3/3 |
| Vision | yes | yes | yes | yes |
| VRAM headroom @131072 | ~2.1-3.5GB/GPU | ~2.3-2.9GB/GPU | ~1.8-2.1GB/GPU | as low as ~0.9GB on one GPU |

**What this comparison shows:**
- **The base model is a clean swap-in, no downside found.** V3.0's extra
  0.66GB of weight didn't move speed (~16.7 vs ~16.85 tok/s, within noise)
  or meaningfully change VRAM headroom. Unsloth's own claim for V3.0 is
  >10% better accuracy at the same size class — this setup can't verify
  accuracy directly (no eval harness), but nothing about running it got
  worse.
- **The new standalone MTP file is NOT an upgrade over the old zero-download
  trick.** Similar speed, but *lower and more variable* draft acceptance
  (63.6-75.6% vs a steadier 77-79%) and a real, uneven VRAM cost — one GPU
  dropped to under 1GB free, tighter than any other profile in this setup.
  The baked-in `nextn.*` tensors are still present in the V3.0 file too
  (confirmed in the load log, just re-quantized at different byte sizes),
  so `--spec-type draft-mtp` directly on the V3 base file — free, no
  download — is worth trying before reaching for the new standalone file.
- Confirms the recurring finding still holds on the newer quant: MTP buys
  dense models roughly a 1.7-1.8x speedup, but MoE sparsity still wins
  outright (`qwen3.6-mtp` at ~74 tok/s beats every dense MTP variant here).

## Bonsai 2 27B: a ternary Qwen3.8-27B on a forked llama.cpp (`bonsai2-27b`)

> **2026-10-16: `bonsai2-27b` moved to mainline llama.cpp** (b11669 / v0.7.0, which
> supports Bonsai 2 via PR #29600). Mainline only reads the `Q2_0` packing, published in
> [prism-ml/Ternary-Bonsai-2-27B-gguf-dev](https://huggingface.co/prism-ml/Ternary-Bonsai-2-27B-gguf-dev)
> as `Ternary-Bonsai-2-27B-Q2_0-prism-fork-required.gguf` (7.1 GB, stored here as
> `models\Ternary-Bonsai-2-27B-Q2_0\Ternary-Bonsai-2-27B-Q2_0.gguf`); the `PQ2_0` file below
> fails on mainline with `invalid ggml type 142`. Same tests on both runtimes:
> `bench/validate.py` all OK, 12/12 thinking-off tool calls with no slashes (#342), same
> English/Thai answers; mainline decodes at 37.4 tok/s vs 40.7 on the fork and uses 13.2 vs
> 12.3 GB on GPU1. The fork setup described below is kept as profile `bonsai2-27b-prism`.

[prism-ml/Ternary-Bonsai-2-27B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-27B-gguf)
is Qwen3.8-27B — the same base as the `qwen3.8-27b*` profiles — with its
weights reduced to ternary values {−1, 0, +1} at 1.72 bits/weight. The
`PQ2_0` pack is 7.2GB against 20.9GB for the `UD-Q5_K_XL` file those
profiles load.

**It needs its own llama.cpp.** Stock llama.cpp rejects the `PQ2_0`/`PTQ1_0`
tensor types, so this profile runs from a separate install of the
[PrismML-Eng/llama.cpp](https://github.com/PrismML-Eng/llama.cpp) fork:

```
C:\llama.cpp-prism\                       <- fork, release prism-b12128-d7b2896 (win-cuda-13.3 build)
├── _backup-b10754\                       <- previous known-good build
└── models\
    ├── Ternary-Bonsai-2-27B-PQ2_0.gguf
    └── Ternary-Bonsai-2-27B-mmproj-Q8_0.gguf
```

`C:\llama.cpp` is untouched. The fork does **not** follow the upgrade
procedure above — update it on its own from the fork's releases page. The
profile points at it with per-profile `llamaDir`/`modelsDir` (see
"Adding/editing profiles"), so `llama start bonsai2-27b`, the dashboard and
the tray all work the same as for any other profile. Still one model at a
time: starting it means stopping whatever else is loaded.

**prism-b10772 was tried and rolled back (2026-10-12).** After a few requests
the model starts answering `//////…` and stays broken: the 6th request of
the benchmark set below broke it every time, after which even "What is the
capital of France?" came back as slashes. A fresh server answers fine, so a
one-question check after upgrading does not catch it. Same settings and the
same request sequence on prism-b10754: 9/9 fine. It's PrismML's open issue
[#342](https://github.com/PrismML-Eng/llama.cpp/issues/342); the likely cause
is #189 in that release (short-query flash-attention path with a quantized
KV cache, which this profile uses), with a fix proposed in #353. **Before
upgrading the fork again**, run `bench/regress.py`: more than a single request,
with thinking off, checking none come back as slashes.

**prism-b12128 passes that check (2026-11-04):** 20/20 and 15/15 tool calls with
a probe after each, no slashes, vision and tool loop OK, so it replaced b10754.
Issue #342 is still open upstream, so `_backup-b10754\` stays as the rollback.

Clients connect exactly as for the other profiles — base URL
`http://localhost:11435/v1`, same API key — with model id `bonsai2-27b`.

One deliberate difference: **it runs on one GPU.**
`--device CUDA1 --mmproj-device CUDA1` keeps everything on the card with no
display attached; GPU 0 stays free.

Measured through the control server, same battery as every other profile:

| | qwen3.8-27b-v3 (UD-Q5_K_XL) | bonsai2-27b (PQ2_0) |
|---|---|---|
| File size | 20.9GB | 7.2GB |
| VRAM @131072 ctx, vision loaded | ~27GB across both GPUs | ~12.4GB on one GPU |
| Load time | ~2.5 min | ~15 s |
| Speed | ~17 tok/s (28-30 with MTP) | ~42 tok/s |
| Tool-calling (1024 budget ×3 / 400 budget ×5) | 3/3, 5/5 | 3/3, 5/5 |
| Streamed tool call | valid | valid |
| Vision | yes | yes |

A 3-step tool loop (`read_file` → `get_weather` → final answer) also
completed correctly.

**What this does not show.** Answer quality is unmeasured here — the
vendor's "98.2% of FP16" figure is their own benchmark run. And the tests
above are short: the vendor's own
[KNOWN_ISSUES.md](https://huggingface.co/prism-ml/Ternary-Bonsai-2-27B-gguf/blob/main/KNOWN_ISSUES.md)
lists malformed or looping tool calls as an open model limitation, which
would show up in long agentic sessions rather than in an 8-call battery.
Same file: `reasoning_effort: "high"` returns HTTP 500 (use `xhigh`, the
default, or `medium`), and exactly one system message is allowed, first.

## Three compressions of Qwen3.8-27B, benchmarked (`saluki-27b`)

[ConwayResearch/Underdog-Saluki-27B-1.0](https://huggingface.co/ConwayResearch/Underdog-Saluki-27B-1.0)
is a third compression of the same base model: an IQ2-mix GGUF (~2.3
bits/weight, 7.89GB, built on ISTA-DASLab's GSQ-RCO quant) tuned to keep
tool calling intact. Unlike Bonsai it's a standard GGUF and runs on stock
`C:\llama.cpp`. The profile mirrors `bonsai2-27b`: one GPU (`--device
CUDA1`), 131072 ctx, q8_0 KV, Q8_0 mmproj for vision, sampling from the
model card (temp 0.6 / top_p 0.95 / top_k 20).

All three were run through the same harness on 2026-10-12 (llama.cpp b11560
for qwen and Saluki, prism-b10754 for Bonsai), each at its normal profile
settings: thinking off, temperature 0, same questions in the same order.
Public datasets, scored automatically:

| | qwen3.8-27b-v3 | saluki-27b | bonsai2-27b |
|---|---|---|---|
| Quant (bits/weight) | UD-Q5_K_XL (~5.5) | IQ2-mix (~2.3) | PQ2_0 ternary (1.72) |
| File / VRAM @131072 ctx | 20.9GB / 27.3GB on 2 GPUs | 7.9GB / 13.4GB on 1 GPU | 7.2GB / 12.3GB on 1 GPU |
| BFCL v3 tool calling (150) | 124 (82.7%) | 130 (86.7%) | 133 (88.7%) |
| MMLU-Pro, 10/category (140) | **82 (58.6%)** | 75 (53.6%) | 63 (45.0%) |
| ThaiExam: O-NET/TGAT/A-Level (354) | **250 (70.6%)** | 212 (59.9%) | 184 (52.0%) |
| GSM8K (60) | 59 | 58 | 59 |
| HumanEval, executed (50) | 47 | 47 | 46 |
| MMLU-Pro math, thinking on (6) | 4 | 4 | 4 |
| Obeys "reply with only the letter" (140) | 139 | 134 | **58** |
| Generation, short context | 17.3 tok/s | 34.0 tok/s | 41.9 tok/s |
| Prefill / generation @ ~30k-token prompt | 852 / 14.5 tok/s | 762 / 28.1 tok/s | 814 / 32.8 tok/s |
| Avg reasoning length, thinking on | 2,477 tokens | 3,320 tokens | 3,393 tokens |

What it says:
- **Tool calling, maths and code survive the compression**; on BFCL both
  small models even score a little higher (the gap is within noise at n=150,
  and it matches Saluki's own card, where the full model also scored lower).
  The full model loses most of its BFCL points on "irrelevance" (calling a
  tool when none fits: 20/30 vs 25/30 and 23/30).
- **Knowledge and Thai are what compression costs**: Thai exams 71% → 60%
  (Saluki) → 52% (Bonsai), A-Level hardest hit (67% → 52% → 39%). MMLU-Pro
  follows the same order. For Thai prompts (e.g. Video Studio's translation)
  this is the number that matters.
- **Bonsai doesn't follow output-format instructions well**: asked for a
  single letter it explained first 59% of the time. For anything that needs
  terse, exact output, Saluki or the full model is the safer pick.
- **Speed**: the small models generate 2–2.4x faster. Prefill is about the
  same on all three (~760–880 tok/s), so on long agent-harness prompts the
  advantage shrinks to the generation part. With thinking on, the small
  models think ~35% longer but still finish first.

Method notes: multiple choice uses a GBNF grammar that only allows one
option letter, so every model answers directly (otherwise Bonsai's habit of
explaining first works as chain-of-thought and lifted it to 85/140 on
MMLU-Pro, above qwen). BFCL is checked AST-style against the official
possible-answer files (same strictness as the leaderboard), not by the
official checker itself. Samples are fixed with seed 0. Small samples:
treat 1–3 item differences as noise.

### Same size class, four quantizers (`qwen3.8-27b-bartowski`, `-ggml-org`, `-nvfp4`)

Qwen publishes no GGUF of Qwen3.8-27B (only BF16 and FP8 safetensors), so
"official" isn't on the table. Instead, the Unsloth file behind
`qwen3.8-27b-v3` was run against three other quantizers' builds of the same
weights in the same 17-21GB class, with the same harness and profile
settings (2 GPUs, 131072 ctx, q8_0 KV), on 2026-10-12/13:

| | Unsloth UD-Q5_K_XL | bartowski Q5_K_M | ggml-org Q4_K_M | cdiamond NVFP4 |
|---|---|---|---|---|
| File / VRAM | 20.9GB / 27.3GB | 20.9GB / 27.6GB | 19.0GB / 26.1GB | **17.1GB / 23.7GB** |
| BFCL (150) | 124 | 123 | 123 | 126 |
| MMLU-Pro (140) | 82 | 85 | 84 | 83 |
| ThaiExam (354) | **250** | 242 | 247 | 240 |
| GSM8K (60) / HumanEval (50) | 59 / 47 | 58 / 48 | 59 / 47 | 59 / 49 |
| Decode, short ctx | 17.3 tok/s | 17.1 | 18.1 | **20.2** |
| Prefill / decode @ ~30k prompt | 852 / 14.5 | 1021 / 15.2 | 1077 / 16.0 | **1303 / 17.6** |
| 30k prompt + 128 tokens, wall | 45.4 s | 38.8 s | 36.9 s | **31.4 s** |

- **Quality is a wash.** Every row is within 1-3 items except ThaiExam,
  where Unsloth leads NVFP4 by 10 (2.8 points), borderline at n=354.
- **Speed is not.** Unsloth's file is the slowest at prefill; the NVFP4
  build (mostly Blackwell-native FP4, Q5_K/Q6_K on sensitive tensors) is
  +53% prefill and +17% decode at 30k, with 3.6GB less VRAM.
- ggml-org's plain Q4_K_M matches the Q5 files on quality at 2GB less.

**With MTP** (both files carry an MTP head; 15 GSM8K problems, greedy):

| | `qwen3.8-27b-v3-mtp` | `qwen3.8-27b-nvfp4-mtp` |
|---|---|---|
| Decode | 37.1 tok/s (2.2x) | 38.6 tok/s (1.9x) |
| Draft acceptance | 93.6% | 92.1% |
| Prefill / decode @ ~30k prompt | 673 / 27.4 | 962 / 25.7 |
| 30k prompt + 128 tokens, wall | 51.2 s | 38.2 s |
| VRAM | 29.3GB (GPU1 at 15.4/16.3GB) | 25.5GB |

MTP roughly doubles decode for both, but costs prefill (the draft head also
runs over the prompt), so on a 30k prompt with a short answer NVFP4 is
faster *without* MTP. Acceptance here is greedy (temp 0); at the profiles'
temp 1.0 it was 64-79% in earlier tests, so expect less in real use.
**For opencode-style long-prompt agent work, `qwen3.8-27b-nvfp4-mtp` was the
best of the dense 27B profiles on this rig** until `qwen3.8-27b-esatapedico` (next section): same quality as the Unsloth
file, the fastest prefill of the MTP options, and ~4GB more VRAM headroom.

### NVFP4 files that load on current llama.cpp (`qwen3.8-27b-esatapedico`, adopted)

Tested 2026-12-19. Two NVFP4 + MTP files of the same model whose tensors carry the
`.scale` that newer builds require: esatapedico MID-HIGH (16.9GB, attention in NVFP4) and
utautako Q6attn (17.4GB, attention in Q6_K). Both ran on b13468 (utautako
was deleted after the test); the old profile's
figures are from b12359, so speed differences mix the file and the build.

| `-ub` 512, draft depth 2 | `qwen3.8-27b-nvfp4-mtp` | esatapedico | utautako |
|---|---|---|---|
| Decode, greedy | 39.8 tok/s | 40.2 | **41.6** |
| Prefill / decode @ ~30k prompt | 1159 / 27.5 | **1300 / 31.8** | 1009 / 28.4 |
| 30k prompt + 128 tokens, wall | 30.9 s | **27.3 s** | 34.5 s |
| Correct tool calls (20) | 19 | 20 | 19 |
| ThaiExam (354) | 240* | 234 | 235 |
| Peak commit up to 46k tokens | **30.1GB** | 32.4GB | 31.7GB |

\* Measured in October without MTP. The gaps are within noise.

Tuning esatapedico (`-ub` / `--spec-draft-n-max`):

| | 512/2 | **512/3** | 512/4 | 1024/3 | 2048/4 |
|---|---|---|---|---|---|
| Decode, greedy | 40.2 | **45.0** | 49.1 | 44.8 | 49.3 |
| Draft acceptance | 93.2% | 89.8% | 85.2% | 89.8% | 85.2% |
| Prefill @ ~30k | 1300 | 1277 | 1228 | 1186 | 1053 |
| 30k prompt + 128 tokens, wall | 27.3 s | 27.7 s | 28.6 s | 29.5 s | 32.5 s |
| System commit left after the run | 5.2GB | 5.2GB | 5.2GB | 4.3GB | 2.7GB |

512/3 and 512/4 long-prompt figures are the mean of two runs, the rest one. A larger
`-ub` made prefill slower and used more memory. Depth 4 is faster on short prompts but
no faster at 30k, so the profile uses 512/3.

Checked in real use afterwards: in a tool-use test of 216 answers, timeouts at 180 s fell from 36
to 15, and answers with stray foreign script went from 25 to 30. In about 4.5 hours of use: 380
requests, 33.6 tok/s average decode, no memory errors.

The profile keeps `--alias qwen3.8-27b-nvfp4-mtp`, so clients need no change, and
`qwen3.8-27b-nvfp4-mtp` itself stays installed as the rollback. Scripts:
`bench/run_scale_models.sh`, `bench/run_ub512.sh`.

### New coding models: Flint and Swift 1.5 (`flint-40b`, `swift-1.5-mtp`)

Tested 2026-11-04 on llama.cpp b11960 against the profile opencode uses.

- **Flint** ([unsloth/flint-GGUF](https://huggingface.co/unsloth/flint-GGUF)
  UD-Q4_K_XL, Apache-2.0): Recursive's MoE coding-agent model, 39.8B total,
  ~2.5B active per token. Text only.
- **Swift 1.5** ([ukisai GSQ-RCO IQ3_S-mtp](https://huggingface.co/ukisai/Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF),
  custom Swift Open License): Qwen3.8-27B post-trained for agentic work.

| | `qwen3.8-27b-nvfp4-mtp` | `swift-1.5-mtp` | `flint-40b` |
|---|---|---|---|
| File / VRAM @131072 ctx | 17.1GB / 25.2GB | **12.1GB / 21.0GB** | 25.1GB / 28.3GB (GPU0 15.0/16.3) |
| Commit at load | 30.0GB | **26.3GB** | 31.2GB |
| **Thinking on, MMLU-Pro + Thai (61)** | 45 (74%) | **50 (82%)** | 42 (69%) |
| Thinking on: avg tokens / whole set | 1,758 / 53 min | **1,240** / 37 min | 2,183 / **33 min** |
| Replies cut at 8192 tokens | 6 | 3 | 5 |
| BFCL (150) | 126* | 125 | 119 |
| GSM8K (60) / HumanEval (50) | 59 / 49* | 59 / 47 | 57 / 47 |
| MMLU-Pro (140) / ThaiExam (354), one-letter grammar | 83 / 240* | 80 / 240 | not measurable |
| Decode, short ctx | 39.1 tok/s (greedy) | 40.9 | **73.8** |
| Prefill / decode @ ~30k prompt | 1012 / 25.5 | 729 / 28.7 | **1807 / 52.0** |
| 30k prompt + 128 tokens, wall | 35.0 s | 46.0 s | **17.9 s** |
| Vision | yes | yes | no |

\* Measured on `qwen3.8-27b-nvfp4` (same file, no MTP) on b11560; MTP shouldn't
change these answers, but it wasn't re-run.

- **Swift 1.5** gives the best answers per unit of time here. It scored highest
  with thinking on, though on 61 items that is only suggestive (paired against
  nvfp4-mtp: 5 vs 0 unique wins, p=0.06; against Flint: 9 vs 1, p=0.02). It
  thought 29% less than nvfp4-mtp on average, well short of the vendor's 58.5%,
  and still finished the set 30% sooner. Its weakness is prefill: compaction and
  other long re-reads take longer. Read the license before commercial use.
- **Flint** is the fastest by far and needs no MTP, but tool calling and thinking-on
  answers are its weakest here, and at 15.0/16.3GB on GPU0 it leaves little room.
- **Flint's template cannot turn thinking off.** `enable_thinking: false` is ignored,
  so its BFCL, GSM8K and HumanEval ran with thinking on and an 8192-token budget,
  while the others ran with it off: those rows favour Flint on answers and penalise
  it on time. The one-letter grammar can't measure it at all: forced to answer
  straight away, it says `I` (its usual first word) whatever the question, even with
  an empty think block forced first (1/12, against 9/12 when left to think).
- Not tested: real multi-step agent sessions. Too big for 32GB VRAM: DeepSeek V4.1
  Flash (72GB+), MiniMax M3.1 Flash (129GB+), Mistral Large 4. Flash-Next Coder must
  keep 29.6GB resident, likely leaving too little VRAM for a long context (not tried).
  Clover needs a build newer than v0.8.0.

## Streaming + tool calls: verified working on this build

Some llama.cpp versions have had bugs combining `stream: true` with `tools`
(malformed `tool_calls[].function.arguments`, or outright errors — see
[llama.cpp #20198](https://github.com/ggml-org/llama.cpp/issues/20198)). This
matters because several clients below stream by default. **Verified directly
against this build (b10621)**: streamed tool calls come back as correct
incremental JSON string deltas that concatenate into valid arguments, with a
correct final `finish_reason: "tool_calls"`. If you update llama.cpp later and
a client's tool use starts behaving oddly, this is the first thing to
re-check.

---

## Connecting your coding agents

Base URL for all of these: **`http://localhost:11435/v1`** (or
`http://<this-pc's-LAN-IP>:11435/v1` from another device — the server is
bound to `0.0.0.0`). Model id: **`qwen3.6-mtp`** (or `qwen3.6-main` if you
started that profile instead — check with `llama status`).

**API key is required** — llama-server is started with
`--api-key-file secrets\llama-api-key.txt` (generated once, gitignored, never
committed). Read the key with `type secrets\llama-api-key.txt` (cmd) or
`Get-Content secrets\llama-api-key.txt` (PowerShell) and paste it into each
client's API Key field below instead of a placeholder. Verified directly:
requests with no key or the wrong key get `HTTP 401`; only the real key gets
`HTTP 200`.

We deliberately chose **no proxy in front of llama-server** — connect every
client straight to `:11435`. A translation proxy (LiteLLM etc.) was
considered for gateway/external-access purposes and specifically to let
Claude Code talk to this model, but LiteLLM has open issues around dropping
`reasoning_content`/streamed `tool_calls` for custom OpenAI-compatible
backends — exactly the two things we spent the most effort getting reliable
directly against llama-server. Direct connection has zero such risk, so
**Claude Code is out of scope for this local model** (it can't speak
llama-server's OpenAI-shaped API without a translation layer of some kind);
the other five clients all speak OpenAI's format natively and connect
straight to llama-server with no compromises.

**Context/output token budget used throughout this section**: our `ctxSize`
is 131072. Several clients ask you to declare an input-token limit and an
output-token limit *separately*, and they must sum to no more than the total
context window. We use **122880 input + 8192 output = 131072** everywhere
that split is asked for — 8192 covers the `--reasoning-budget 2048` thinking
cap plus a generous ~6k for the actual answer/code, while leaving the bulk of
the window for input (file contents, tool defs, conversation history, which
matter more than output length for agentic coding). If you find outputs
getting cut off on big single-file generations, shift the split, e.g.
16384 output / 114688 input.

### opencode

**Requires opencode ≥1.18.19.** Every version through 1.18.18 hardcoded
`temperature: 0.55, top_p: 1` for any model whose ID contained "Qwen" -
silently overriding whatever this setup's `--temp`/`--top-p` was tuned to,
regardless of `config.json`
([`fix(opencode): remove Qwen sampling defaults`](https://github.com/sst/opencode/pull/43310),
merged 2026-08-21). Below 1.18.19, the sampling tuning documented throughout
this README may never have actually reached the model when driven through
opencode. Check with `opencode --version` (or `bun x opencode-ai@latest --version`)
and update if older.

Edit `~/.config/opencode/opencode.json` (global) or `opencode.json` in your
project root — uses the Vercel AI SDK's `@ai-sdk/openai-compatible` package
under the hood:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "local-llama": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "llama.cpp Local",
      "options": {
        "baseURL": "http://localhost:11435/v1",
        "apiKey": "<paste key from secrets\\llama-api-key.txt>"
      },
      "models": {
        "qwen3.6-mtp": {
          "name": "Qwen 3.6 MTP (Local)",
          "limit": { "context": 122880, "output": 8192 }
        }
      }
    }
  },
  "model": "local-llama/qwen3.6-mtp"
}
```

`limit.context` is input tokens only, `limit.output` is separate — matches
the 122880/8192 split explained above. Restart opencode fully after editing
— providers aren't hot-reloaded. Switch models anytime with `/models` in the
TUI.

### Zed

Menu → Open Settings (or the Agent Panel's settings gear → "Add Provider").
Add to `settings.json`:

```json
{
  "language_models": {
    "openai_compatible": {
      "llama-cpp": {
        "api_url": "http://localhost:11435/v1",
        "available_models": [
          {
            "name": "qwen3.6-mtp",
            "display_name": "Local Qwen3.6-MTP",
            "max_tokens": 131072,
            "max_output_tokens": 8192,
            "capabilities": {
              "tools": true,
              "images": false,
              "parallel_tool_calls": false
            }
          }
        ]
      }
    }
  }
}
```

Note Zed's `max_tokens` means something different from opencode/Copilot's
input-only fields above — here it's the model's **total** context window, so
it's set to the full 131072, with `max_output_tokens` (8192) as a separate
additional cap on generation length, not subtracted from it.

Zed reads the API key from an **environment variable**, not the settings
file — derived from the provider key as `<PROVIDER_ID>_API_KEY` uppercased
(here: `LLAMA_CPP_API_KEY`). Set it to the real key from
`secrets\llama-api-key.txt` before launching Zed.
Then pick the model from the Agent Panel's model picker.

Known gotcha: some users report Zed hangs/"loading forever" after
hand-editing `settings.json` with a local `api_url` — if that happens, use
the UI "Add Provider" modal instead and restart Zed
([zed-industries/zed#58443](https://github.com/zed-industries/zed/issues/58443)).

**Recommend Zed ≥1.18.0** (2026-08-26): fixes the inline assistant "doing
nothing" when a model emits reasoning before its tool call
([#61220](https://github.com/zed-industries/zed/pull/61220)) - exactly this
setup's thinking-then-tool-call pattern. Only affects the inline assistant,
not the main Agent Panel.

### Cline (VS Code)

**Requires Cline ≥4.1.13.** Versions 4.1.12 and earlier had a bug where a
custom OpenAI-Compatible model's capability list, when inferred from
convenience flags like `supportsReasoning` (true for reasoning models like
every profile here), was read as an authoritative denial and **silently
stripped every tool from the request** - tool-calling would appear to just
not work, with no visible error
([release notes for 4.1.12](https://github.com/cline/cline/releases/tag/v4.1.12)
and [4.1.13](https://github.com/cline/cline/releases/tag/v4.1.13), both
2026-08-21/22). If Cline + a local reasoning model ever silently refused to
call tools, this bug is the likely explanation. Current is 4.1.17, which
also added "Qwen3.8 27B" to Cline's built-in model catalog - check
**Help → About** or the extension's marketplace page for your version.

Settings gear → **API Provider: "OpenAI Compatible"**:
- **Base URL**: `http://localhost:11435/v1`
- **API Key**: the real key from `secrets\llama-api-key.txt`
- **Model ID**: `qwen3.6-mtp`
- **Context Window Size**: `131072`, **Max Output Tokens**: `8192` — set these
  manually, Cline doesn't reliably pick them up from `/v1/models` for local
  servers.

Known llama.cpp-side gotchas seen in the wild (not confirmed on this specific
build, see "verified working" note above, but worth knowing about if you
update llama.cpp later): malformed `tool_calls` arguments over streaming
([llama.cpp#20198](https://github.com/ggml-org/llama.cpp/issues/20198)), and
a report of the llama.cpp provider misbehaving specifically in Cline's CLI
mode ([cline#7079](https://github.com/cline/cline/issues/7079)).

### GitHub Copilot Chat (VS Code)

Supported via VS Code's BYOK "Custom Endpoint" model provider (stable as of
VS Code 1.122):

1. Command Palette → **"Chat: Manage Language Models"**.
2. **Add Models** → **Custom Endpoint**.
3. Name it (e.g. "llama.cpp Local"), API type **Chat Completions**.
4. Enter the real key from `secrets\llama-api-key.txt` when prompted.
5. VS Code opens `chatLanguageModels.json` to finish the entry — set:
   - `id`: `qwen3.6-mtp`
   - `url`: `http://localhost:11435/v1/chat/completions`
   - `toolCalling: true`
   - `maxInputTokens: 122880`, `maxOutputTokens: 8192` — VS Code's docs are
     explicit that these two **must sum to no more than the model's actual
     context window** (131072 here); setting them wrong misreports capacity
     to VS Code and breaks its context-usage display.
6. Select it from the Chat model picker.

**Caveat**: this only affects Copilot **Chat**. Inline ghost-text code
completions stay on GitHub's hosted models regardless — there's no way to
redirect those to a local model.

### Open WebUI

Admin Settings → **Connections** → Add Connection:
- **API Base URL**: `http://localhost:11435/v1`
- **Auth Type**: **Bearer** (not Session/OAuth/Entra ID — those forward
  Open WebUI's own login session/SSO identity to the backend, which
  llama-server doesn't understand; it only checks a static bearer token)
- **API Key**: the real key from `secrets\llama-api-key.txt`
- Click **Verify Connection**, then select a model from the list.

**For image uploads**: switch to the **`qwen3.6-main`** profile
(`llama restart qwen3.6-main`) — that's the one with the vision projector
loaded, not `qwen3.6-mtp`. Upload an image in the chat and ask about it like
normal; verified working (see "The model" section above).

Confirmed working end-to-end by the user.

### Claude Code — deliberately not supported here

Claude Code's `ANTHROPIC_BASE_URL` only accepts backends that speak the
**Anthropic Messages API format**; llama-server speaks **OpenAI**'s format —
a different shape, so it can't connect directly no matter how it's
configured. The only way to bridge them is a translation proxy (e.g. LiteLLM,
which exposes an Anthropic-compatible `/v1/messages` endpoint that translates
to an OpenAI-compatible backend) sitting in front of llama-server, with
`ANTHROPIC_BASE_URL` pointed at the proxy instead.

We evaluated this and decided against it **on purpose**: LiteLLM has open
upstream issues around dropping `reasoning_content` and streamed
`tool_calls` specifically for custom OpenAI-compatible backends — the exact
two things this whole setup was tuned to get right (reasoning-budget,
MTP speculative decoding, verified streaming+tool-calls). Adding a proxy
layer just for Claude Code would reintroduce risk we've already eliminated
for the other five clients, for the sake of one. So: **this local model is
not wired up for Claude Code**, by choice, not by ignorance of the option.
If that trade-off ever changes, the LiteLLM `config.yaml` needed is already
known (custom `model_list` entry, explicit `model_info` context/output
limits, `general_settings.master_key` for auth) — just not deployed.

---

## Network exposure

`llama-server.exe` (port 11435) now requires the API key in
`secrets\llama-api-key.txt` — verified: no key or a wrong key gets `HTTP 401`.

The **control server (port 4570) still has no authentication** — anyone who
can reach it can start/stop/restart/switch models on your machine. Both
still bind to `0.0.0.0` (LAN reachable) per your setup. Fine on a trusted
home LAN.

### Exposing this beyond your LAN

Evaluated, not deployed. Two common approaches for reaching this from
outside your home network:
- **Tailscale/ZeroTier (recommended)** — private VPN mesh, no port-forwarding,
  built-in TLS, only reachable from your own enrolled devices. Safest by
  far since nothing is actually public.
- **Cloudflare Tunnel** — gives a real public URL, usable from any device
  without installing a VPN client, but means the endpoint really is public.

Either way, keep the control server (4570) LAN-only/Tailscale-only even if
you expose the model port (11435) more broadly — its `--api-key-file` auth
protects the model API, but nothing protects the control server from someone
who can reach it.

## Adding/editing profiles

Each profile in `config.json`:

```json
"my-profile-name": {
  "model": "subfolder/model.gguf",
  "host": "0.0.0.0",
  "port": 11435,
  "ctxSize": 131072,
  "gpuLayers": 999,
  "parallel": 1,
  "flashAttn": "on",
  "cacheTypeK": "q8_0",
  "cacheTypeV": "q8_0",
  "extraArgs": "--alias my-name --any --other --llama-server --flags"
}
```

A profile may also set its own `"llamaDir"` and `"modelsDir"` to run from a
different llama.cpp install than the top-level ones — used by `bonsai2-27b`,
which needs a fork (see "Bonsai 2 27B" above). Profiles that omit them use
the top-level values as before.

Only fields you set are passed as flags; anything omitted lets llama-server's
own `--fit` (on by default) auto-tune it to whatever VRAM is free. Changes
take effect on the next `llama start`/`llama restart` — a running model isn't
hot-reloaded.

## Troubleshooting

- `llama status` shows CRASHED → `llama logs 200` to see why the process died.
- **`got exception: bad allocation`, then a crash on
  `GGML_ASSERT(batch.slot_batched || batch.size() == 0)`** (seen 2026-10-13
  with opencode left running overnight on `qwen3.8-27b-nvfp4-mtp`, context at
  58-90k tokens). The machine ran out of *virtual* memory: Windows logged
  "low virtual memory" (System log, event 2004) naming llama-server at
  42-45GB committed. On Windows every VRAM allocation is also charged
  against system commit, so a fully offloaded 2-GPU profile already commits
  ~30GB at load, and the automatic pagefile caps commit at RAM + 3×RAM
  (12 + 36GB here). What grows on top is the per-slot **context
  checkpoints** (default 32): reproduced with a growing opencode-style
  conversation, commit went 30.7 → 34.8GB by 46k tokens with defaults and
  with `--cache-ram 0` alone, but only 30.7 → 32.2GB by 84k tokens with
  `--ctx-checkpoints 4` added. **Every profile now passes
  `--cache-ram 0 --ctx-checkpoints 4`.** The cost: fewer rollback points for
  the recurrent layers, so a client that rewrites earlier history (e.g.
  context compaction) may re-process more of the prompt. If it still happens,
  set a fixed, larger pagefile (System Properties → Advanced → Virtual
  memory) or fix the missing 4GB of RAM.
  **Re-measured on v1.0.0 (2026-11-14), with `--load-mode dio`:** checkpoints are
  reference-counted now (#30137) but 32 still grows without limit (30.6 → 33.4GB
  by 53k tokens, still climbing). 16 levels off at 32.5GB, too close to this
  machine's commit limit. **8 levels off at 31.4GB up to 84k tokens**, so
  `qwen3.8-27b-nvfp4-mtp` now uses `--ctx-checkpoints 8`: twice the rollback
  points of 4 for ~1GB commit. The other profiles keep 4 (not measured).
- **RAM, not commit: `--load-mode dio` on every profile (2026-11-14).** With the
  default mmap, llama-server keeps the model file's pages in its working set
  even though the weights live on the GPUs: `qwen3.8-27b-nvfp4-mtp` sat at 8.0GB
  working set and left 0.4GB of the 12GB free. With `--load-mode dio` (DirectIO,
  new for Windows in v1.0.0) it is 2.3GB, free RAM 6.1GB, the load takes 56 s
  instead of 107 s, and speed is unchanged (8k prompt: 1124 / 34.8 tok/s vs
  1033 / 31.9). The cost is ~0.9GB more commit, because tensors kept on the CPU
  side are copied instead of mapped. `none` gives the same RAM but loads slower
  (77 s). One-GPU profiles: `bonsai2-27b` 1.1GB working set, 6.9GB free. The
  PrismML fork also takes `--load-mode dio`.
- "model file not found" on start → check the `model` path in `config.json`
  is correct relative to `modelsDir`.
- If `llama` isn't recognized after `install.ps1`, open a new terminal.
- A client's tool calls fail/hang intermittently → check its `max_tokens` is
  at least ~1024; below that, `--reasoning-budget 2048` doesn't help since
  the client's own limit is hit first.
- Client shows a huge/wrong context window → local servers don't always
  report `n_ctx` correctly via `/v1/models`; set it manually in the client
  to match `ctxSize` in `config.json` (131072).
