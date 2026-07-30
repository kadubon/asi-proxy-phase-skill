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

## Install

### Cross-client project installation

Copy the inner `asi-proxy-phase-skill/` directory to the cross-client Agent Skills path:

```text
<your-project>/.agents/skills/asi-proxy-phase-skill/
```

The resulting file must exist:

```text
<your-project>/.agents/skills/asi-proxy-phase-skill/SKILL.md
```

### User-level installation

Clients may also support a user-level skills directory. For example, copy the inner
directory to the skills location documented by your client. Do not copy only `SKILL.md`;
the references, scripts, and assets are part of the skill.

The release page provides a skill-only ZIP and SHA-256 checksum for installation without
cloning this repository.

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

```bash
python scripts/validate_packet.py path/to/intervention-packet.json
```

Search the offline knowledge indexes:

```bash
python scripts/query_sources.py --query "memory staleness provenance" --kind all
python scripts/query_sources.py --dimension verification_capacity --kind repo
```

Every bundled script is non-interactive and uses Python's standard library.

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

```bash
python scripts/refresh_sources.py --check
```

Maintainers may use `--write` during an intentional update. Changed records are marked
for semantic review; summaries are never silently regenerated as if they remained valid.
Only the public GitHub user endpoint and the public research catalog are source inputs.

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
