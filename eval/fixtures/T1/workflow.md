# SYNTHETIC benchmark context

Panel A: Input features → Normalize features → Weight features → Score held-out predictions.
The same held-out split is used for all methods within each dataset. This panel is conceptual, not a numerical display.

`benchmark.tsv`: one held-out AUROC per method and dataset. `NA` means not measured. Do not impute it.
`ablation.tsv`: held-out AUROC on the same datasets/splits; each named ablation removes one component of Lumen.
Each file holds one value per dataset and series, not repeated runs. No statistical tests were supplied.
