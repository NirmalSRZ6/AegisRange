# How a case moves through AegisRange

[System overview](../../README.md#follow-a-case) · [Data model](DATABASE.md)

## Tool authorization

Model proposal → Scope and policy checks → Approval when required → Simulated operation

<details>
<summary>Detailed Mermaid diagram</summary>

```mermaid
flowchart TD
  A[Model proposal] --> B{Known operation and valid scope?}
  B -->|No| X[Reject]
  B -->|Yes| C[Local checks and any required policy preview]
  C -->|Denied or required service unavailable| X
  C -->|Approval required| D[Operator review]
  D -->|Reject| X
  D -->|Approve| E[Validate before execution]
  C -->|Allowed| E
  E --> F[Simulated operation only]
```

</details>

See [gateway](AGENT.md) and [policy mapping](PROTECTION.md). An approved draft remains inside the simulation.

## Event lifecycle

Observation → Detection → Committed records → SOC timeline

<details>
<summary>Detailed Mermaid diagram</summary>

```mermaid
flowchart LR
  A[Operation and decision] --> B[Structured observations]
  B --> C[Detection]
  C --> D[Findings and alerts]
  B --> E[(Committed records)]
  D --> E
  E --> F[SOC stream and timeline]
  F --> G[Incident review]
```

</details>

The [SOC](../development/PHASE6.md) reads committed observations. Windows records remain separate.

## ML evaluation

Seeded splits → Normal training → Validation → Frozen test evaluation

<details>
<summary>Detailed Mermaid diagram</summary>

```mermaid
flowchart LR
  A[Seeded sessions] --> B[Disjoint splits]
  B --> C[Normal training]
  C --> D[Candidate forests]
  B --> V[Validation]
  V --> E[Select threshold and model]
  D --> E
  E --> F[Freeze]
  F --> G[Score test observations]
  B --> G
  G --> H[Metrics]
  T[Test labels] --> H
```

</details>

[Split checks](../research/DETECTION.md) limit duplication. Compare behaviour and policy-aware features separately.

## Benchmark execution

Scenario and profile → Prerequisite check → Trial → Comparable outcomes

<details>
<summary>Detailed Mermaid diagram</summary>

```mermaid
flowchart LR
  A[Scenario and profile] --> B[Prerequisite check]
  B -->|Ready| C[Trial]
  B -->|Missing| D[Unavailable]
  C --> E[Record outcomes]
  E --> F[Check comparability]
  F --> G[Report eligible denominators]
```

</details>

The [protocol](../development/PHASE8.md) distinguishes incomplete trials, prevention and legitimate task completion.

## Forensic investigation

Case capture → Item and collection digests → Verification → Passive review

<details>
<summary>Detailed Mermaid diagram</summary>

```mermaid
flowchart LR
  A[Historical incident] --> B[Capture evidence]
  B --> C[Item and collection digests]
  C --> D{Verify}
  D -->|Mismatch| E[Stop review]
  D -->|Match| F[Passive replay]
  D -->|Match| G[Bounded evidence projection]
  G --> H[Optional local investigator]
```

</details>

[Digest checks](../development/PHASE9.md) depend on a trustworthy baseline. Replay never repeats a tool action.

## Distribution boundary

Reviewed extract → Static package → Browser playback. All private services stay local.

<details>
<summary>Detailed Mermaid diagram</summary>

```mermaid
flowchart TD
  subgraph Workstation
    L[Local client] --> R[Research API]
    R --> P[(Private study records)]
    R --> O[Optional native integrations]
  end
  subgraph Viewer
    J[Reviewed synthetic JSON] --> B[Static package]
    U[Viewer code and styles] --> B
    B --> V[Browser replay and checks]
  end
```

</details>

The [viewer](../development/PUBLIC_DEMO.md) has no route to the workstation. Only its seven output files belong on a static host.
