# ASI-Proxy Phase Skill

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

## One-minute install

Install [uv](https://docs.astral.sh/uv/) first. It supplies the pinned Python runtime
and runs every skill command without a manually managed virtual environment.

### Windows PowerShell

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
$version = "v1.0.1"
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
version=v1.0.1
mkdir -p .agents/skills
curl -fL -o skill.zip "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip"
curl -fL -o skill.zip.sha256 "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip.sha256"
sha256sum --check skill.zip.sha256
unzip -q skill.zip -d .agents/skills
cd .agents/skills/asi-proxy-phase-skill
uv run --managed-python --python 3.11 --script scripts/doctor.py
```

### macOS

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
version=v1.0.1
mkdir -p .agents/skills
curl -fL -o skill.zip "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip"
curl -fL -o skill.zip.sha256 "https://github.com/kadubon/asi-proxy-phase-skill/releases/download/$version/asi-proxy-phase-skill-$version.zip.sha256"
shasum -a 256 --check skill.zip.sha256
ditto -x -k skill.zip .agents/skills
cd .agents/skills/asi-proxy-phase-skill
uv run --managed-python --python 3.11 --script scripts/doctor.py
```

The final path must be
`.agents/skills/asi-proxy-phase-skill/SKILL.md`, not a double-nested directory.
Reload the agent client after installation. A successful doctor command exits `0`;
an integrity or configuration failure exits nonzero and returns structured JSON.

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
uv run --managed-python --python 3.11 --script scripts/query_sources.py --dimension verification_capacity --kind repo
```

Every bundled runtime script is non-interactive and uses Python's standard library.
uv may download Python 3.11 on first use; later skill commands are offline.

## Evaluation

The v1.0.0 release candidate was tested in five isolated forward scenarios, each with
and without the skill. All critical assertions passed, all four intervention scenarios
produced valid 13-dimension packets, and the skill improved the applicable evidence,
safety, and claim-calibration rubric relative to the baselines.

The discovery description was also evaluated three times against 10 should-trigger and
10 near-miss queries. All 60 activation decisions matched the expected boundary. See
[the machine-readable evaluation results](asi-proxy-phase-skill/evals/results-v1.0.0.json)
and [the evaluation protocol](asi-proxy-phase-skill/evals/evals.json).

These are synthetic local evaluations of skill behavior, not evidence for real ASI,
safety, or a physical phase transition.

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
Only the public GitHub user endpoint and the public research catalog are source inputs.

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
