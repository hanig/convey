# SYNTHETIC pooled CRISPRi screening workflow

This is a conceptual figure brief, not experimental instructions. The screen is hypothetical.

| Node | Display label | Detail |
|---|---|---|
| library | Library design | 1,200 sgRNAs; 3 guides/gene |
| pool | Pooled CRISPRi screen | 2 biological replicates per condition |
| groups | Condition groups | 4 conditions: Reference, A, B, C |
| profiles | Condition profiles | Compare guide-level signals across conditions |

Specified workflow edges (direction matters):

- `library → pool`
- `pool → groups`
- `groups → profiles`

One hypothesized feedback edge, `profiles → library`: condition profiles *might* inform which targets to prioritize in a future library design. Label it “Hypothesized feedback”; distinguish it visually from forward workflow steps and don't imply it was demonstrated.
