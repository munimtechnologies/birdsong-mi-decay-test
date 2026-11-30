# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""mi-decay-null: calibrate the mutual-information-decay "hierarchy" verdict (Sainburg et al. 2019)
against finite-memory surrogates fitted to each individual's own sequences."""
from .calibration import calibrate, headline, p_value, summary_text  # noqa: F401
from .estimator import digamma, encode, entropy_counts, mi_at, mi_curve, sig_curve  # noqa: F401
from .fit import fit_curve, nelder_mead  # noqa: F401
from .surrogates import KGramModel, surrogate_corpus  # noqa: F401

__version__ = "0.1.0"
