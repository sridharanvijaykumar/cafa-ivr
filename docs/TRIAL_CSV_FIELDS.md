# Trial CSV fields

Start with [the manifest](../examples/manifest_schema_example.csv) when you plan a run.
After you run each case through both the text and audio paths, write one row per
paired trial, as in [the demo results](../examples/demo_results.csv). Give the
results file to `cafa-ivr score`. The scorer reads a UTF-8 CSV with a header and
doesn't open audio files.

The labels below follow [section 5 of the specification](CAFA-IVR_SPEC_v1.0.md#5-required-trial-record).
The [Python scorer](../src/cafa_ivr/core.py) accepts partial rows, so a successful
run alone doesn't tell you whether a record is complete.

## Identifying a trial

### `test_id`

**Required, string.** Keep the same ID for the same semantic case across
conditions. Use it to trace a result back to the manifest. The scorer processes
every row, including rows with repeated IDs.

### `condition`

**Required, string.** Describe the audio setting, for example `clean` or
`telephony_8khz`. This is the default grouping column in `summary.csv`.
A missing column groups rows under `UNSPECIFIED`. An empty cell gives a blank
group label. Use `--group-by` to group by another column.

### `audio_path`

**Optional for scoring, path string.** The example manifest uses
`audio/<test_id>.wav` as a placeholder. Replace it with the recording's path
if your adapter reads from disk. The scorer doesn't expand or check the path.

### `evidence_type`

**Optional for scoring, string.** Record where the result came from. The demo
uses `illustrative_demo_not_empirical`. Keep illustrative rows separate from
measured runs. The scorer includes both if they appear in the same file.

## Transcripts

### `reference_text`

**Required, string.** The canonical text sent directly to the downstream
system for the control run. Its normalized word count is the denominator for
word error rate (WER). With an empty reference, the scorer returns the number
of hypothesis words, including zero if both sides are empty.

### `asr_transcript`

**Required, string.** The speech recognizer's output for the paired audio.
The scorer lowercases both texts and normalizes punctuation and whitespace
before comparing words. An empty transcript against a nonempty reference
gives WER 1.0. WER alone doesn't decide whether the task passed.

## Task outcomes

For boolean fields, use `1` for a pass and `0` for a failure. The scorer also
accepts `true`, `yes`, `y`, `pass` and `passed` as true, ignoring case and
surrounding whitespace. Other strings parse as false. The audio fallback
below runs **before** this conversion.

### `text_control_pass`

**Required, boolean.** Did the system complete the task when given the
reference text directly? A missing or empty value counts as a failure.
A passing control paired with a failed audio task is the only combination
that counts toward ASR-IFR (`SPEECH_ATTRIBUTABLE`).

### `audio_task_success`

**Required outcome, boolean.** Did the system complete the task through the
audio path? Write the outcome explicitly whenever a correct intent can still
lead to a failed task. The scorer uses the following order.

1. Use `audio_task_success` if present and nonempty. An explicit `0` wins.
2. Otherwise, use `intent_correct` if present and nonempty.
3. Otherwise, compare the normalized expected and predicted intents.

Only a missing value or an empty string triggers a fallback. A space alone
parses as false. If both intent labels are missing, the two empty strings
compare equal and the trial passes. Supply the actual outcome to avoid this.

### `intent_correct`

**Optional, boolean.** A fallback for files that record whether the predicted
intent matched the expected intent. Neither example needs this column. It
can't capture an incorrect amount if the intent itself was right.

### `expected_intent`

**Required for intent-based trials, string.** The intended goal, such as
`make_payment`. For generative or tool-using agents, a deterministic task
check can replace the pair of intent labels. Record its outcome in the pass
fields above.

### `predicted_intent`

**Required for intent-based trials, string.** The goal identified on the
audio path. When the scorer falls back to comparing labels, it normalizes
them as text, so `make_payment` and `Make Payment` match.

## Critical entities and impact

### `expected_entities_json`

**Recommended, JSON object.** The critical values the task should preserve,
such as `{"amount":[500]}`. Use a CSV writer to quote the JSON. In a CSV
file that single cell looks like `"{""amount"":[500]}"`.

An empty cell or `{}` supplies no reference entities. The trial's critical
entity error rate (CEER) and its two counts are then blank in the scored CSV.
If a nonempty group has no reference entities, its CEER is undefined
(`null` in the overall JSON). A missing annotation isn't a perfect score.

### `predicted_entities_json`

**Recommended, JSON object.** Record the values the system actually resolved.
With known reference entities, an empty prediction counts all of them as
missing. Repeated values count separately. Malformed JSON is treated as a
single text value, so validate the JSON before scoring.

In demo row `D003`, both intents are `make_payment`, but the system resolved
5000 instead of 500. The missing 500 and extra 5000 give two errors for one
reference entity (CEER 2.0). The explicit audio result is `0`. Group CEER
divides total errors by total reference entities across the group.

### `risk_tier`

**Recommended, string.** The case's risk category, such as `Low`, `Medium`
or `High`. You can group results by this field. It doesn't set the impact
weight.

### `impact_level`

**Optional, string.** The consequence label used for critical-impact error
rate (CIER). The scorer trims spaces and ignores case.

| Level | Meaning | Weight on failure |
| --- | --- | ---: |
| L0 | Healthy | 0.00 |
| L1 | Benign lexical error | 0.00 |
| L2 | Semantic or entity error | 0.25 |
| L3 | Task or dialogue failure | 0.65 |
| L4 | Critical consequence | 1.00 |

A failed audio task contributes the listed weight regardless of attribution.
A successful task with a recognized level contributes zero and stays in the
denominator. Missing and unknown levels are excluded. If no level is
recognized in a nonempty run, overall CIER is `null`.
