# Frozen SYNTHETIC inputs

Every input is invented. It does not represent a real experiment or manuscript. Each directory supplies the identically named prompt in `eval/tasks/`; S4 uses text prompts only. Give arms the same task file and just its own fixture directory, copied to separate workspaces. Do not give either arm the evaluator rubric, routing key, generator, or the other tasks' inputs.

From the repository root with the project venv active, run `python eval/scripts/generate_fixtures.py --check` to compare expected bytes without modifying this directory. Running without `--check` regenerates the files. Use `--output <dir>` to generate or check an independent copy. After freezing, changes to inputs or prompts should be disclosed; do not revise them in response to A/B results.
