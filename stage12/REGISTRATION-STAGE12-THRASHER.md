# REGISTRATION, STAGE 12: California thrasher against finite-state copies of the same birds

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-12-02 by AI agents working in MV2's name,
BEFORE any California thrasher phrase sequence was loaded, and before the structure probe
(thrasher-probe12-v1, see [DATA-SOURCE-STAGE12.md](DATA-SOURCE-STAGE12.md)) had returned. No human
expert has reviewed it. Code Apache-2.0; text CC BY 4.0.

What we had seen when writing it: the deposit's file list and sizes, and the CATH rows of the
track metadata table birdDB.csv (track names, subject names, TextGrid paths). That table holds 97
CATH tracks: 90 from Santa Monica Mountains sessions (January, February, March and April 2012 and
January 2013; birds CATH-TLR1 to CATH-TLR14, CATH-CCCAI, CATH-CCCAJ and "CATH-TLR5 in 2013") and 7
from one bird (CATH-CP1) in March 2009. We have not seen any phrase label, label count, sequence
length or sequential statistic of any thrasher.

## The question

Sainburg et al. (2019, Nature Communications 10:3636) fitted exponential, power-law and composite
(exponential plus power-law) models to the mutual information (MI) between song elements d apart,
and read a composite best fit as evidence of hierarchical organisation, in four songbirds. This
repository has tested three of them against finite-state copies of the same birds: Bengalese finch
(stage 4: the copies reproduce the verdict), Cassin's vireo (stage 5: beats k-gram copies but the
test was not calibrated; stage 5B, a hidden-regime null, pending) and European starling (stage 7,
pending). **The California thrasher is the fourth.** It is also where a finite-state explanation is
most concrete: Cody et al. (2016, Bioacoustics 25:41) found that only about 15-20 phrase types are
"in play" at a time, grouped into themes within which transitions are much more common than
between them; new themes arise abruptly, old ones are abandoned gradually, and most birds switch
among 3-4 themes over several songs. A song built that way is finite-state (state: current theme,
fading theme, last phrase) yet has a memory of tens of phrases. If such copies of the same birds
reproduce the thrasher's MI curve, the 2019 hierarchy reading loses its richest case. If they do
not, the thrasher is the first bird in this series with sequential structure beyond fitted
finite-state models at this data size.

## Data and units (binding; thrasher_s12.build_thrasher)

- Source: Gilman et al. 2025 deposit (CC BY 4.0, doi 10.48420/24586791.v2): birdDB_all_notes.R,
  birdDB.csv, list_of_key_codes.csv; loaded with the registered probe helpers (probe12.py at
  commit 6d09a2b). Rows with species CATH, in the deposit's row order.
- Files are matched to birdDB.csv and list_of_key_codes.csv by TextGrid base name (no folder, no
  extension, lower case).
- **Tier:** per file, the annotation tier (item) with the most label_ok tokens (Gilman et al.'s rule:
  after removing the first space, 2-3 lower-case letters); ties to the smallest item.
- **Label system:** the one key code with the most label_ok CATH tokens; files with other key codes
  are left out (labels are only comparable within one system).
- **Tokens:** if at least 80% of the chosen tokens are label_ok, only label_ok tokens are kept
  (first space removed); otherwise every non-empty label (stripped). Symbols are shared across
  birds, as in Sainburg et al. and stage 5.
- **Birds and sessions:** bird = SubjectName with a trailing "in YYYY" removed (so "CATH-TLR5 in
  2013" is CATH-TLR5). Session = year and month of the Bird-DB folder. A bird-session plays the role
  of stage 4's bird-day: its tracks are joined in track-number order (the number after TRK, TRKa,
  TRKb or CATH in the file name; ties by name) into one sequence for the MI curve.
- Birds with fewer than 3 tracks or 300 phrases are left out.
- **Loader gate (stop, no analysis):** any CATH file whose rows are not one contiguous block
  (ORDER); no key code; less than 80% of tokens matched to a subject and session; fewer than 6 birds;
  fewer than 5,000 phrases.

## Tests (binding)

All curve, fit and grading code is the registered stage-4 code (bf_stage4.py and mi_decay.py at the
blobs pinned by get_deps.py): distances 1-100, shuffled baseline, AICc, firing rule "composite best
with relative probability above 0.999", gap = AICc(exponential) - AICc(composite).

- **T12a:** the verdict on the real pooled curve (first random draw of seed 20261124).
- **T12b:** 100 permutations of track order within each bird-session; p_upper of the real gap.
- **T12c:** per-bird k-gram copies (k 1-8 by 5-fold held-out likelihood, Witten-Bell, END),
  100 surrogate datasets, every track drawn independently, graded by bf_stage4.grade_null.
- **T12d:** per-bird hidden-regime x k-gram copies, exactly the stage-5B model and fitting
  (vireo_s5b.py at commit a404fca; H in {0, 2, 4, 8, 16} by held-out likelihood), 100 surrogate
  datasets, graded by grade_null against its own recomputed real curve.
- **LOBO (descriptive):** T12a with each bird left out in turn.

## Self-check (binding)

- **S5, new here: theme worlds** (thrasher_s12.ThemeThrasher), 12 worlds, generator
  [20261124, 12, 5, world], 40 surrogates per null. Each bird: 60 phrase types out of 200; 6 themes,
  each a sparse first-order chain (0.7/0.2/0.1 on three next types) over 15-20 of the bird's types,
  so themes overlap; before each phrase the theme switches with probability r (1/25 in worlds 0-3,
  1/50 in 4-7, 1/100 in 8-11) and the new theme starts at once; for 20 phrases the old theme still
  supplies a phrase with probability 0.5 x 0.8^j. Tracks end with probability 0.005 per phrase and
  start in a random theme. Design 16 birds x 2 sessions x 3 tracks (about the CATH track count).
- **S0 and S1** for T12d are stage 5B's own self-check results (same null code, same worlds); they
  are not rerun.
- **T12d is calibrated** if it says EXCEEDS in at most 12.5% of the worlds of each of 5B-S0, 5B-S1
  and S5 (at most 1 of 12). S4 power is stage 5B's.

## Final grade (thrasher_s12.grade12)

1. NO_COMPOSITE_SIGNAL if T12a does not fire (the 2019 verdict does not reproduce on this copy).
2. FINITE_STATE_SUFFICES_KGRAM if T12c says FINITE_STATE_SUFFICES.
3. FINITE_STATE_SUFFICES_REGIME if T12d says FINITE_STATE_SUFFICES.
4. If T12d says EXCEEDS: UNRESOLVED_UNCALIBRATED if not calibrated; else
   EXCEEDS_REGIME_FINITE_STATE_CROSS_TRACK_ORDER if T12b p_upper <= 0.05, otherwise
   EXCEEDS_REGIME_FINITE_STATE_WITHIN_TRACK.
5. Otherwise UNRESOLVED; UNRESOLVED_MISSING_OUTPUT when an output needed for the grade is missing.

## Predictions (priors, graded with the Brier score)

| id | prediction | prior |
|---|---|---|
| P1 | T12a fires (the composite verdict reproduces on this copy) | 0.75 |
| P2 | T12c says EXCEEDS (thrasher beats its k-gram copies) | 0.60 |
| P3 | T12d says FINITE_STATE_SUFFICES | 0.35 |
| P4 | T12d says EXCEEDS | 0.35 |
| P5 | T12d is calibrated (5B-S0, 5B-S1 and S5) | 0.45 |
| P6 | the k-gram null (T12c) says EXCEEDS on at least 3 of the 12 S5 theme worlds | 0.65 |
| P7 | H of at least 2 is chosen for at least half of the thrasher birds | 0.70 |
| P8 | T12b p_upper <= 0.05 (track order carries information) | 0.30 |
| P9 | T12a still fires with every single bird left out | 0.60 |
| P10 | final grade FINITE_STATE_SUFFICES (either kind) | 0.35 |

## Jobs and order

1. **thrasher-s12-s5-v1** (filed with this registration; synthetic only, no thrasher data): gate,
   stage-12 and stage-5B unit tests, then the S5 self-check. Output selfcheck12_S5.json, written after
   every world.
2. **thrasher-s12-real-v1** (filed only after the probe has returned and the stage-5B unit tests have
   passed in a finished job): gate, unit tests, `python thrasher_s12.py real`. Outputs
   load_report12.json and stage12_results.json, written after each test. If the probe shows that a
   rule above cannot work as written (for example the deposit has no tier column, or file names do
   not match birdDB.csv), the fix goes into a dated amendment, filed before job 2 runs and still
   before any thrasher sequence is loaded.
3. Grade: `python thrasher_s12.py grade --in-dir DIR` with stage12_results.json, selfcheck12_S5.json
   and stage 5B's selfcheck5b_S0.json and selfcheck5b_S1.json in DIR.

## Known limits

- The phrase order inside a file is the deposit's row order. Gilman et al. parsed TextGrid intervals
  in file order and stored durations, not start times; the loader gate stops if a file's rows are not
  one block, but the order itself cannot be proved from the deposit.
- Track-number order within a session is assumed to be recording order.
- Five of the six sessions come from one site and one research group (Cody, Taylor and colleagues).
- H at most 16 and k at most 8 bound the null; an EXCEEDS would mean "beyond these finite-state
  models at this data size", not "beyond all finite-state models".
- The S5 parameters come from one published description (Cody et al. 2016), not from a fit.

## Prior work (searched 2026-12-02)

Searches for California thrasher mutual information, long-range dependence, finite-state or hidden
Markov models of thrasher song, and re-analyses of Sainburg et al. (2019) found no published test of
the thrasher's MI-decay verdict against fitted finite-state copies. Closest: Sainburg et al. 2019
(the verdict itself); Cody et al. 2016 (themes and small-world phrase networks); Taylor et al. 2017
(Bioacoustics 26:259, playback: territorial males respond more to songs in natural order); Sasahara
et al. 2012 (PLoS ONE 7:e44436, network analysis of thrasher song); Sainburg et al. 2020 (PLoS
Comput Biol 16:e1008228, latent-space clustering of the same Bird-DB thrasher phrases, no
finite-state test); Gilman et al. 2025 (the data deposit,
used for Zipf's law of abbreviation); Nakaishi et al. 2026 (power-law MI decay without hierarchy in
language).
