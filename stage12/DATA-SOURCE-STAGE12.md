# Stage 12 (California thrasher): data source and structure probe

Dated 2026-12-02 (UTC). MV2, Munim, Inc. Made with AI agents working in MV2's name; no human expert
has checked it. Licence: Apache-2.0 (code), CC BY 4.0 (text).

## Why this species

Sainburg et al. (2019, Nature Communications 10:3636) report a composite
(exponential plus power-law) mutual-information decay in four songbirds: European starling,
Bengalese finch, Cassin's vireo and California thrasher. This repository has tested the first
three against finite-state copies of the same birds (stages 4, 5, 5B and 7). The thrasher is the
only one not yet tested. It is also the sharpest case for the stage-5B "hidden-regime" null:
Cody et al. (2016, Bioacoustics 25:41) report that thrashers sing from 3-4 phrase "themes", of
which only about 15-20 phrases are in play at a time, and that themes switch abruptly. A
regime-switching finite-state process of exactly that kind may produce slow MI decay without any
hierarchy.

## Where the data are now

The thrasher annotations came from UCLA's Bird-DB (Arriaga et al. 2015, Ecological Informatics
27:21), whose host taylor0.biology.ucla.edu no longer resolves (checked 2026-12-02). No Zenodo,
Dryad or figshare mirror of Bird-DB itself was found. Sainburg et al.'s own data deposit
(Zenodo 3775893) does not include it.

A copy of the annotations does exist: Gilman et al. (2025, PLOS Computational Biology,
doi:10.1371/journal.pcbi.1013228, "Does Zipf's law of abbreviation shape birdsong?") downloaded 660
Bird-DB annotations on 2022-04-18 and deposited them under CC BY 4.0 at
https://doi.org/10.48420/24586791.v2 (University of Manchester figshare):

| file | bytes | content (as far as checked without running code) |
|---|---|---|
| birdDB_all_notes.R | 734,936 | R save() workspace: one row per annotated phrase (note, duration, item, species, file) |
| birdDB.csv | 117,265 | Bird-DB track metadata: TrackName, SubjectName, Species_short_name, Textgrid_file, ... |
| list_of_key_codes.csv | 53,022 | which labelling system (key code) each TextGrid uses |
| CodefromGilmanetal2025.R | 15,977 | their analysis script |

birdDB.csv lists at least 90 California thrasher (CATH) tracks (reading the deposit on
2026-12-02), recorded in 2012-2013 and attributed to named birds (for example CATH-TLR9 on several
tracks). Gilman et al. assumed each file was a different bird; the SubjectName column shows that it
is not, so a stage-12 test must hold out whole birds, not files.

## A known limitation of this copy

Gilman et al.'s scraper parsed each interval's start and end time from the TextGrid but stored only
the duration. Phrase ORDER is therefore not stored explicitly. Their loop appended intervals with
rbind() in the order the TextGrid lists them (Praat writes intervals in time order), and their
cleaning deletes rows without reordering, so the row order within one file should be the sung
order. The probe below checks the parts of that we can check from the data alone: whether each
file's rows form one contiguous block and whether annotation tiers (item) interleave. It cannot
prove the order; any stage-12 result will state this limit.

## The probe (stage12/probe12.py), filed before any sequential statistic was seen

Job thrasher-probe12-v1 downloads the deposit, loads the workspace and writes STRUCTURE ONLY:
objects and columns, rows and files by species, contiguity checks, the CATH label systems, number
of birds, tokens, label repertoire sizes and sequence lengths per file and tier (cath_units.csv).
It computes no transition, n-gram, lag or mutual-information statistic, and its tests check that
no such field appears. The stage-12 test (same composite fit as the original paper, k-gram copies
and the stage-5B hidden-regime copies of the same birds, the self-check worlds, leave-one-bird-out)
will be registered after the probe returns and before any such statistic is computed.

What we expect the probe to show (written before it runs): CATH rows in one dominant key code;
files contiguous; one or two tiers per file; tens of phrase types per bird; several files with
more than 100 phrases. If no key code has enough long sequences for lags up to 100, stage 12 will
be registered over the lag range the data support and will say so.
