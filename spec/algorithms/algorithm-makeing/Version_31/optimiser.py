"""
Cocktail Formulation Optimiser — Version 17.2 (Patched).

Fixes applied over Version 17.1:
  5. Hard Zero-ABV / Mocktail Candidate Filter (`find_best_additions` & `find_best_additions_lookahead`):
     - When `preference["alcoholic_strength"] <= MOCKTAIL_ABV_EPS` (i.e., 0% ABV target)
       and `enforce_zero_abv=True`, candidates with `alcoholic_strength > MOCKTAIL_ABV_EPS`
       are hard-excluded before scoring across both 1-step search and 2-step lookahead,
       preventing alcoholic liqueurs/wines from leaking into mocktail recommendations while
       preserving exact `0.00000000` parity with `evaluate_drink()` and leaving all
       `target_abv > 0` queries completely unchanged.

Fixes applied over Version 17:
  1. Lookahead Trajectory & Pour Consistency (`find_best_additions_lookahead`):
     - Evaluates each candidate step-1 pour (`opt_ml` and `median_amount_ml`) using its own
       exact step-1 score and step-2 continuation, selects the pour maximizing the combined
       lookahead objective, and updates `optimal_amount_ml` along with all step-1 metrics
       (`score`, `compatibility`, `compat_utility`, `oversize_factor`, `resulting_strength`).
  2. Negative-Utility Sign-Flip Fix (`evaluate_drink` & `find_best_additions`):
     - Applies pour realism `R_D` only to non-negative utility:
       `U = R_D * (gate * S_align + max(0, compat_util)) + min(0, compat_util)`
       so severely clashing ingredients (`compat_util < 0`) are never rewarded for picking
       unrealistic pours to shrink `R_D`.
  3. Smooth Highball Mixer Taper (`effective_pour_band`):
     - Replaces the abrupt binary cutoff at `n_total = 4 -> 5` with a smooth linear taper
       (`MIXER_HIGHBALL_TAPER_STEP = 0.50`: full expansion for `n <= 4`, `0.50` at `n = 5`,
       `0.0` for `n >= 6`), preventing a 2-4 ml garnish from triggering a sudden retroactive
       oversize penalty on existing highball mixers.
  4. Precomputed Catalog Cache (`CatalogCache` / `prepare_catalog`):
     - Extracts static ingredient arrays and compatibility row statistics once and reuses
       them across `find_best_additions()` and `find_best_additions_lookahead()`, cutting
       per-query latency while preserving exact numerical parity (`0.00000000`).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import numpy as np
import pandas as pd

# ==============================================================================
# CONFIGURATION — EDIT THESE VALUES
# ==============================================================================

INGREDIENTS_FILE = "ingredients.csv"
COMPATIBILITY_FILE = "compatibility_matrix.csv"

# User preference profile P = (sigma_P, tau_P)
#   alcoholic_strength: float in [0.0, 1.0] (e.g., 0.20 = 20% ABV)
#   flavor dimensions:  integers in {0, 1, ..., 10}
PREFERENCE = {
    "alcoholic_strength": 0.15,
    "sweetness": 3,
    "sourness": 7,
    "spiciness": 1,
    "bitterness": 2,
    "fruitiness": 2,
    "herbalness": 6,
    "smokiness": 0,
    "fizziness": 1,
}

# Current base drink D = (S_D, q_D)
CURRENT_INGREDIENTS = {
    "Gin": 60,
    "Lime Juice": 40,
    "Tonic Water": 60,
}

TOP_N = 20

# ==============================================================================
# MODEL CONSTANTS
# ==============================================================================

FLAVOR_COLS = [
    "sweetness",
    "sourness",
    "spiciness",
    "bitterness",
    "fruitiness",
    "herbalness",
    "smokiness",
    "fizziness",
]

REQUIRED_COLS = [
    "name",
    "alcoholic_strength",
    *FLAVOR_COLS,
    "intensity",
    "liquid",
    "median_amount_ml",
]

OPTIONAL_POUR_COLS = ["q25_ml", "q75_ml"]

ALPHA = 3.0                   # Upper-bound multiplier: q_max(s*) = max(1, floor(3 * q_bar))
MIN_AMOUNT_ML = 1             # Absolute minimum candidate pour (ml)
MIN_RATIO = 0.25              # Relative minimum candidate pour: 0.25 * q_bar
MOCKTAIL_ABV_EPS = 1e-9       # Strict 0% ABV threshold for hard mocktail candidate filtering

# Bounded, scaled alignment (guarantees phi_str, phi_flavors in (0, 100])
ABV_SCALE = 0.30              # 30% ABV error -> 50% strength sub-score
ABV_WEIGHT = 2.35             # Strength alignment weight (protects neutral base spirits)
FLAVOR_SCALE = 5.0            # 5-pt flavor error -> 50% flavor sub-score
FLAVOR_SALIENCE = 1.05        # Target-salience boost for actively requested flavor axes
FLAVOR_SALIENCE_POWER = 1.90  # Convex emphasis on strongly requested axes (7-10)

# Median-anchored sublinear + calibrated palate-weighted flavor blending
FLAVOR_MEDIAN_EXP = 0.35      # Balances small-pour citrus vs full-pour mixer volume gap
FLAVOR_MEDIAN_FLOOR_ML = 8.0  # Floor median anchor so high-intensity micro-pours register perceptually
FLAVOR_RATIO_EXP = 0.75       # Diminishing perceptual returns per ml
PALATE_BOOST = {
    "sweetness": 0.00,
    "sourness": 0.25,
    "spiciness": 1.05,
    "bitterness": 0.14,
    "fruitiness": 0.00,
    "herbalness": 0.10,
    "smokiness": 0.32,
    "fizziness": 0.00,
}
PALATE_BOOST_VEC = np.array([PALATE_BOOST[k] for k in FLAVOR_COLS], dtype=float)

# Empirical IQR deadzone [q25_ml, q75_ml] + context-aware pour realism constants
DEFAULT_DEADZONE_LOW = 0.50
DEFAULT_DEADZONE_HIGH = 1.65
INNER_BETA = 0.015            # Standard centering tie-breaker inside [q_low, q_high]
INNER_BETA_SPLIT = 0.004      # Gentle centering for split-base spirits (avoids penalizing 15-60 ml bases)
UNDERSIZE_BETA = 0.050        # Penalty below q_low
OVERSIZE_BETA = 0.300         # Strict penalty above q_high for potent modifiers & spirits
OVERSIZE_POWER = 2.2          # Super-quadratic log-ratio growth above q_high
CEILING_ONSET = 0.82          # Start smooth ceiling brake above 0.82 * ALPHA * q_bar (2.46 * q_bar)
CEILING_BETA = 0.90           # Repels pours from slamming q_max without pulling IQR pours

# Context-aware pour-band scaling
SPIRIT_ABV_THRESHOLD = 0.30   # 30% ABV threshold for full-pour base spirits
SPIRIT_MIN_MEDIAN_ML = 30.0   # Excludes bitters (2 ml), rinses (5-15 ml), and liqueurs (15-23 ml)
SPLIT_BASE_EXPONENT = -0.55   # Lower-band scaling n_base ** -0.55 for multi-spirit builds
SPLIT_BASE_MED_EXPONENT = -0.35  # Moderate median shift for multi-spirit builds (eff_high stays at q_high)
MIXER_MAX_INTENSITY = 6.0     # Non-alcoholic diluents & juices with intensity <= 6
MIXER_MIN_MEDIAN_ML = 30.0    # Minimum median pour to qualify as a mixer/diluent (excludes lime/lemon/syrups)
MIXER_HIGHBALL_MAX_INGS = 4   # Full highball ceiling when |D| <= 4
MIXER_HIGHBALL_TAPER_STEP = 0.50  # Smooth taper per extra ingredient beyond 4 (0.5 at n=5, 0.0 at n>=6)
MIXER_SPIRIT_MULT = 2.25      # Target highball mixer ceiling = 2.25 * V_spirit
MIXER_HIGHBALL_CAP_ML = 145.0 # Upper cap on dynamic highball ceiling
MIXER_QMAX_FRAC = 0.85        # Keep eff_q75 <= 0.85 * q_max so ceiling brake remains active
INNER_BETA_MIXER = 0.004      # Gentle centering around q_bar for mixers/juices
UNDERSIZE_BETA_MIXER = 0.045
OVERSIZE_BETA_MIXER = 0.115   # Smooth oversize slope for diluents & juices

# Asymmetric compatibility + gated rare-synergy + dual-stage clash veto
COMPAT_VOL_EXP = 0.50         # Sublinear pour-fraction credit min(1, (q / q_bar) ** 0.5)
COMPAT_VOL_SAT_RATIO = 0.70   # Fallback saturation anchor (0.70 * q_bar) when q_low is not supplied
COMPAT_TAU = 0.45             # Soft penalty & taper onset
COMPAT_MIN_TAU = 0.32         # Worst-pair soft penalty onset
COMPAT_HARD_VETO_TAU = 0.30   # Multiplicative hard-veto threshold for severe clashes
COMPAT_MIN_MIX = 0.35         # Weight on worst-pair compatibility in c_eff
COMPAT_GATE_POWER = 2.0       # Quadratic hard-veto steepness below COMPAT_HARD_VETO_TAU
COMPAT_MIN_POWER = 2.0        # Quadratic worst-pair veto steepness below COMPAT_HARD_VETO_TAU
COMPAT_SOFT_TAPER_POWER = 1.60  # Convex multiplicative taper on [COMPAT_HARD_VETO_TAU, COMPAT_TAU]

COMPAT_POS_TAU = 0.50         # Positive match reward onset (differentiates strong classics)
COMPAT_POS_POWER = 1.40       # Mildly convex positive match ramp
COMPAT_POS_WEIGHT = 212.0     # Positive compatibility weight (balanced to alignment & sensitivity)
COMPAT_WEIGHT = COMPAT_POS_WEIGHT  # Backwards-compatible alias for test suites
COMPAT_HUB_DISCOUNT = 0.18    # Mildly discounts excess hubness (row_mean > global_mean) in pos_reward

COMPAT_RARE_TAU = 0.55        # Minimum c_eff to qualify for rare-synergy bonus
COMPAT_RARE_LIFT_MIN = 0.11   # Required lift above ingredient's own row mean
COMPAT_RARE_NICHE_OFFSET = 0.00  # Strictly require row_mean < global_mean
COMPAT_RARE_WEIGHT = 450.0    # Calibrated rare-synergy scale (prevents hub/substitute inflation)
COMPAT_RARE_CAP = 4.5         # Smooth ceiling on per-ingredient rare-synergy bonus

COMPAT_NEG_MAX = 42.0         # Bounded tanh penalty cap for weak c_eff < COMPAT_TAU
COMPAT_NEG_SCALE = 0.065
COMPAT_PAIR_MAX = 45.0        # Bounded tanh penalty cap for clashing worst pair c_min < COMPAT_MIN_TAU
COMPAT_PAIR_SCALE = 0.07

SINGLE_ING_COMPAT = 0.50      # Neutral compatibility prior for 1-ingredient drinks


# ==============================================================================
# CATALOG CACHE & DATA LOADING
# ==============================================================================

@dataclass(frozen=True)
class CatalogCache:
    """Pre-extracted numpy arrays and compatibility stats for fast repeated queries."""
    names: list[str]
    name_to_idx: dict[str, int]
    sigma: np.ndarray
    flavors: np.ndarray
    intensity: np.ndarray
    liquid: np.ndarray
    median_ml: np.ndarray
    q25_ml: np.ndarray
    q75_ml: np.ndarray
    palate_mult: np.ndarray
    is_spirit: np.ndarray
    compat_matrix: np.ndarray
    row_means: np.ndarray
    global_mean: float


def prepare_catalog(ing_df: pd.DataFrame, compat_df: pd.DataFrame) -> CatalogCache:
    """Build a precomputed CatalogCache from ingredient and compatibility DataFrames."""
    names = ing_df.index.tolist()
    name_to_idx = {name: i for i, name in enumerate(names)}
    sigma = ing_df["alcoholic_strength"].to_numpy(dtype=float)
    flavors = ing_df[FLAVOR_COLS].to_numpy(dtype=float)
    intensity = ing_df["intensity"].to_numpy(dtype=float)
    liquid = ing_df["liquid"].to_numpy(dtype=float)
    median_ml = np.maximum(ing_df["median_amount_ml"].to_numpy(dtype=float), 1e-6)
    q25_ml = (
        ing_df["q25_ml"].to_numpy(dtype=float)
        if "q25_ml" in ing_df.columns
        else np.maximum(1.0, median_ml * DEFAULT_DEADZONE_LOW)
    )
    q75_ml = (
        ing_df["q75_ml"].to_numpy(dtype=float)
        if "q75_ml" in ing_df.columns
        else np.maximum(median_ml, median_ml * DEFAULT_DEADZONE_HIGH)
    )
    palate_mult = 1.0 + PALATE_BOOST_VEC[None, :] * (flavors / 10.0)
    is_spirit = (sigma >= SPIRIT_ABV_THRESHOLD) & (median_ml >= SPIRIT_MIN_MEDIAN_ML)

    M = compat_df.to_numpy(dtype=float)
    n = M.shape[0]
    if n <= 1:
        row_means = np.full(n, SINGLE_ING_COMPAT, dtype=float)
        global_mean = SINGLE_ING_COMPAT
    else:
        off_diag_sum = np.sum(M, axis=1) - np.diag(M)
        row_means = off_diag_sum / float(n - 1)
        global_mean = float(np.mean(row_means))

    return CatalogCache(
        names=names,
        name_to_idx=name_to_idx,
        sigma=sigma,
        flavors=flavors,
        intensity=intensity,
        liquid=liquid,
        median_ml=median_ml,
        q25_ml=q25_ml,
        q75_ml=q75_ml,
        palate_mult=palate_mult,
        is_spirit=is_spirit,
        compat_matrix=M,
        row_means=row_means,
        global_mean=global_mean,
    )


def _resolve_file(base_dir: Path, primary: str, fallbacks: list[str]) -> Path:
    """Resolve primary filename in base_dir, falling back to standard names if absent."""
    for name in [primary, *fallbacks]:
        candidate = base_dir / name
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"Could not find '{primary}' (or fallbacks {fallbacks}) in {base_dir}."
    )


def load_data(base_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load ingredient attributes (including optional q25_ml/q75_ml) and compatibility matrix."""
    ing_path = _resolve_file(
        base_dir,
        INGREDIENTS_FILE,
        [
            "ingredients.csv",
            "ingredients_v16.csv",
            "ingredients_v15.csv",
            "ingredients_v14.csv",
            "ingredients_v13.csv",
            "ingredients4.csv",
            "ingredients_3.csv",
        ],
    )
    compat_path = _resolve_file(
        base_dir,
        COMPATIBILITY_FILE,
        [
            "compatibility_matrix.csv",
            "compatibility_matrix_v16.csv",
            "compatibility_matrix_v15.csv",
            "compatibility_matrix_v14.csv",
            "compatibility_matrix_v13.csv",
            "compatibility_matrix_fixed.csv",
        ],
    )

    header_cols = pd.read_csv(ing_path, nrows=0).columns.tolist()
    usecols = [c for c in [*REQUIRED_COLS, *OPTIONAL_POUR_COLS] if c in header_cols]
    ing_df = pd.read_csv(ing_path, usecols=usecols)
    ing_df["name"] = ing_df["name"].astype(str).str.strip()

    if ing_df["liquid"].dtype == object:
        ing_df["liquid"] = (
            ing_df["liquid"].astype(str).str.strip().str.lower().map({"true": 1, "false": 0})
        )
    ing_df["liquid"] = ing_df["liquid"].astype(int)

    med = np.maximum(ing_df["median_amount_ml"].to_numpy(dtype=float), 1.0)
    if "q25_ml" not in ing_df.columns:
        ing_df["q25_ml"] = np.maximum(1.0, np.round(med * DEFAULT_DEADZONE_LOW, 1))
    if "q75_ml" not in ing_df.columns:
        ing_df["q75_ml"] = np.maximum(med, np.round(med * DEFAULT_DEADZONE_HIGH, 1))

    ing_df = ing_df.set_index("name")

    compat_df = pd.read_csv(compat_path, index_col=0)
    compat_df.index = compat_df.index.astype(str).str.strip()
    compat_df.columns = compat_df.columns.astype(str).str.strip()
    compat_df = compat_df.loc[ing_df.index, ing_df.index]

    return ing_df, compat_df


def validate_inputs(
    current_ingredients: dict[str, int],
    preference: dict,
    ing_df: pd.DataFrame,
) -> dict[str, int]:
    """Validate preference values and current ingredient names/amounts."""
    strength = float(preference["alcoholic_strength"])
    if not (0.0 <= strength <= 1.0):
        raise ValueError(f"Preference alcoholic_strength must be in [0, 1], got {strength}.")

    for flavor in FLAVOR_COLS:
        val = preference[flavor]
        if not (0 <= val <= 10):
            raise ValueError(f"Preference '{flavor}' must be in [0, 10], got {val}.")

    cleaned: dict[str, int] = {}
    for name, amount in current_ingredients.items():
        if name not in ing_df.index:
            matches = [n for n in ing_df.index if name.lower() in n.lower()][:5]
            hint = f" Did you mean one of: {matches}?" if matches else ""
            raise ValueError(f"Ingredient '{name}' not found in ingredients CSV.{hint}")
        if isinstance(amount, bool) or not isinstance(amount, (int, np.integer)) or amount <= 0:
            raise ValueError(f"Amount for '{name}' must be a positive integer (ml), got {amount!r}.")
        cleaned[name] = int(amount)

    return cleaned


# ==============================================================================
# SCORING PRIMITIVES
# ==============================================================================

def is_base_spirit_scalar(abv: float, q_bar: float) -> bool:
    """True only for full-pour base spirits (excludes bitters, rinses, and modifier liqueurs)."""
    return (abv >= SPIRIT_ABV_THRESHOLD) and (q_bar >= SPIRIT_MIN_MEDIAN_ML)


def compat_volume_weight(
    q: np.ndarray | float,
    intensity: np.ndarray | float,
    q_bar: np.ndarray | float,
    q_low: np.ndarray | float | None = None,
) -> np.ndarray | float:
    """Sublinear pour-weighted intensity contribution saturating at q_low (or 0.70 * q_bar)."""
    safe_qbar = np.maximum(q_bar, 1e-6)
    if q_low is None:
        sat_anchor = np.maximum(1e-6, COMPAT_VOL_SAT_RATIO * safe_qbar)
    else:
        sat_anchor = np.maximum(1e-6, np.minimum(q_low, safe_qbar))
    ratio = np.maximum(0.0, q / sat_anchor)
    return np.maximum(intensity, 0.0) * np.minimum(1.0, ratio ** COMPAT_VOL_EXP)


def flavor_weight(
    q: np.ndarray,
    intensity: np.ndarray | float,
    q_bar: np.ndarray | float,
) -> np.ndarray:
    """Median-anchored sublinear perceptual flavor weight with micro-pour anchor floor."""
    safe_qbar = np.maximum(q_bar, 1e-6)
    effective_qbar = np.maximum(safe_qbar, FLAVOR_MEDIAN_FLOOR_ML)
    ratio = np.maximum(q / safe_qbar, 1e-9)
    return (
        np.maximum(intensity, 0.0)
        * (effective_qbar ** FLAVOR_MEDIAN_EXP)
        * (ratio ** FLAVOR_RATIO_EXP)
    )


def blend_flavors(
    flavors: np.ndarray,
    w_flv: np.ndarray,
) -> np.ndarray:
    """
    Palate-weighted per-axis flavor blend.
    Gives calibrated salience to potent small-pour dimensions (spiciness, smokiness,
    sourness, bitterness) without over-amplifying citrus at minimal pours.
    """
    palate_mult = 1.0 + PALATE_BOOST_VEC[None, :] * (flavors / 10.0)
    w_mat = w_flv[:, None] * palate_mult
    W_vec = np.sum(w_mat, axis=0)
    F_vec = np.sum(w_mat * flavors, axis=0)
    return np.where(W_vec > 0.0, F_vec / np.where(W_vec > 0.0, W_vec, 1.0), 0.0)


def pour_realism_factor(
    q: np.ndarray | float,
    q_bar: np.ndarray | float,
    q_low: np.ndarray | float | None = None,
    q_high: np.ndarray | float | None = None,
    inner_beta: float = INNER_BETA,
    undersize_beta: float = UNDERSIZE_BETA,
    oversize_beta: float = OVERSIZE_BETA,
    q_ceil: np.ndarray | float | None = None,
) -> np.ndarray | float:
    """Empirical IQR deadzone [q25_ml, q75_ml] + log-ratio asymmetric pour realism + ceiling brake."""
    safe_qbar = np.maximum(q_bar, 1e-6)
    if q_low is None:
        safe_low = np.maximum(1.0, safe_qbar * DEFAULT_DEADZONE_LOW)
    else:
        safe_low = np.maximum(1e-6, np.minimum(q_low, safe_qbar))
    if q_high is None:
        safe_high = np.maximum(safe_qbar, safe_qbar * DEFAULT_DEADZONE_HIGH)
    else:
        safe_high = np.maximum(safe_qbar, q_high)

    safe_ceil = (
        np.maximum(safe_high, ALPHA * safe_qbar)
        if q_ceil is None
        else np.maximum(safe_high, q_ceil)
    )
    ceil_onset = np.maximum(safe_high, CEILING_ONSET * safe_ceil)

    safe_q = np.maximum(q, 1e-9)
    over = np.maximum(0.0, np.log(safe_q / safe_high))
    under = np.maximum(0.0, np.log(safe_low / safe_q))
    inner = np.log(safe_q / safe_qbar)
    ceil_over = np.maximum(0.0, np.log(safe_q / ceil_onset))
    return np.exp(
        -oversize_beta * (over ** OVERSIZE_POWER)
        - undersize_beta * (under ** 2.0)
        - inner_beta * (inner ** 2.0)
        - CEILING_BETA * (ceil_over ** 2.0)
    )


def effective_pour_band(
    q_bar: float,
    q_low: float,
    q_high: float,
    abv: float,
    intensity: float,
    liquid: float | int,
    n_spirits: int,
    v_spirit: np.ndarray | float,
    n_total: int,
) -> tuple[float, float, np.ndarray | float, float, float, float]:
    """
    Context-aware (eff_q25, eff_med, eff_q75, inner_beta, undersize_beta, oversize_beta)
    computed purely from [q25_ml, median_amount_ml, q75_ml] and full-drink attributes D.
    """
    # 1. Split-base spirit scaling (only full-pour base spirits: abv >= 0.30 & med >= 30 ml)
    if is_base_spirit_scalar(abv, q_bar) and n_spirits >= 2:
        low_scale = float(n_spirits) ** SPLIT_BASE_EXPONENT
        med_scale = float(n_spirits) ** SPLIT_BASE_MED_EXPONENT
        eff_med = max(1.0, q_bar * med_scale)
        eff_low = max(1.0, min(q_low * low_scale, eff_med))
        eff_high = max(eff_med, q_high)
        return eff_low, eff_med, eff_high, INNER_BETA_SPLIT, UNDERSIZE_BETA, OVERSIZE_BETA

    # 2. Highball diluent & fruit-juice expansion with smooth taper across n = 4 -> 5 -> 6
    is_mixer = (
        (abv == 0.0)
        and (liquid >= 0.5)
        and (intensity <= MIXER_MAX_INTENSITY)
        and (q_bar >= MIXER_MIN_MEDIAN_ML)
    )
    if is_mixer:
        qmax_cap = MIXER_QMAX_FRAC * ALPHA * q_bar
        if n_total <= MIXER_HIGHBALL_MAX_INGS:
            hb_weight = 1.0
        else:
            hb_weight = max(
                0.0,
                1.0 - MIXER_HIGHBALL_TAPER_STEP * float(n_total - MIXER_HIGHBALL_MAX_INGS),
            )
        if hb_weight > 0.0:
            highball_target = np.minimum(MIXER_HIGHBALL_CAP_ML, MIXER_SPIRIT_MULT * v_spirit)
            highball_target = np.minimum(highball_target, qmax_cap)
            expanded_high = np.maximum(q_high, highball_target)
            blended_high = q_high + hb_weight * (expanded_high - q_high)
            eff_high = np.where(v_spirit > 0.0, blended_high, q_high)
        else:
            eff_high = q_high
        eff_high = np.maximum(q_bar, eff_high)
        return (
            q_low,
            q_bar,
            eff_high,
            INNER_BETA_MIXER,
            UNDERSIZE_BETA_MIXER,
            OVERSIZE_BETA_MIXER,
        )

    # 3. Standard modifiers, citrus, syrups, bitters, garnishes, and single base spirits
    return q_low, q_bar, q_high, INNER_BETA, UNDERSIZE_BETA, OVERSIZE_BETA


def _context_pour_realism(
    q: np.ndarray | float,
    q_bar: float,
    q_low: float,
    q_high: float,
    abv: float,
    intensity: float,
    liquid: float | int,
    n_spirits: int,
    v_spirit: np.ndarray | float,
    n_total: int,
) -> np.ndarray | float:
    """Evaluate pour realism for one ingredient inside full-drink context (n_spirits, v_spirit, n_total)."""
    eff_low, eff_med, eff_high, inner_b, under_b, over_b = effective_pour_band(
        q_bar, q_low, q_high, abv, intensity, liquid, n_spirits, v_spirit, n_total
    )
    raw_q_ceil = ALPHA * max(q_bar, 1e-6)
    return pour_realism_factor(
        q, eff_med, eff_low, eff_high, inner_b, under_b, over_b, q_ceil=raw_q_ceil
    )


def compatibility_gate(
    c_eff: np.ndarray | float,
    c_min: np.ndarray | float | None = None,
) -> np.ndarray | float:
    """
    Dual-stage multiplicative compatibility gate:
      1. Severe-clash hard veto below COMPAT_HARD_VETO_TAU (0.30).
      2. Convex sub-threshold taper on [COMPAT_HARD_VETO_TAU, COMPAT_TAU] so weak pairings
         cannot slip into top recommendations purely via flavor matching, while keeping
         gate == 1.0 whenever c_eff >= 0.45 and c_min >= 0.30.
    """
    safe_ceff = np.maximum(0.0, c_eff)
    hard_eff = np.minimum(1.0, safe_ceff / COMPAT_HARD_VETO_TAU) ** COMPAT_GATE_POWER
    soft_taper = np.minimum(1.0, safe_ceff / COMPAT_TAU) ** COMPAT_SOFT_TAPER_POWER
    gate = hard_eff * soft_taper
    if c_min is not None:
        min_ratio = np.minimum(1.0, np.maximum(0.0, c_min) / COMPAT_HARD_VETO_TAU)
        gate = gate * (min_ratio ** COMPAT_MIN_POWER)
    return gate


def _compat_row_stats(compat_df: pd.DataFrame) -> tuple[np.ndarray, float]:
    """Compute off-diagonal row means (hubness/rarity) and global off-diagonal mean."""
    M = compat_df.to_numpy(dtype=float)
    n = M.shape[0]
    if n <= 1:
        return np.full(n, SINGLE_ING_COMPAT, dtype=float), SINGLE_ING_COMPAT
    off_diag_sum = np.sum(M, axis=1) - np.diag(M)
    row_means = off_diag_sum / float(n - 1)
    global_mean = float(np.mean(row_means))
    return row_means, global_mean


def asymmetric_compat_score(
    c_eff: np.ndarray | float,
    c_min: np.ndarray | float,
    row_mean: np.ndarray | float,
    global_mean: float,
) -> np.ndarray | float:
    """
    Asymmetric per-ingredient compatibility score:
      + R_pos:  convex positive match reward above COMPAT_POS_TAU (0.50) with mild hub discount
      + R_rare: calibrated rare-specificity bonus for niche ingredients with strong lift
      - P_neg:  bounded tanh soft penalty for weak matches (c_eff < 0.45) and clashes (c_min < 0.32)
    """
    hub_excess = np.maximum(0.0, row_mean - global_mean)
    c_pos = c_eff - COMPAT_HUB_DISCOUNT * hub_excess
    pos_reward = COMPAT_POS_WEIGHT * (np.maximum(0.0, c_pos - COMPAT_POS_TAU) ** COMPAT_POS_POWER)

    rare_excess = np.maximum(0.0, c_eff - COMPAT_RARE_TAU)
    lift = np.maximum(0.0, (c_eff - row_mean) - COMPAT_RARE_LIFT_MIN)
    niche = np.maximum(0.0, (global_mean - row_mean) + COMPAT_RARE_NICHE_OFFSET)
    raw_rare = COMPAT_RARE_WEIGHT * rare_excess * lift * niche
    rare_bonus = COMPAT_RARE_CAP * np.tanh(raw_rare / COMPAT_RARE_CAP)

    neg_pen = (
        COMPAT_NEG_MAX * np.tanh(np.maximum(0.0, COMPAT_TAU - c_eff) / COMPAT_NEG_SCALE)
        + COMPAT_PAIR_MAX * np.tanh(np.maximum(0.0, COMPAT_MIN_TAU - c_min) / COMPAT_PAIR_SCALE)
    )
    return pos_reward + rare_bonus - neg_pen


def _flavor_salience_weights(f_P: np.ndarray) -> np.ndarray:
    """Normalized convex dimension weights prioritizing strongly requested flavor axes."""
    f_1d = np.asarray(f_P, dtype=float).ravel()
    raw = 1.0 + FLAVOR_SALIENCE * (np.clip(f_1d / 10.0, 0.0, 1.0) ** FLAVOR_SALIENCE_POWER)
    return raw * (len(raw) / np.sum(raw))


def _alignment_score(
    sigma_P: float,
    f_P: np.ndarray,
    sigma_tilde: np.ndarray | float,
    f_D: np.ndarray,
    salience: np.ndarray | None = None,
) -> np.ndarray | float:
    """Strictly positive, salience-weighted alignment score in (0, 100 * (ABV_WEIGHT + 8)]."""
    abv_err = (sigma_P - sigma_tilde) / ABV_SCALE
    phi_str = 100.0 / (1.0 + abv_err ** 2)

    flavor_err = (f_P - f_D) / FLAVOR_SCALE
    phi_flavors = 100.0 / (1.0 + flavor_err ** 2)
    if salience is None:
        salience = _flavor_salience_weights(f_P)

    if np.ndim(phi_flavors) == 1:
        return ABV_WEIGHT * float(phi_str) + float(np.sum(salience * phi_flavors))
    return ABV_WEIGHT * phi_str + np.sum(salience[None, :] * phi_flavors, axis=1)


def _composite_score(
    R_D: np.ndarray | float,
    gate: np.ndarray | float,
    S_align: np.ndarray | float,
    compat_util: np.ndarray | float,
) -> np.ndarray | float:
    """
    Composite drink utility U(D, P).
    Applies pour realism R_D only to non-negative utility so severe clashes
    (compat_util < 0) are never rewarded for poor pour realism.
    """
    pos_compat = np.maximum(0.0, compat_util)
    neg_compat = np.minimum(0.0, compat_util)
    return R_D * (gate * S_align + pos_compat) + neg_compat


# ==============================================================================
# DRINK EVALUATION & OPTIMIZATION
# ==============================================================================

def evaluate_drink(
    recipe: dict[str, int],
    preference: dict,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    _cache: CatalogCache | None = None,
) -> dict:
    """Compute unified U(D, P) and component metrics for a single drink D."""
    names = list(recipe.keys())
    n = len(names)
    if n == 0:
        return {
            "score": 0.0,
            "compatibility": SINGLE_ING_COMPAT,
            "min_compatibility": SINGLE_ING_COMPAT,
            "effective_compatibility": SINGLE_ING_COMPAT,
            "compat_utility": 0.0,
            "oversize_factor": 1.0,
            "strength": 0.0,
            "volume_ml": 0,
            "flavors": np.zeros(len(FLAVOR_COLS), dtype=float),
        }

    q = np.array([recipe[name] for name in names], dtype=float)
    if _cache is not None:
        ing_idx = np.array([_cache.name_to_idx[name] for name in names], dtype=int)
        sigma = _cache.sigma[ing_idx]
        flavors = _cache.flavors[ing_idx]
        intensity = _cache.intensity[ing_idx]
        liquid = _cache.liquid[ing_idx]
        q_bar = _cache.median_ml[ing_idx]
        q_low = _cache.q25_ml[ing_idx]
        q_high = _cache.q75_ml[ing_idx]
        all_row_means = _cache.row_means
        global_mean = _cache.global_mean
        M_sub = _cache.compat_matrix[np.ix_(ing_idx, ing_idx)]
    else:
        sub = ing_df.loc[names]
        sigma = sub["alcoholic_strength"].to_numpy(dtype=float)
        flavors = sub[FLAVOR_COLS].to_numpy(dtype=float)
        intensity = sub["intensity"].to_numpy(dtype=float)
        liquid = sub["liquid"].to_numpy(dtype=float)
        q_bar = np.maximum(sub["median_amount_ml"].to_numpy(dtype=float), 1e-6)
        q_low = (
            sub["q25_ml"].to_numpy(dtype=float)
            if "q25_ml" in sub.columns
            else np.maximum(1.0, q_bar * DEFAULT_DEADZONE_LOW)
        )
        q_high = (
            sub["q75_ml"].to_numpy(dtype=float)
            if "q75_ml" in sub.columns
            else np.maximum(q_bar, q_bar * DEFAULT_DEADZONE_HIGH)
        )
        all_row_means, global_mean = _compat_row_stats(compat_df)
        ing_idx = compat_df.index.get_indexer(names)
        M_sub = compat_df.loc[names, names].to_numpy(dtype=float)

    w_flv = flavor_weight(q, intensity, q_bar)
    A_D = int(np.sum(q))
    L_D = float(np.sum(q * liquid))

    sigma_tilde = float(np.sum(sigma * q * liquid) / L_D) if L_D > 0 else 0.0
    f_D = blend_flavors(flavors, w_flv)

    # Context-aware pour realism across full drink D (only full-pour spirits count toward n_spirits)
    spirit_mask = (sigma >= SPIRIT_ABV_THRESHOLD) & (q_bar >= SPIRIT_MIN_MEDIAN_ML)
    n_spirits = int(np.sum(spirit_mask))
    v_spirit = float(np.sum(q[spirit_mask]))

    R_D = 1.0
    for i in range(n):
        R_D *= float(
            _context_pour_realism(
                q[i], q_bar[i], q_low[i], q_high[i],
                sigma[i], intensity[i], liquid[i],
                n_spirits, v_spirit, n,
            )
        )

    # Symmetric per-ingredient asymmetric compatibility + dual-stage veto gate
    v = np.asarray(compat_volume_weight(q, intensity, q_bar ,q_low), dtype=float)
    if n == 1:
        C_D = SINGLE_ING_COMPAT
        C_min = SINGLE_ING_COMPAT
        C_eff = SINGLE_ING_COMPAT
        compat_util = 0.0
        gate = float(compatibility_gate(SINGLE_ING_COMPAT, SINGLE_ING_COMPAT))
    else:
        row_means = all_row_means[ing_idx]
        tri_i, tri_j = np.triu_indices(n, k=1)
        vv = v[tri_i] * v[tri_j]
        pair_vals = M_sub[tri_i, tri_j]
        vv_sum = float(np.sum(vv))
        C_D = float(np.sum(vv * pair_vals) / vv_sum) if vv_sum > 0 else float(np.mean(pair_vals))
        C_min = float(np.min(pair_vals))
        C_eff = (1.0 - COMPAT_MIN_MIX) * C_D + COMPAT_MIN_MIX * C_min

        # Per-ingredient marginal compatibility c_i against D \ {i}
        M_zero_diag = M_sub.copy()
        np.fill_diagonal(M_zero_diag, 0.0)
        M_inf_diag = M_sub.copy()
        np.fill_diagonal(M_inf_diag, np.inf)

        V_sum = float(np.sum(v))
        v_other = V_sum - v
        num_i = M_zero_diag @ v
        mean_i = np.sum(M_zero_diag, axis=1) / float(n - 1)
        c_i_marg = np.where(v_other > 0.0, num_i / np.where(v_other > 0.0, v_other, 1.0), mean_i)
        c_i_min = np.min(M_inf_diag, axis=1)
        c_i_eff = (1.0 - COMPAT_MIN_MIX) * c_i_marg + COMPAT_MIN_MIX * c_i_min

        g_i = asymmetric_compat_score(c_i_eff, c_i_min, row_means, global_mean)
        compat_util = float(np.sum(v * g_i) / V_sum) if V_sum > 0.0 else float(np.mean(g_i))

        min_c_i_eff = float(np.min(c_i_eff))
        gate = float(compatibility_gate(min_c_i_eff, C_min))

    sigma_P = float(preference["alcoholic_strength"])
    f_P = np.array([preference[k] for k in FLAVOR_COLS], dtype=float)
    S_align = float(_alignment_score(sigma_P, f_P, sigma_tilde, f_D))

    U = float(_composite_score(R_D, gate, S_align, compat_util))

    return {
        "score": U,
        "compatibility": C_D,
        "min_compatibility": C_min,
        "effective_compatibility": C_eff,
        "compat_utility": compat_util,
        "oversize_factor": R_D,
        "strength": sigma_tilde,
        "volume_ml": A_D,
        "flavors": f_D,
    }


def find_best_additions(
    current_ingredients: dict[str, int],
    preference: dict,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    top_n: int = 10,
    _cache: CatalogCache | None = None,
    enforce_zero_abv: bool = True,
) -> list[dict]:
    """
    Evaluate every candidate ingredient s* in U / S_D across all integer amounts
    q_min <= q* <= q_max using the exact same symmetric objective as evaluate_drink().
    When preference['alcoholic_strength'] == 0 and enforce_zero_abv is True,
    alcoholic candidates (abv > 0) are hard-excluded.
    """
    cache = _cache if _cache is not None else prepare_catalog(ing_df, compat_df)

    base_names = list(current_ingredients.keys())
    base_set = set(base_names)
    n_base = len(base_names)

    all_names = cache.names
    all_sigma = cache.sigma
    all_flavors = cache.flavors
    all_intensity = cache.intensity
    all_liquid = cache.liquid
    all_median = cache.median_ml
    all_qlow = cache.q25_ml
    all_qhigh = cache.q75_ml
    all_palate_mult = cache.palate_mult
    all_row_means = cache.row_means
    global_mean = cache.global_mean
    M_full = cache.compat_matrix

    n_total_new = n_base + 1

    if n_base > 0:
        base_idx = np.array([cache.name_to_idx[name] for name in base_names], dtype=int)
        base_q = np.array([current_ingredients[name] for name in base_names], dtype=float)
        base_sigma = all_sigma[base_idx]
        base_flavors = all_flavors[base_idx]
        base_intensity = all_intensity[base_idx]
        base_liquid = all_liquid[base_idx]
        base_qbar = all_median[base_idx]
        base_qlow = all_qlow[base_idx]
        base_qhigh = all_qhigh[base_idx]
        base_row_means = all_row_means[base_idx]

        base_spirit_mask = cache.is_spirit[base_idx]
        n_base_spirits = int(np.sum(base_spirit_mask))
        V_base_spirit = float(np.sum(base_q[base_spirit_mask]))

        # Precompute base pour realism for all non-base-spirit candidates (constant across q_vals)
        R_base_non_spirit = 1.0
        for b in range(n_base):
            R_base_non_spirit *= float(
                _context_pour_realism(
                    base_q[b], base_qbar[b], base_qlow[b], base_qhigh[b],
                    base_sigma[b], base_intensity[b], base_liquid[b],
                    n_base_spirits, V_base_spirit, n_total_new,
                )
            )

        base_w_flv = flavor_weight(base_q, base_intensity, base_qbar)
        base_w_mat = base_w_flv[:, None] * all_palate_mult[base_idx]
        W_base_vec = np.sum(base_w_mat, axis=0)
        F_base_vec = np.sum(base_w_mat * base_flavors, axis=0)

        base_v = np.asarray(compat_volume_weight(base_q, base_intensity, base_qbar, base_qlow), dtype=float)
        V_base_sum = float(np.sum(base_v))
        base_V_other = V_base_sum - base_v

        L_base = float(np.sum(base_q * base_liquid))
        S_base = float(np.sum(base_sigma * base_q * base_liquid))

        M_base = M_full[np.ix_(base_idx, base_idx)]
        M_base_zero = M_base.copy()
        np.fill_diagonal(M_base_zero, 0.0)
        base_M_sum = M_base_zero @ base_v
        base_M_row_sum = np.sum(M_base_zero, axis=1)

        if n_base >= 2:
            tri_i, tri_j = np.triu_indices(n_base, k=1)
            vv_base = base_v[tri_i] * base_v[tri_j]
            base_pair_vals = M_base[tri_i, tri_j]
            N_base = float(np.sum(vv_base * base_pair_vals))
            D_base = float(np.sum(vv_base))
            base_min_pair = float(np.min(base_pair_vals))

            M_base_inf = M_base.copy()
            np.fill_diagonal(M_base_inf, np.inf)
            base_min_other = np.min(M_base_inf, axis=1)
        else:
            N_base = 0.0
            D_base = 0.0
            base_min_pair = np.inf
            base_min_other = np.full(n_base, np.inf, dtype=float)

        M_base_to_all = M_full[base_idx, :]
        B_all = base_v @ M_base_to_all
        Mean_compat_all = np.mean(M_base_to_all, axis=0)
        Min_compat_all = np.min(M_base_to_all, axis=0)
    else:
        n_base_spirits = 0
        V_base_spirit = 0.0
        R_base_non_spirit = 1.0
        L_base = S_base = N_base = D_base = V_base_sum = 0.0
        base_min_pair = np.inf
        W_base_vec = np.zeros(len(FLAVOR_COLS), dtype=float)
        F_base_vec = np.zeros(len(FLAVOR_COLS), dtype=float)
        B_all = np.zeros(len(all_names), dtype=float)
        Mean_compat_all = np.full(len(all_names), SINGLE_ING_COMPAT, dtype=float)
        Min_compat_all = np.full(len(all_names), SINGLE_ING_COMPAT, dtype=float)

    sigma_P = float(preference["alcoholic_strength"])
    mocktail_mode = enforce_zero_abv and (sigma_P <= MOCKTAIL_ABV_EPS)
    f_P = np.array([preference[k] for k in FLAVOR_COLS], dtype=float)
    f_P_row = f_P[None, :]
    salience = _flavor_salience_weights(f_P)

    results = []
    for idx, cand_name in enumerate(all_names):
        if cand_name in base_set:
            continue
        if mocktail_mode and all_sigma[idx] > MOCKTAIL_ABV_EPS:
            continue

        q_max = max(1, math.floor(ALPHA * all_median[idx] + 1e-12))
        q_min = min(q_max, max(MIN_AMOUNT_ML, round(MIN_RATIO * all_median[idx])))
        q_vals = np.arange(q_min, q_max + 1, dtype=float)

        # Palate-weighted flavor profile for candidate across q_vals
        w_star = flavor_weight(q_vals, all_intensity[idx], all_median[idx])
        w_star_mat = w_star[:, None] * all_palate_mult[idx][None, :]
        W_new_mat = W_base_vec[None, :] + w_star_mat
        F_new_mat = F_base_vec[None, :] + w_star_mat * all_flavors[idx][None, :]
        f_new = np.where(
            W_new_mat > 0.0,
            F_new_mat / np.where(W_new_mat > 0.0, W_new_mat, 1.0),
            0.0,
        )

        # ABV alignment
        L_new = L_base + q_vals * all_liquid[idx]
        S_new = S_base + all_sigma[idx] * q_vals * all_liquid[idx]
        sigma_tilde = np.where(L_new > 0.0, S_new / np.where(L_new > 0.0, L_new, 1.0), 0.0)
        S_align = _alignment_score(sigma_P, f_P_row, sigma_tilde, f_new, salience=salience)

        # Context-aware pour realism (matches evaluate_drink() identically)
        if cache.is_spirit[idx]:
            n_spirits_new = n_base_spirits + 1
            v_spirit_new = V_base_spirit + q_vals
            if n_base > 0:
                R_base_part: np.ndarray | float = 1.0
                for b in range(n_base):
                    R_base_part = R_base_part * _context_pour_realism(
                        base_q[b], base_qbar[b], base_qlow[b], base_qhigh[b],
                        base_sigma[b], base_intensity[b], base_liquid[b],
                        n_spirits_new, v_spirit_new, n_total_new,
                    )
            else:
                R_base_part = 1.0
        else:
            n_spirits_new = n_base_spirits
            v_spirit_new = V_base_spirit
            R_base_part = R_base_non_spirit

        R_cand = _context_pour_realism(
            q_vals, all_median[idx], all_qlow[idx], all_qhigh[idx],
            all_sigma[idx], all_intensity[idx], all_liquid[idx],
            n_spirits_new, v_spirit_new, n_total_new,
        )
        R_new = R_base_part * R_cand

        # Symmetric per-ingredient asymmetric compatibility + dual-stage veto gate
        v_star = np.asarray(
            compat_volume_weight(q_vals, float(all_intensity[idx]), float(all_median[idx]), float(all_qlow[idx])),
            dtype=float,
        )
        if n_base == 0:
            C_new = np.full_like(q_vals, SINGLE_ING_COMPAT)
            c_marg = SINGLE_ING_COMPAT
            c_min = SINGLE_ING_COMPAT
            c_eff_marg = SINGLE_ING_COMPAT
            compat_util = np.zeros_like(q_vals)
            gate_new = np.full_like(
                q_vals, float(compatibility_gate(SINGLE_ING_COMPAT, SINGLE_ING_COMPAT))
            )
        else:
            denom = D_base + v_star * V_base_sum
            C_new = np.where(
                denom > 0.0,
                (N_base + v_star * B_all[idx]) / np.where(denom > 0.0, denom, 1.0),
                SINGLE_ING_COMPAT,
            )
            c_marg = float(B_all[idx] / V_base_sum) if V_base_sum > 0.0 else float(Mean_compat_all[idx])
            c_min = float(Min_compat_all[idx])
            c_eff_marg = (1.0 - COMPAT_MIN_MIX) * c_marg + COMPAT_MIN_MIX * c_min
            g_star = float(
                asymmetric_compat_score(c_eff_marg, c_min, all_row_means[idx], global_mean)
            )

            m_b_cand = M_base_to_all[:, idx]
            num_b = base_M_sum[:, None] + m_b_cand[:, None] * v_star[None, :]
            den_b = base_V_other[:, None] + v_star[None, :]
            mean_b_fallback = (base_M_row_sum + m_b_cand) / float(n_base)
            c_b_marg = np.where(
                den_b > 0.0,
                num_b / np.where(den_b > 0.0, den_b, 1.0),
                mean_b_fallback[:, None],
            )
            c_b_min = np.minimum(base_min_other, m_b_cand)[:, None]
            c_b_eff = (1.0 - COMPAT_MIN_MIX) * c_b_marg + COMPAT_MIN_MIX * c_b_min

            g_b = asymmetric_compat_score(c_b_eff, c_b_min, base_row_means[:, None], global_mean)

            V_new_sum = V_base_sum + v_star
            num_compat = np.sum(base_v[:, None] * g_b, axis=0) + v_star * g_star
            fallback_compat = (np.sum(g_b, axis=0) + g_star) / float(n_total_new)
            compat_util = np.where(
                V_new_sum > 0.0,
                num_compat / np.where(V_new_sum > 0.0, V_new_sum, 1.0),
                fallback_compat,
            )

            whole_c_min = min(base_min_pair, c_min)
            min_c_eff_drink = np.minimum(np.min(c_b_eff, axis=0), c_eff_marg)
            gate_new = compatibility_gate(min_c_eff_drink, whole_c_min)

        U_vals = _composite_score(R_new, gate_new, S_align, compat_util)

        best_idx = int(np.argmax(U_vals))
        results.append({
            "ingredient": cand_name,
            "optimal_amount_ml": int(q_vals[best_idx]),
            "q_min_ml": q_min,
            "q_max_ml": q_max,
            "score": float(U_vals[best_idx]),
            "compatibility": float(C_new[best_idx]),
            "marginal_compatibility": c_marg,
            "min_compatibility": c_min,
            "effective_compatibility": c_eff_marg,
            "compat_utility": float(compat_util[best_idx]),
            "oversize_factor": float(R_new[best_idx]),
            "resulting_strength": float(sigma_tilde[best_idx]),
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_n]


def find_best_additions_lookahead(
    current_ingredients: dict[str, int],
    preference: dict,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    top_n: int = 10,
    beam_width: int = 35,
    compat_beam: int = 15,
    lookahead_weight: float = 0.60,
    enforce_zero_abv: bool = True,
) -> list[dict]:
    """
    Optional 2-step beam-search wrapper for single-ingredient drink seeds.
    Expands the Step-1 beam to the union of the top `beam_width` 1-step candidates
    and the top `compat_beam` highest marginal-compatibility non-vetoed candidates
    (c_eff >= COMPAT_TAU and c_min >= COMPAT_HARD_VETO_TAU), then evaluates step-2
    continuations from both greedy step-1 opt_ml and median_amount_ml.
    Falls back directly to 1-step find_best_additions() for >= 2 ingredients.
    """
    cache = prepare_catalog(ing_df, compat_df)
    one_step = find_best_additions(
        current_ingredients,
        preference,
        ing_df,
        compat_df,
        top_n=len(cache.names),
        _cache=cache,
        enforce_zero_abv=enforce_zero_abv,
    )
    if len(current_ingredients) != 1 or not one_step:
        return one_step[:top_n]

    # 1. Top `beam_width` 1-step candidates (one_step is already sorted by score)
    beam_indices = list(range(min(max(0, beam_width), len(one_step))))
    seen = set(beam_indices)

    # 2. Top `compat_beam` highest hub-adjusted marginal-compatibility non-vetoed candidates
    non_vetoed = [
        (idx, rec)
        for idx, rec in enumerate(one_step)
        if rec["effective_compatibility"] >= COMPAT_TAU
        and rec["min_compatibility"] >= COMPAT_HARD_VETO_TAU
    ]

    def _compat_beam_key(kv: tuple[int, dict]) -> tuple[float, float, float]:
        rec = kv[1]
        ing_idx = cache.name_to_idx[rec["ingredient"]]
        hub_excess = max(0.0, float(cache.row_means[ing_idx]) - cache.global_mean)
        adj_marg = rec["marginal_compatibility"] - COMPAT_HUB_DISCOUNT * hub_excess
        return (adj_marg, rec["effective_compatibility"], rec["score"])

    non_vetoed.sort(key=_compat_beam_key, reverse=True)

    # 3. Take the union of both beams (deduplicated by index)
    for idx, _ in non_vetoed[:max(0, compat_beam)]:
        if idx not in seen:
            beam_indices.append(idx)
            seen.add(idx)

    rescored = []
    for idx in beam_indices:
        base_rec = one_step[idx]
        ing_name = base_rec["ingredient"]
        ing_idx = cache.name_to_idx[ing_name]
        q_med = int(
            np.clip(
                round(float(cache.median_ml[ing_idx])),
                base_rec["q_min_ml"],
                base_rec["q_max_ml"],
            )
        )

        # Evaluate each candidate pour with its own exact step-1 metrics and step-2 continuation
        candidate_pours = [base_rec["optimal_amount_ml"]]
        if q_med != base_rec["optimal_amount_ml"]:
            candidate_pours.append(q_med)

        best_la_score = -np.inf
        best_payload: dict | None = None

        for step1_amt in candidate_pours:
            next_recipe = {**current_ingredients, ing_name: step1_amt}
            if step1_amt == base_rec["optimal_amount_ml"]:
                s1_score = base_rec["score"]
                s1_compat = base_rec["compatibility"]
                s1_compat_util = base_rec["compat_utility"]
                s1_oversize = base_rec["oversize_factor"]
                s1_strength = base_rec["resulting_strength"]
            else:
                s1_eval = evaluate_drink(next_recipe, preference, ing_df, compat_df, _cache=cache)
                s1_score = float(s1_eval["score"])
                s1_compat = float(s1_eval["compatibility"])
                s1_compat_util = float(s1_eval["compat_utility"])
                s1_oversize = float(s1_eval["oversize_factor"])
                s1_strength = float(s1_eval["strength"])

            step2 = find_best_additions(
                next_recipe,
                preference,
                ing_df,
                compat_df,
                top_n=1,
                _cache=cache,
                enforce_zero_abv=enforce_zero_abv,
            )
            s2_score = float(step2[0]["score"]) if step2 else s1_score
            s2_ing = step2[0]["ingredient"] if step2 else None
            la_score = (1.0 - lookahead_weight) * s1_score + lookahead_weight * s2_score

            if la_score > best_la_score:
                best_la_score = la_score
                best_payload = {
                    "optimal_amount_ml": step1_amt,
                    "score": s1_score,
                    "compatibility": s1_compat,
                    "compat_utility": s1_compat_util,
                    "oversize_factor": s1_oversize,
                    "resulting_strength": s1_strength,
                    "step1_score": s1_score,
                    "step2_best_ingredient": s2_ing,
                    "step2_score": s2_score,
                    "lookahead_score": float(la_score),
                }

        rec = dict(base_rec)
        if best_payload is not None:
            rec.update(best_payload)
        rescored.append(rec)

    rescored.sort(key=lambda r: r["lookahead_score"], reverse=True)
    return rescored[:top_n]


# ==============================================================================
# MAIN
# ==============================================================================

def main() -> None:
    script_dir = Path(__file__).resolve().parent
    ing_df, compat_df = load_data(script_dir)
    base_recipe = validate_inputs(CURRENT_INGREDIENTS, PREFERENCE, ing_df)

    base_metrics = evaluate_drink(base_recipe, PREFERENCE, ing_df, compat_df)
    top_additions = find_best_additions(base_recipe, PREFERENCE, ing_df, compat_df, top_n=TOP_N)

    print("Current Drink:")
    for name, amt in base_recipe.items():
        print(f"  - {name}: {amt} ml")
    print(
        f"Base Score: {base_metrics['score']:.4f} | "
        f"Compat (C_D): {base_metrics['compatibility']:.4f} | "
        f"C_eff: {base_metrics['effective_compatibility']:.4f} | "
        f"Compat Util: {base_metrics['compat_utility']:+.2f} | "
        f"Pour Realism: {base_metrics['oversize_factor']:.4f} | "
        f"ABV: {base_metrics['strength'] * 100:.1f}% | "
        f"Total Amount: {base_metrics['volume_ml']} ml\n"
    )

    print(f"Top {len(top_additions)} Recommended Ingredient Additions:")
    header = (
        f"{'Rank':>4}  {'Ingredient':<28}  {'Opt (ml)':>8}  {'Min (ml)':>8}  "
        f"{'Max (ml)':>8}  {'Score':>9}  {'Delta':>9}  {'C_D':>6}  {'C_eff':>6}  {'ABV':>6}"
    )
    print(header)
    print("-" * len(header))

    for rank, item in enumerate(top_additions, start=1):
        delta = item["score"] - base_metrics["score"]
        print(
            f"{rank:>4}  {item['ingredient']:<28}  {item['optimal_amount_ml']:>8d}  "
            f"{item['q_min_ml']:>8d}  {item['q_max_ml']:>8d}  {item['score']:>9.4f}  "
            f"{delta:>+9.4f}  {item['compatibility']:>6.3f}  "
            f"{item['effective_compatibility']:>6.3f}  {item['resulting_strength'] * 100:>5.1f}%"
        )


if __name__ == "__main__":
    main()