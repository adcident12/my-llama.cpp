# llama-stroller: notes for Claude

Windows control server + CLI + tray for running llama.cpp profiles ("Llama Controller").
README.md is the full record (upgrade history, every benchmark, client setup). The user writes
in Thai; answer in Thai. On long jobs (benchmarks, downloads) report progress along the way.

**This repo is public.** Current state, network, clients, MCP setup and open items are in
`CLAUDE.local.md` (gitignored, on the owner's machine only). Never commit IPs, domains, host names,
names of private services or their test results, firewall or logging setup, or keys: not in files,
logs, test prompts or commit messages. Scan the outgoing diff for them before every push.

## The machine and its hard limits
- 2x RTX 5060 Ti 16 GB (Blackwell, sm_120), AMD FX-8350, **12 GB RAM visible** (4x4 GB
  installed and all four DIMMs detected at 667 MHz, so 4 GB is reserved/unmapped rather than
  a dead stick), Windows 10, driver 617.14 reports CUDA (UMD) 13.4. PCIe is gen2 max:
  GPU 0 x8, GPU 1 x4.
- **Virtual memory is the real ceiling, not VRAM.** On Windows every VRAM allocation is also
  charged to system commit, so a fully offloaded 2-GPU profile commits ~30 GB at load, and
  the automatic pagefile caps commit at RAM + 3x RAM (~48 GB). Per-slot context checkpoints
  used to grow it ~90 MB per 1k tokens until llama-server hit `bad allocation` and crashed
  on a GGML_ASSERT (opencode overnight, 2026-10-13). **Every profile now has
  `--cache-ram 0 --ctx-checkpoints 4`. Keep them on new profiles.** Verified fixed: 2,550
  opencode requests up to 110k tokens, zero errors, zero Windows event-2004 warnings.
- **RAM: every profile has `--load-mode dio` (2026-11-14, v1.0.0).** With the default mmap the
  model file's pages sat in llama-server's working set (8 GB, 0.4 GB of RAM free); with DirectIO
  it is 2.3 GB and ~6 GB stays free, loads ~2x faster, same speed, ~0.9 GB more commit.
  `qwen3.8-27b-nvfp4-mtp` uses `--ctx-checkpoints 8` (flat at 31.4 GB to 84k tokens; 16 and 32
  still grow or sit too close to the commit limit). Keep both on new profiles.
- Disk C: ~178 GB free (2026-12-06, after pruning 8 profiles and their models). The pagefile
  grows on its own when big models load.

## Which profile for what (from the benchmarks in README)
- **New 2026-11-04, worth trying for opencode: `swift-1.5-mtp`.** Thinking on it scored 50/61 vs
  45 for nvfp4-mtp (p=0.06), finished 30% sooner and uses 4 GB less VRAM, but prefill is slower
  (729 vs 1012 tok/s at 30k) and it has a custom license. `flint-40b` is about twice as fast
  (52 tok/s, 1807 prefill at 30k) but weaker: 42/61, BFCL 119, no vision. Its template cannot turn
  thinking off and it answers one-letter grammar prompts at random, so it needs `mc_think`.
  Not yet tried in real agent sessions.
- **opencode / agentic coding, current: `qwen3.8-27b-esatapedico`** (see CLAUDE.local.md).
- **Before it, now the rollback: `qwen3.8-27b-nvfp4-mtp`.** Same quality as Unsloth's
  `qwen3.8-27b-v3` (within noise everywhere, ThaiExam -10/354), fastest prefill of the MTP
  options (962 vs 673 tok/s at 30k), 38.6 tok/s decode greedy, ~4 GB more VRAM headroom.
- **One GPU, Thai matters: `saluki-27b`** (Thai 60%, follows terse-output instructions).
  **`bonsai2-27b`** is the fastest one-GPU option but the weakest at Thai (52%) and ignores
  "answer only X" instructions 59% of the time; it is what Video Studio was set up with.
- `qwen3.6-mtp` (MoE, ~74 tok/s) has never been run through the benchmark harness, and
  has no vision (old model-card limit; MTP + mmproj now works on other profiles, so it may
  be addable: untested).

## Gotchas learned the hard way
- `llama start X` refuses while another profile runs: `llama stop` first.
- The CLI is not on PATH in the Bash tool. Use `cli\llama.cmd` from the repo root. The
  `claude` CLI is at
  `%USERPROFILE%\.vscode\extensions\anthropic.claude-code-<ver>-win32-x64\resources\native-binary\claude.exe`.
- Stopping a background task does not kill its child processes. Kill leftover
  `python.exe`/`bash.exe` by command line, or they keep sending requests to whatever model
  loads next (this once wrote one model's results under another's name).
- Git Bash `curl` mangles Thai. Send Thai through Python with `PYTHONIOENCODING=utf-8`.
- After an upgrade, diff `llama-server --help` against the backup's (b11560 moved the
  default port to 9931; harmless since every profile sets `--port`).
- In config.json, `extraArgs` is ONE space-separated string, not a list.

## Benchmark harness (`bench/`)
Scripts and every result from 2026-10-12/13. Needs a venv with `pyarrow` and the datasets
in `bench/data` (not committed; re-download from Hugging Face: gorilla-llm BFCL v3 +
possible_answer, openai/gsm8k, TIGER-Lab/MMLU-Pro, openai/openai_humaneval,
typhoon-ai/thai_exam). `regress.py` = thinking-off calls looking for slashes. `mc_think` = the
thinking-on suite, the only one comparable for models that always think. `bench.py <label> [suites]` talks to :11435 at temp 0 with thinking
off, appends to `results/<label>.jsonl` and resumes after a crash. Multiple choice is
GBNF-constrained to one letter on purpose (otherwise models that explain first get free
chain-of-thought). `validate.py` = upgrade check (tool call, streamed call, tool loop,
vision). `longctx.py` = prefill/decode at 8k and 30k. `memgrow.py` = the commit-growth
reproduction. `run_*.sh` show how a full run was driven.

## MCP server (`mcp-server.js`)
Read-only MCP over Streamable HTTP on :4571, code in `lib/mcp.js`, `lib/logstats.js`, `lib/clients.js`,
`lib/machine.js`. Its own process, NOT inside server.js: llama-server's stdout is piped through
server.js, so restarting server.js risks the running model. Non-loopback calls need the Bearer key in
`secrets/`. Never let a tool return prompt/completion text, keys, or full paths.
