# Stage 12 structure probe: result, and why no blind-fix amendment is needed

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-12-04 by AI agents working in MV2's name,
after job thrasher-probe12-v1 returned (Blade, 2026-12-04 18:02-18:10 UTC, unit tests passed,
PROBE-STATUS "OK probe12 rows=112466 cath_files=97") and **before** any California thrasher phrase
sequence was loaded or any sequential statistic was computed. No human expert has checked it.
Text CC BY 4.0.

The probe computed structure only (results/stage12-probe/probe12.json, cath_units.csv). Against
the binding data rules of [REGISTRATION-STAGE12-THRASHER.md](REGISTRATION-STAGE12-THRASHER.md):

| rule or gate | probe shows | works as written? |
|---|---|---|
| deposit files | all five files match their figshare sizes (sha256 logged) | yes |
| file matching to birdDB.csv | 97 of 97 CATH files matched; 97 with a key code | yes |
| contiguous rows per file | 0 of 97 CATH files split | yes |
| one item (tier) per file | 7 files with 1 item, 89 with 2, 1 with 3; no interleaving | yes (rule picks the item with most label_ok tokens) |
| one key code | Cath_2012SMM: 90 files, 13,848 rows, 17 subject names; CATH_2009: 7 files, 2,881 rows, 1 bird | yes (2012SMM dominates; the 2009 files are dropped by the rule) |
| label_ok share >= 80% | 2012SMM: 13,003 of 13,848 rows label_ok (93.9%) | yes |
| >= 6 birds, >= 5,000 phrases | 17 subject names and 13,848 rows before the 3-track / 300-phrase minimums | expected to pass; the loader gate decides |

What we wrote before the probe ran ("CATH rows in one dominant key code; files contiguous; one or
two tiers per file; tens of phrase types per bird; several files with more than 100 phrases") held,
except that the repertoire is larger than we guessed: 759 distinct label_ok labels under the 2012
key (per-bird counts are not in the probe). A large repertoire makes the MI estimate noisier; the
registered shuffle baseline and surrogates carry the same noise.

No rule needs a blind fix, so no amendment is filed. Job thrasher-s12-real-v1 runs the registered
code unchanged (it fetches stage12/ from main, the gate checks the public copies and pins stage 5B
at a404fca and the probe at 6d09a2b).

Note for the grade: the stage-12 self-check already shows T12d is not calibrated for theme songs
(12 of 12 false EXCEEDS on S5, READING-SELFCHECK-S5-S4.md), and stage 5B's S1 adds 3 of 12 (see
READING-STAGE5B.md). So the only clean outcomes left for the real thrasher are
NO_COMPOSITE_SIGNAL or FINITE_STATE_SUFFICES (k-gram or regime); an EXCEEDS from T12d grades as
UNRESOLVED_UNCALIBRATED by the registered rule.
