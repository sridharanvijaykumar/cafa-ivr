# CAFA-IVR v1.2.0

CAFA-IVR v1.2.0 adds a CIER delta check to the `compare` release gate and a field-by-field reference for the trial-result CSV. Adopters comparing summaries without impact-level annotations should review the migration note before updating.

## Behaviour changes

- The `compare` release gate now includes a CIER delta check, ordered asr_ifr, ceer, cier, wer. The gate is on by default and fails closed: a summary without `cier` fails with the missing-metric message, exactly as the CEER gate does.
- `--max-cier-delta` defaults to `0.02`. Datasets without impact-level annotations must explicitly disable the gate with `--no-cier-gate`, or add an `impact_level` annotation column.
- No scorer, schema, or impact-weight changes.

## Additions

- `docs/TRIAL_CSV_FIELDS.md` documents every trial-result CSV field for adapter authors, including required/optional status, the `intent_correct` fallback order, and null CEER/CIER handling. Contributed by @AAmberz (PR #12), linked from the README integration contract and CONTRIBUTING.
- The CIER delta gate was contributed by @attilayener (PR #11, closing issue #4).

## Compatibility and migration

- Pipelines that compare summaries without impact-level annotations will now fail closed; pass `--no-cier-gate` to restore the v1.1.0 gate set exactly.
- Package APIs remain within the v1 specification series.

## Verification

- The complete 22-test standard-library suite passes in CI.
- The included 360-trial Conformer-CTC scoring reproduction remains exact: 360 trials, 142 speech-attributable failures, 0.648429 mean WER, 0.411111 intent/task accuracy, 0.800000 text-control accuracy, and 0.394444 ASR-IFR.
- `RELEASE_MANIFEST.sha256` is regenerated from and verified against the v1.2.0 release tree.

## License

Apache-2.0 for the reference implementation. External datasets and audio retain their source licenses.
