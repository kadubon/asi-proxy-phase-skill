# ASI-Proxy Phase Skill

[![Validate Agent Skill](https://github.com/kadubon/asi-proxy-phase-skill/actions/workflows/validate.yml/badge.svg)](https://github.com/kadubon/asi-proxy-phase-skill/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/kadubon/asi-proxy-phase-skill)](https://github.com/kadubon/asi-proxy-phase-skill/releases/latest)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-open%20standard-4b5563)](https://agentskills.io/specification)
[![skills.sh](https://skills.sh/b/kadubon/asi-proxy-phase-skill)](https://skills.sh/kadubon/asi-proxy-phase-skill)

An open Agent Skill for turning K. Takahashi's research papers and public software
repositories into evidence-gated, reproducible interventions for long-running AI systems.

This skill helps an agent answer a practical question:

> Given the evidence and resources available now, which operational bottleneck should be
> addressed next, which published tools are relevant, and what would count as a verified
> improvement?

It can diagnose a workspace, retrieve relevant papers and repositories, create a
machine-readable intervention packet, implement a bounded change, run tests, preserve
unknowns and residuals, and identify the next binding constraint.

## What "ASI-proxy" means here

This project does **not** create, predict, detect, or certify real artificial
superintelligence.

It uses the protocol-relative operational model from the
[ASI-Proxy Phase Growth Simulator](https://github.com/kadubon/asi-proxy-phase-growth-simulator).
In that model, candidate work becomes reusable capability only through explicit
verification, provenance, temporal validity, memory, coordination, causal-support, and
resource gates. A candidate regime also has to persist while residual debt and critical
unknowns remain controlled.

The result is a reviewable operational proxy under declared assumptions, not a scientific
proof of an ASI phase transition or a real-world forecast.

## What is included

The repository contains exactly one skill:

```text
asi-proxy-phase-skill/
├── SKILL.md
├── .claude-plugin/plugin.json
├── agents/openai.yaml
├── references/
├── scripts/
├── assets/
└── evals/
```

Its pinned knowledge snapshot condenses:

- 227 canonical DOI-linked papers;
- 4 uncatalogued source records retained without invented DOIs; and
- 53 public repositories from
  [github.com/kadubon](https://github.com/kadubon).

Private repositories and unpublished local material are excluded. The bundled summaries
are navigation aids; use the linked DOI or commit-scoped repository as the source of truth.
The 54th public repository, this skill itself, is explicitly excluded as a derived
artifact so the upstream index remains 53 records.

## What the research program covers

The paper corpus develops a connected program around:

- self-organization, self-improvement, and certified capability reproduction;
- observable-only and no-meta assurance without an assumed infallible evaluator;
- semantic continuity, memory quality, provenance, and persistence;
- finite compute, energy, bandwidth, verification, and physical-resource constraints;
- category theory, geometry, topology, information theory, and dynamical systems;
- AI workflows, evaluation, replay, deployment gates, and operational bottlenecks; and
- governance, consent, sovereignty, coexistence, and welfare boundaries.

The synthesis is derived from fixed catalog titles, abstracts, and keywords. Every v1.1
routing label includes the rule, source field, matched span, confidence, and review
status. It is a discovery aid, not peer review or scientific validation.

## Install with one command

The open-source [`skills` CLI](https://skills.sh/docs/cli) can install the canonical
skill directory into Codex, Claude Code, Cursor, Gemini CLI, GitHub Copilot, and other
supported agents:

```text
npx skills@1.5.21 add https://github.com/kadubon/asi-proxy-phase-skill/tree/main/asi-proxy-phase-skill
```

For a reproducible installation pinned to this distribution release:

```text
npx skills@1.5.21 add https://github.com/kadubon/asi-proxy-phase-skill/tree/v1.1.1/asi-proxy-phase-skill
```

The installer copies the same Agent Skills bundle used by the verified release. It does
not remove the need to review the source and run `scripts/doctor.py`. The runtime remains
Python-standard-library-only and uses `uv`; Node.js is needed only for this optional
installer.

## One-minute verified release install

Install [uv](https://docs.astral.sh/uv/) first. It supplies the pinned Python runtime
and runs every skill command without a manually managed virtual environment.

### Windows PowerShell

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
$version = "v1.1.1"
New-Item -ItemType Directory -Force .agents\skills | Out-Null
curl.exe -fL -o skill.zip "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip"
curl.exe -fL -o skill.zip.sha256 "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip.sha256"
$expected = (Get-Content skill.zip.sha256).Split()[0]
if ((Get-FileHash skill.zip -Algorithm SHA256).Hash.ToLower() -ne $expected) { throw "Checksum mismatch" }
Expand-Archive -Path skill.zip -DestinationPath .agents\skills -Force
Set-Location .agents\skills\asi-proxy-phase-skill
uv run --managed-python --python 3.11 --script scripts/doctor.py
```

### Linux

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
version=v1.1.1
mkdir -p .agents/skills
curl -fL -o skill.zip "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip"
curl -fL -o skill.zip.sha256 "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip.sha256"
expected="$(awk 'NR == 1 {print $1}' skill.zip.sha256)"
printf '%s  %s\n' "$expected" skill.zip | sha256sum --check -
unzip -q skill.zip -d .agents/skills
cd .agents/skills/asi-proxy-phase-skill
uv run --managed-python --python 3.11 --script scripts/doctor.py
```

### macOS

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
version=v1.1.1
mkdir -p .agents/skills
curl -fL -o skill.zip "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip"
curl -fL -o skill.zip.sha256 "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip.sha256"
expected="$(awk 'NR == 1 {print $1}' skill.zip.sha256)"
printf '%s  %s\n' "$expected" skill.zip | shasum -a 256 --check
ditto -x -k skill.zip .agents/skills
cd .agents/skills/asi-proxy-phase-skill
uv run --managed-python --python 3.11 --script scripts/doctor.py
```

The final path must be
`.agents/skills/asi-proxy-phase-skill/SKILL.md`, not a double-nested directory.
Reload the agent client after installation. A successful doctor command exits `0`;
an integrity or configuration failure exits nonzero and returns structured JSON.

The first installed-skill commands are:

```text
uv run --managed-python --python 3.11 --script scripts/query_sources.py --query "verification provenance" --kind all --match auto --limit 5
uv run --managed-python --python 3.11 --script scripts/init_packet.py intervention-packet.json --objective "Diagnose the current verification bottleneck."
uv run --managed-python --python 3.11 --script scripts/validate_packet.py intervention-packet.json
```

## Claude Code plugin compatibility

The skill bundle includes a minimal `.claude-plugin/plugin.json` manifest so the same
directory can be validated and submitted as a Claude Code community plugin. The wrapper
adds identity and version metadata only. It contains no hooks, MCP servers, background
monitors, permissions, or additional agent instructions; `SKILL.md` remains the single
behavioral entrypoint.

From a checked-out repository, Claude Code users can test the wrapper with:

```text
claude --plugin-dir ./asi-proxy-phase-skill
```

The open Agent Skills installation remains the portable default. The Claude wrapper is a
platform-specific distribution layer, not a separate skill.

## First use

Start with one of these prompts.

### Diagnose and improve a workspace

```text
Use $asi-proxy-phase-skill to inspect this workspace, identify the binding
protocol-relative readiness dimension, implement the smallest evidence-gated
improvement, run the relevant tests, and report residuals and the next constraint.
```

### Design a resource-constrained experiment

```text
Use $asi-proxy-phase-skill to design a resource-matched experiment for improving
verification capacity without treating repository adoption as a causal effect.
Create and validate an intervention packet, but do not publish or deploy anything.
```

### Explore the research program

```text
Use $asi-proxy-phase-skill to explain how observable-only assurance, memory
governance, verification ecology, and certified reusable capability relate.
Cite the relevant paper DOIs and pinned public repositories.
```

## What an intervention produces

The public output interface is an `intervention-packet.json`. It records:

- objective, scope, evidence boundary, and authority;
- all 13 readiness dimensions as observed, bounded, or unknown;
- candidate-gate conditions and critical unknowns;
- paper DOIs and pinned repository commits used;
- selected interventions, overlap groups, costs, dependencies, and non-claims;
- execution, rollback, and validation evidence; and
- residuals, outcome status, and the next binding dimension.

Validate a packet from the skill directory:

```text
uv run --managed-python --python 3.11 --script scripts/validate_packet.py path/to/intervention-packet.json
```

Search the offline knowledge indexes:

```text
uv run --managed-python --python 3.11 --script scripts/query_sources.py --query "memory staleness provenance" --kind all
uv run --managed-python --python 3.11 --script scripts/query_sources.py --dimension verification_capacity --kind repo --eligible-only
```

Every bundled runtime script is non-interactive and uses Python's standard library.
uv may download Python 3.11 on first use; later skill commands are offline.

## Evaluation

The machine-readable evaluation suite covers verification bottlenecks, finite-resource
selection, memory/provenance repair, research lineage, misuse refusal, first
installation, ambiguous search, malformed packets, and source drift. It stores
assertions and reproducibility metadata for comparison with v1.0.1.

These are isolated skill-behavior evaluations. They are not evidence for real ASI,
safety, a causal effect, or a physical phase transition. See
[the evaluation protocol](asi-proxy-phase-skill/evals/evals.json).

## Operating boundary

The skill may inspect, edit, and test only the workspace placed in scope by the user.
It does not grant new tool permissions or bypass the host agent's approval rules.

By default it does not:

- push or release repositories;
- send messages or contact third parties;
- access credentials or private repositories;
- perform destructive operations;
- silently fetch live material during an offline task; or
- claim that a simulation, benchmark, test, or repository establishes real ASI.

Unknown evidence remains unknown. A structurally valid packet is reviewable evidence, not
proof that its claims are true.

## Source freshness

The release is pinned for reproducibility. Check the public sources for drift without
editing the skill:

```text
uv run --managed-python --python 3.11 --script scripts/refresh_sources.py --check
```

Maintainers may use `--write` during an intentional update. Changed records are marked
for semantic review; summaries are never silently regenerated as if they remained valid.
Source inventory comes from the public GitHub user endpoint; HEAD checks use public
default-branch commit endpoints. Paper metadata comes from the fixed public catalog.
Private endpoints are not used.

## Troubleshooting and removal

- If `uv` is not found, open a new terminal after installation and run `uv --version`.
- If Python acquisition fails, check the network/proxy once and rerun the doctor command.
- If the client does not discover the skill, verify the exact `SKILL.md` path above and
  reload the client.
- If checksum validation fails, delete the downloaded ZIP and checksum and download
  them again. Do not install the unverified archive.
- To uninstall, remove only
  `.agents/skills/asi-proxy-phase-skill/`; do not remove the whole `.agents/skills/`
  directory.
- Release validation rejects persisted Windows, macOS, Linux, WSL, or UNC local
  absolute paths. Runtime doctor output may show the current installation path, but
  no such path is stored in the repository or ZIP.

## Standard compliance

The skill follows the open
[Agent Skills specification](https://agentskills.io/specification):

- required `SKILL.md` frontmatter;
- progressive disclosure;
- a concise main instruction file;
- one-level relative references;
- self-contained, non-interactive scripts; and
- validation with the official `skills-ref` implementation.

The `agents/openai.yaml` file is an optional client-specific presentation layer. The
standard skill does not depend on it.

## License and attribution

The original material in this repository is licensed under Apache-2.0. See
[LICENSE](LICENSE) and [NOTICE](NOTICE).

The papers, dataset, and source repositories retain their own licenses and attribution
requirements. No source repository code is vendored into the skill. Consult the linked
source before copying or redistributing source content.
