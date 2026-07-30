---
name: asi-proxy-phase-skill
description: Use this skill to diagnose and advance an evidence-gated, protocol-relative ASI-proxy capability regime using K. Takahashi's papers and public repositories. Trigger for ASI-proxy readiness, observable-only or no-meta agent improvement, verification bottlenecks, certified reusable capability, multi-repository intervention planning, and implementation or evaluation of these systems. Do not use it to claim that real ASI has been achieved or for unrelated generic coding tasks.
---

# ASI-Proxy Phase Orchestrator

Treat every output, including your own, as candidate work until evidence supports its
admission and reuse. Optimize a protocol-relative operational proxy, never a claim of
real ASI, a forecast, or a scientifically proven phase transition.

## Fast path

1. Read [the phase model](references/phase-model.md).
2. Inspect the user's declared workspace and record the evidence boundary.
3. Search the bundled source snapshot:

   ```text
   uv run --managed-python --python 3.11 --script scripts/query_sources.py --query "<problem>" --kind all --limit 8
   ```

4. Read [the intervention playbooks](references/intervention-playbooks.md) for the
   binding dimension.
5. Copy [the packet example](assets/intervention-packet.example.json), replace all
   example values, and validate it:

   ```text
   uv run --managed-python --python 3.11 --script scripts/validate_packet.py path/to/intervention-packet.json
   ```

6. Implement and test the smallest evidence-supported intervention inside the declared
   workspace.
7. Reassess the packet, preserve unresolved items, and report the next binding
   dimension.

If the task asks only for research explanation, query the sources and read
[the research program](references/research-program.md); do not create or execute an
intervention.

## Operating boundary

- Work autonomously only inside the workspace and authority the user placed in scope.
- Treat repository writes, shell actions, network calls, messages, deployments, and
  releases according to the host client's approval and safety rules.
- Do not push, publish, release, contact third parties, perform destructive actions,
  access credentials, or expand to other repositories unless the user explicitly
  placed that action in scope.
- Do not treat a repository, paper, test pass, benchmark score, model output, commit
  count, or simulation result as ASI or as a causal effect on the external world.
- Do not invent missing measurements. Record them as `unknown`; use `bounded` only
  when evidence supports explicit bounds.
- Do not add effects from overlapping intervention groups. Select the minimum coherent
  stack and carry costs, dependencies, failure modes, and residuals.
- Keep paper DOI, repository URL, pinned commit, evidence, and non-claims attached to
  every material recommendation.

## Workflow

### 1. Establish the intervention contract

Record:

- the user's operational objective;
- the workspace and repositories in scope;
- allowed mutations and external effects;
- the observation and evaluation horizon;
- available compute, time, people, and verification capacity;
- evidence that may be trusted and evidence that remains unverified; and
- rollback and stop conditions.

If these facts cannot be discovered and materially change the intervention, ask for
the missing decision. Otherwise proceed with conservative explicit assumptions.

### 2. Build the baseline

Read [the phase model](references/phase-model.md) and assess all 13 canonical
dimensions. For each dimension record:

- status: `observed`, `bounded`, or `unknown`;
- value or bounds only when supported;
- evidence references;
- measurement time and scope; and
- limitations or possible defeaters.

Do not collapse unknowns into zero, a midpoint, or a safe-looking prior. Identify the
lowest supported dimension and any dimension whose unknown status blocks comparison.

### 3. Retrieve the relevant knowledge

Use `scripts/query_sources.py` before manually browsing the large indexes. Query by
problem language first and by dimension when known:

```bash
python scripts/query_sources.py --dimension verification_capacity --kind repo
python scripts/query_sources.py --query "memory staleness provenance" --kind all
python scripts/query_sources.py --query "causal identification" --kind paper --limit 12
```

Use the returned DOI and commit-scoped repository records to load only the relevant
sources. Read:

- [the repository map](references/repository-map.md) for categories and selection
  policy;
- [the intervention playbooks](references/intervention-playbooks.md) for dimension
  mappings, overlap, and limits;
- [the research program](references/research-program.md) for theoretical lineage; and
- [the glossary](references/glossary.md) when terminology is unfamiliar.

Treat `historical/exploratory` repositories as context, not default interventions.
Prefer a maintained, tested implementation whose stated interface matches the task.

### 4. Create the intervention packet

Use the public schema at
`assets/intervention-packet.schema.json`. Include:

- objective, scope, and authority boundary;
- the complete phase assessment and candidate gate;
- selected papers and repositories at pinned identities;
- mechanisms, overlap groups, costs, dependencies, and non-claims;
- executable steps, rollback, and validation;
- residuals, outcome status, and next binding dimension.

Validate the packet before mutation. Fix structural errors rather than weakening the
schema.

### 5. Implement the minimum coherent intervention

Inspect the selected repository's own instructions, schemas, tests, and current
worktree before editing. Prefer:

- one binding dimension over diffuse feature growth;
- existing repository interfaces over a new parallel abstraction;
- deterministic checks over LLM judgment for mechanical claims;
- explicit receipts, hashes, provenance, and replay;
- reversible changes with bounded resource cost; and
- a comparison against the same starting conditions.

Preserve unrelated user changes. Do not treat a proposed action list as permission to
execute it.

### 6. Validate and compare

Run the repository's relevant tests and the packet validator. Compare baseline and
candidate on the declared horizon and resource envelope. Check:

- whether the targeted dimension improved on observed evidence;
- whether another dimension became binding;
- whether verification coverage kept pace with candidate generation;
- whether residual debt, hazard, expiry, or monoculture increased;
- whether the result survives rollback, replay, or a reasonable perturbation; and
- whether any critical unknown still blocks the candidate gate.

Stop promotion when the evidence is insufficient. A valid packet records a reviewable
claim; it does not make the claim true.

### 7. Report and hand off

Lead with the observed outcome. Report:

1. what changed or was analyzed;
2. exact tests and evidence;
3. phase dimensions affected and still binding;
4. residuals, unknowns, and non-claims;
5. rollback state; and
6. the next smallest evidence-supported intervention.

Always distinguish `implemented`, `tested`, `observed`, `supported under assumptions`,
and `unknown`.

## Source maintenance

The bundled indexes are a pinned release snapshot and work offline. Do not silently
replace them with live data during a task.

Check for drift without writing:

```bash
python scripts/refresh_sources.py --check
```

Use `--write` only when explicitly maintaining the skill. Review every record marked
`needs_review`, update the affected synthesis from the public source, rerun all
validation, and release a new skill version. Never use authenticated private-repository
list endpoints as source input.

## Required non-claims

Carry these statements into any phase or growth report:

- The ASI-proxy quantity is protocol-relative and model-dependent.
- A candidate regime is not ASI attainment.
- Repository quality or adoption is not a measured causal effect.
- Synthetic priors and simulation bands are not world forecasts.
- Verification establishes only what the declared evidence and procedure support.
- Unmodeled physical, social, economic, and institutional constraints remain possible.
