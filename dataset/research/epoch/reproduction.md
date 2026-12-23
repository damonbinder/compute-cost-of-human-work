# Replaying published Epoch accounting

The check below reads the native header and per-sample summaries extracted from each run's public `.eval` log, plus the recovery and imputation totals set out in [the usage audit](epoch-native-usage-audit.md).

## Native arithmetic replay

`check_legacy_accounting.py` is a Python-standard-library, read-only check of the native-log rows in [simpleqa.md](simpleqa.md), [epoch-expansion-logged.md](epoch-expansion-logged.md), [swebench.md](swebench.md) and [epoch-expansion-glm-kimi.md](epoch-expansion-glm-kimi.md). It sums original native summary counters, applies the recovery/imputation totals, divides by original completed counts, multiplies by the shared coefficients, and checks agreement with points.csv. It does not repeat human research, tokenizer reconstruction or error classification.

Provide explicit paths:

```sh
python3 research/epoch/check_legacy_accounting.py --sources SOURCE_DIR --points points.csv --models models.csv --output NEW_RESULT.json
```

Output must be new and outside the source directory. Inputs are never written, and no network access is used.
