"""
Cocktail Formulation Optimiser — Fast Vectorized Version 32.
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
    "q25_ml",
    "q75_ml",
]

ALPHA = 3.0                   # Upper-bound multiplier: q_max(s*) = max(1, floor(3 * q_bar))
MIN_AMOUNT_ML = 1             # Absolute minimum candidate pour (ml)
MIN_RATIO = 0.25              # Relative minimum candidate pour: 0.25 * q_bar
MOCKTAIL_ABV_EPS = 1e-9       # Strict 0% ABV threshold for hard mocktail filtering

# Bounded, scaled alignment
ABV_SCALE = 0.30              # 30% ABV error -> 50% strength sub-score
ABV_WEIGHT = 2.35             # Strength alignment weight
FLAVOR_SCALE = 5.0            # 5-pt flavor error -> 50% flavor sub-score
FLAVOR_SALIENCE = 1.05        # Target-salience boost for actively requested flavor axes
FLAVOR_SALIENCE_POWER = 1.90  # Convex emphasis on strongly requested axes (7-10)

# Median-anchored sublinear + palate-weighted flavor blending
FLAVOR_MEDIAN_EXP = 0.35      # Balances small-pour citrus vs full-pour mixer volume gap
FLAVOR_MEDIAN_FLOOR_ML = 8.0  # Floor median anchor so micro-pours register perceptually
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

# Empirical IQR deadzone [q25_ml, q75_ml] + context-aware pour realism
INNER_BETA = 0.015            # Standard centering tie-breaker inside [q25_ml, q75_ml]
INNER_BETA_SPLIT = 0.004      # Gentle centering for split-base spirits
UNDERSIZE_BETA = 0.050        # Penalty below q25_ml
OVERSIZE_BETA = 0.300         # Penalty above q75_ml for potent modifiers & spirits
OVERSIZE_POWER = 2.2          # Super-quadratic log-ratio growth above q75_ml
CEILING_ONSET = 0.82          # Start smooth ceiling brake above 0.82 * ALPHA * q_bar
CEILING_BETA = 0.90           # Repels pours from slamming q_max

# Context-aware pour-band scaling
SPIRIT_ABV_THRESHOLD = 0.30   # 30% ABV threshold for full-pour base spirits
SPIRIT_MIN_MEDIAN_ML = 30.0   # Excludes bitters, rinses, and modifier liqueurs
SPLIT_BASE_EXPONENT = -0.55   # Lower-band scaling n_spirits ** -0.55 for multi-spirit builds
SPLIT_BASE_MED_EXPONENT = -0.35
MIXER_MAX_INTENSITY = 6.0     # Non-alcoholic diluents & juices with intensity <= 6
MIXER_MIN_MEDIAN_ML = 30.0    # Minimum median pour to qualify as a mixer/diluent
MIXER_HIGHBALL_MAX_INGS = 4   # Full highball ceiling when |D| <= 4
MIXER_HIGHBALL_TAPER_STEP = 0.50
MIXER_SPIRIT_MULT = 2.25      # Target highball mixer ceiling = 2.25 * V_spirit
MIXER_HIGHBALL_CAP_ML = 145.0 # Upper cap on dynamic highball ceiling
MIXER_QMAX_FRAC = 0.85        # Keep eff_q75 <= 0.85 * q_max so ceiling brake remains active
INNER_BETA_MIXER = 0.004
UNDERSIZE_BETA_MIXER = 0.045
OVERSIZE_BETA_MIXER = 0.115

# Asymmetric compatibility + gated rare-synergy + dual-stage clash veto
COMPAT_VOL_EXP = 0.50
COMPAT_TAU = 0.45             # Soft penalty & taper onset
COMPAT_MIN_TAU = 0.32         # Worst-pair soft penalty onset
COMPAT_HARD_VETO_TAU = 0.30   # Multiplicative hard-veto threshold for severe clashes
COMPAT_MIN_MIX = 0.35         # Weight on worst-pair compatibility in c_eff
COMPAT_GATE_POWER = 2.0
COMPAT_MIN_POWER = 2.0
COMPAT_SOFT_TAPER_POWER = 1.60

COMPAT_POS_TAU = 0.50         # Positive match reward onset
COMPAT_POS_POWER = 1.40
COMPAT_POS_WEIGHT = 212.0
COMPAT_WEIGHT = COMPAT_POS_WEIGHT
COMPAT_HUB_DISCOUNT = 0.18

COMPAT_RARE_TAU = 0.55        # Minimum c_eff to qualify for rare-synergy bonus
COMPAT_RARE_LIFT_MIN = 0.11   # Required lift above ingredient's own row mean
COMPAT_RARE_WEIGHT = 450.0
COMPAT_RARE_CAP = 4.5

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
    """Pre-extracted numpy arrays and flattened candidate grid for fast repeated queries."""
    names: list[str]
    name_to_idx: dict[str, int]
    sigma: np.ndarray
    flavors: np.ndarray
    intensity: np.ndarray
    liquid: np.ndarray
    median_ml: np.ndarray
    q25_ml: np.ndarray
    q75_ml: np.ndarray
    is_spirit: np.ndarray
    compat_matrix: np.ndarray
    row_means: np.ndarray
    global_mean: float
    q_mins: np.ndarray
    q_maxs: np.ndarray
    offsets: np.ndarray
    cand_idx_flat: np.ndarray
    q_flat: np.ndarray
    sigma_flat: np.ndarray
    liquid_flat: np.ndarray
    median_flat: np.ndarray
    qlow_flat: np.ndarray
    qhigh_flat: np.ndarray
    is_spirit_flat: np.ndarray
    is_mixer_flat: np.ndarray
    w_star_mat_flat: np.ndarray
    wf_star_mat_flat: np.ndarray
    v_star_flat: np.ndarray
    non_spirit_base_factor_flat: np.ndarray


_AUTO_CACHE_KEY: tuple[int, int] | None = None
_AUTO_CACHE_VAL: CatalogCache | None = None


def _get_catalog(ing_df: pd.DataFrame, compat_df: pd.DataFrame, _cache: CatalogCache | None) -> CatalogCache:
    """Return explicit _cache or reuse module-level cache keyed by DataFrame identity."""
    global _AUTO_CACHE_KEY, _AUTO_CACHE_VAL
    if _cache is not None:
        return _cache
    key = (id(ing_df), id(compat_df))
    if _AUTO_CACHE_KEY == key and _AUTO_CACHE_VAL is not None:
        return _AUTO_CACHE_VAL
    cache = prepare_catalog(ing_df, compat_df)
    _AUTO_CACHE_KEY = key
    _AUTO_CACHE_VAL = cache
    return cache


def prepare_catalog(ing_df: pd.DataFrame, compat_df: pd.DataFrame) -> CatalogCache:
    """Build a precomputed CatalogCache from ingredient and compatibility DataFrames."""
    names = ing_df.index.tolist()
    n = len(names)
    sigma = ing_df["alcoholic_strength"].to_numpy(dtype=float)
    flavors = ing_df[FLAVOR_COLS].to_numpy(dtype=float)
    intensity = ing_df["intensity"].to_numpy(dtype=float)
    liquid = ing_df["liquid"].to_numpy(dtype=float)
    median_ml = np.maximum(ing_df["median_amount_ml"].to_numpy(dtype=float), 1e-6)
    q25_ml = ing_df["q25_ml"].to_numpy(dtype=float)
    q75_ml = ing_df["q75_ml"].to_numpy(dtype=float)
    is_spirit = (sigma >= SPIRIT_ABV_THRESHOLD) & (median_ml >= SPIRIT_MIN_MEDIAN_ML)

    M = compat_df.to_numpy(dtype=float)
    if n <= 1:
        row_means = np.full(n, SINGLE_ING_COMPAT, dtype=float)
        global_mean = SINGLE_ING_COMPAT
    else:
        row_means = (np.sum(M, axis=1) - np.diag(M)) / float(n - 1)
        global_mean = float(np.mean(row_means))

    q_maxs = np.maximum(1, np.floor(ALPHA * median_ml + 1e-12).astype(int))
    q_mins = np.minimum(q_maxs, np.maximum(MIN_AMOUNT_ML, np.round(MIN_RATIO * median_ml).astype(int)))
    counts = q_maxs - q_mins + 1
    offsets = np.zeros(n + 1, dtype=int)
    np.cumsum(counts, out=offsets[1:])
    total = int(offsets[-1])

    cand_idx_flat = np.repeat(np.arange(n, dtype=int), counts)
    q_flat = np.empty(total, dtype=float)
    for i in range(n):
        q_flat[offsets[i] : offsets[i + 1]] = np.arange(q_mins[i], q_maxs[i] + 1, dtype=float)

    sigma_flat = sigma[cand_idx_flat]
    flavors_flat = flavors[cand_idx_flat]
    intensity_flat = intensity[cand_idx_flat]
    liquid_flat = liquid[cand_idx_flat]
    median_flat = median_ml[cand_idx_flat]
    qlow_flat = q25_ml[cand_idx_flat]
    qhigh_flat = q75_ml[cand_idx_flat]
    is_spirit_flat = is_spirit[cand_idx_flat]
    is_mixer_flat = (
        (sigma_flat == 0.0)
        & (liquid_flat >= 0.5)
        & (intensity_flat <= MIXER_MAX_INTENSITY)
        & (median_flat >= MIXER_MIN_MEDIAN_ML)
    )

    w_star_flat = flavor_weight(q_flat, intensity_flat, median_flat)
    palate_flat = 1.0 + PALATE_BOOST_VEC[None, :] * (flavors_flat / 10.0)
    w_star_mat_flat = w_star_flat[:, None] * palate_flat
    wf_star_mat_flat = w_star_mat_flat * flavors_flat

    v_star_flat = np.asarray(
        compat_volume_weight(q_flat, intensity_flat, median_flat, qlow_flat),
        dtype=float,
    )

    inner_b = np.where(is_mixer_flat, INNER_BETA_MIXER, INNER_BETA)
    under_b = np.where(is_mixer_flat, UNDERSIZE_BETA_MIXER, UNDERSIZE_BETA)
    over_b = np.where(is_mixer_flat, OVERSIZE_BETA_MIXER, OVERSIZE_BETA)
    non_spirit_base_factor_flat = pour_realism_factor(
        q_flat, median_flat, qlow_flat, qhigh_flat, ALPHA * median_flat, inner_b, under_b, over_b
    )

    return CatalogCache(
        names=names,
        name_to_idx={name: i for i, name in enumerate(names)},
        sigma=sigma,
        flavors=flavors,
        intensity=intensity,
        liquid=liquid,
        median_ml=median_ml,
        q25_ml=q25_ml,
        q75_ml=q75_ml,
        is_spirit=is_spirit,
        compat_matrix=M,
        row_means=row_means,
        global_mean=global_mean,
        q_mins=q_mins,
        q_maxs=q_maxs,
        offsets=offsets,
        cand_idx_flat=cand_idx_flat,
        q_flat=q_flat,
        sigma_flat=sigma_flat,
        liquid_flat=liquid_flat,
        median_flat=median_flat,
        qlow_flat=qlow_flat,
        qhigh_flat=qhigh_flat,
        is_spirit_flat=is_spirit_flat,
        is_mixer_flat=is_mixer_flat,
        w_star_mat_flat=w_star_mat_flat,
        wf_star_mat_flat=wf_star_mat_flat,
        v_star_flat=v_star_flat,
        non_spirit_base_factor_flat=non_spirit_base_factor_flat,
    )


def load_data(base_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load ingredient attributes (with mandatory q25_ml/q75_ml) and compatibility matrix."""
    ing_path = base_dir / INGREDIENTS_FILE
    if not ing_path.exists():
        ing_path = base_dir / "ingredients.csv"
    compat_path = base_dir / COMPATIBILITY_FILE
    if not compat_path.exists():
        compat_path = base_dir / "compatibility_matrix.csv"

    ing_df = pd.read_csv(ing_path, usecols=REQUIRED_COLS)
    ing_df["name"] = ing_df["name"].astype(str).str.strip()
    if ing_df["liquid"].dtype == object:
        ing_df["liquid"] = (
            ing_df["liquid"].astype(str).str.strip().str.lower().map({"true": 1, "false": 0, "1": 1, "0": 0})
        )
    ing_df["liquid"] = ing_df["liquid"].astype(int)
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
    """Sublinear pour-weighted intensity contribution saturating at q_low."""
    safe_qbar = np.maximum(q_bar, 1e-6)
    sat_anchor = np.maximum(
        1e-6,
        np.minimum(q_low, safe_qbar) if q_low is not None else 0.70 * safe_qbar,
    )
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
    """Palate-weighted per-axis flavor blend."""
    palate_mult = 1.0 + PALATE_BOOST_VEC[None, :] * (flavors / 10.0)
    w_mat = w_flv[:, None] * palate_mult
    W_vec = np.sum(w_mat, axis=0)
    F_vec = np.sum(w_mat * flavors, axis=0)
    return np.where(W_vec > 0.0, F_vec / np.where(W_vec > 0.0, W_vec, 1.0), 0.0)


def pour_realism_factor(
    q: np.ndarray,
    q_bar: np.ndarray,
    q_low: np.ndarray,
    q_high: np.ndarray,
    q_ceil: np.ndarray,
    inner_beta: np.ndarray | float = INNER_BETA,
    undersize_beta: np.ndarray | float = UNDERSIZE_BETA,
    oversize_beta: np.ndarray | float = OVERSIZE_BETA,
) -> np.ndarray:
    """Empirical IQR deadzone [q25_ml, q75_ml] + log-ratio pour realism + ceiling brake."""
    safe_qbar = np.maximum(q_bar, 1e-6)
    safe_low = np.maximum(1e-6, np.minimum(q_low, safe_qbar))
    safe_high = np.maximum(safe_qbar, q_high)
    safe_ceil = np.maximum(safe_high, q_ceil)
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


def _drink_pour_realism(
    q_mat: np.ndarray,
    q_bar: np.ndarray,
    q_low: np.ndarray,
    q_high: np.ndarray,
    sigma: np.ndarray,
    intensity: np.ndarray,
    liquid: np.ndarray,
    is_spirit: np.ndarray,
    n_spirits: int,
    v_spirit: np.ndarray | float,
    n_total: int,
) -> np.ndarray:
    """
    Vectorized context-aware pour realism across a subset of ingredients and Q grid points.
    `q_mat` has shape (n_rows, Q); `n_total` is the total ingredient count of the full drink.
    """
    n_rows = q_mat.shape[0]
    eff_low = q_low[:, None].copy()
    eff_med = q_bar[:, None].copy()
    eff_high = np.broadcast_to(q_high[:, None], q_mat.shape).copy()
    inner_b = np.full((n_rows, 1), INNER_BETA, dtype=float)
    under_b = np.full((n_rows, 1), UNDERSIZE_BETA, dtype=float)
    over_b = np.full((n_rows, 1), OVERSIZE_BETA, dtype=float)

    if n_spirits >= 2 and np.any(is_spirit):
        low_scale = float(n_spirits) ** SPLIT_BASE_EXPONENT
        med_scale = float(n_spirits) ** SPLIT_BASE_MED_EXPONENT
        sp_med = np.maximum(1.0, q_bar[is_spirit] * med_scale)
        sp_low = np.maximum(1.0, np.minimum(q_low[is_spirit] * low_scale, sp_med))
        eff_med[is_spirit, 0] = sp_med
        eff_low[is_spirit, 0] = sp_low
        eff_high[is_spirit, :] = np.maximum(sp_med[:, None], q_high[is_spirit, None])
        inner_b[is_spirit, 0] = INNER_BETA_SPLIT

    is_mixer = (
        (sigma == 0.0)
        & (liquid >= 0.5)
        & (intensity <= MIXER_MAX_INTENSITY)
        & (q_bar >= MIXER_MIN_MEDIAN_ML)
    )
    if np.any(is_mixer):
        hb_weight = max(
            0.0,
            1.0 - MIXER_HIGHBALL_TAPER_STEP * float(max(0, n_total - MIXER_HIGHBALL_MAX_INGS)),
        )
        if hb_weight > 0.0:
            v_sp_row = np.asarray(v_spirit, dtype=float).reshape(1, -1)
            qmax_cap = MIXER_QMAX_FRAC * ALPHA * q_bar[is_mixer, None]
            hb_target = np.minimum(
                np.minimum(MIXER_HIGHBALL_CAP_ML, MIXER_SPIRIT_MULT * v_sp_row),
                qmax_cap,
            )
            expanded = np.maximum(q_high[is_mixer, None], hb_target)
            blended = q_high[is_mixer, None] + hb_weight * (expanded - q_high[is_mixer, None])
            mx_high = np.where(v_sp_row > 0.0, blended, q_high[is_mixer, None])
            eff_high[is_mixer, :] = np.maximum(q_bar[is_mixer, None], mx_high)
        inner_b[is_mixer, 0] = INNER_BETA_MIXER
        under_b[is_mixer, 0] = UNDERSIZE_BETA_MIXER
        over_b[is_mixer, 0] = OVERSIZE_BETA_MIXER

    raw_q_ceil = (ALPHA * np.maximum(q_bar, 1e-6))[:, None]
    factors = pour_realism_factor(
        q_mat, eff_med, eff_low, eff_high, raw_q_ceil, inner_b, under_b, over_b
    )
    return np.prod(factors, axis=0)


def compatibility_gate(
    c_eff: np.ndarray | float,
    c_min: np.ndarray | float | None = None,
) -> np.ndarray | float:
    """Dual-stage multiplicative compatibility gate (hard clash veto + convex sub-threshold taper)."""
    safe_ceff = np.maximum(0.0, c_eff)
    hard_eff = np.minimum(1.0, safe_ceff / COMPAT_HARD_VETO_TAU) ** COMPAT_GATE_POWER
    soft_taper = np.minimum(1.0, safe_ceff / COMPAT_TAU) ** COMPAT_SOFT_TAPER_POWER
    gate = hard_eff * soft_taper
    if c_min is not None:
        min_ratio = np.minimum(1.0, np.maximum(0.0, c_min) / COMPAT_HARD_VETO_TAU)
        gate = gate * (min_ratio ** COMPAT_MIN_POWER)
    return gate


def asymmetric_compat_score(
    c_eff: np.ndarray | float,
    c_min: np.ndarray | float,
    row_mean: np.ndarray | float,
    global_mean: float,
) -> np.ndarray | float:
    """Asymmetric per-ingredient compatibility utility (positive reward + rare lift - clash penalty)."""
    hub_excess = np.maximum(0.0, row_mean - global_mean)
    c_pos = c_eff - COMPAT_HUB_DISCOUNT * hub_excess
    pos_reward = COMPAT_POS_WEIGHT * (np.maximum(0.0, c_pos - COMPAT_POS_TAU) ** COMPAT_POS_POWER)

    rare_excess = np.maximum(0.0, c_eff - COMPAT_RARE_TAU)
    lift = np.maximum(0.0, (c_eff - row_mean) - COMPAT_RARE_LIFT_MIN)
    niche = np.maximum(0.0, global_mean - row_mean)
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
    """Strictly positive, salience-weighted alignment score."""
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
    """Composite drink utility U(D, P), applying R_D only to non-negative utility."""
    return R_D * (gate * S_align + np.maximum(0.0, compat_util)) + np.minimum(0.0, compat_util)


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

    cache = _get_catalog(ing_df, compat_df, _cache)
    ing_idx = np.array([cache.name_to_idx[name] for name in names], dtype=int)
    q = np.array([recipe[name] for name in names], dtype=float)

    sigma = cache.sigma[ing_idx]
    flavors = cache.flavors[ing_idx]
    intensity = cache.intensity[ing_idx]
    liquid = cache.liquid[ing_idx]
    q_bar = cache.median_ml[ing_idx]
    q_low = cache.q25_ml[ing_idx]
    q_high = cache.q75_ml[ing_idx]
    is_spirit = cache.is_spirit[ing_idx]

    w_flv = flavor_weight(q, intensity, q_bar)
    A_D = int(np.sum(q))
    L_D = float(np.sum(q * liquid))

    sigma_tilde = float(np.sum(sigma * q * liquid) / L_D) if L_D > 0 else 0.0
    f_D = blend_flavors(flavors, w_flv)

    n_spirits = int(np.sum(is_spirit))
    v_spirit = float(np.sum(q[is_spirit]))
    R_D = float(
        _drink_pour_realism(
            q[:, None], q_bar, q_low, q_high, sigma, intensity, liquid, is_spirit, n_spirits, v_spirit, n
        )[0]
    )

    v = np.asarray(compat_volume_weight(q, intensity, q_bar, q_low), dtype=float)
    if n == 1:
        C_D = SINGLE_ING_COMPAT
        C_min = SINGLE_ING_COMPAT
        C_eff = SINGLE_ING_COMPAT
        compat_util = 0.0
        gate = float(compatibility_gate(SINGLE_ING_COMPAT, SINGLE_ING_COMPAT))
    else:
        M_sub = cache.compat_matrix[np.ix_(ing_idx, ing_idx)]
        row_means = cache.row_means[ing_idx]
        tri_i, tri_j = np.triu_indices(n, k=1)
        vv = v[tri_i] * v[tri_j]
        pair_vals = M_sub[tri_i, tri_j]
        vv_sum = float(np.sum(vv))
        C_D = float(np.sum(vv * pair_vals) / vv_sum) if vv_sum > 0 else float(np.mean(pair_vals))
        C_min = float(np.min(pair_vals))
        C_eff = (1.0 - COMPAT_MIN_MIX) * C_D + COMPAT_MIN_MIX * C_min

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

        g_i = asymmetric_compat_score(c_i_eff, c_i_min, row_means, cache.global_mean)
        compat_util = float(np.sum(v * g_i) / V_sum) if V_sum > 0.0 else float(np.mean(g_i))
        gate = float(compatibility_gate(float(np.min(c_i_eff)), C_min))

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
    q_min <= q* <= q_max using a single flattened vectorized pass over the catalog grid.
    """
    cache = _get_catalog(ing_df, compat_df, _cache)

    base_names = list(current_ingredients.keys())
    n_base = len(base_names)
    n_total_new = n_base + 1
    n_catalog = len(cache.names)

    all_names = cache.names
    all_sigma = cache.sigma
    all_flavors = cache.flavors
    all_intensity = cache.intensity
    all_liquid = cache.liquid
    all_median = cache.median_ml
    all_qlow = cache.q25_ml
    all_qhigh = cache.q75_ml
    all_row_means = cache.row_means
    global_mean = cache.global_mean
    M_full = cache.compat_matrix

    cand_idx_flat = cache.cand_idx_flat
    q_flat = cache.q_flat
    v_star_flat = cache.v_star_flat

    sigma_P = float(preference["alcoholic_strength"])
    mocktail_mode = enforce_zero_abv and (sigma_P <= MOCKTAIL_ABV_EPS)
    f_P = np.array([preference[k] for k in FLAVOR_COLS], dtype=float)
    salience = _flavor_salience_weights(f_P)

    cand_valid = np.ones(n_catalog, dtype=bool)
    if n_base > 0:
        base_idx = np.array([cache.name_to_idx[name] for name in base_names], dtype=int)
        cand_valid[base_idx] = False
    else:
        base_idx = np.empty(0, dtype=int)
    if mocktail_mode:
        cand_valid &= all_sigma <= MOCKTAIL_ABV_EPS

    if n_base > 0:
        base_q = np.array([current_ingredients[name] for name in base_names], dtype=float)
        base_sigma = all_sigma[base_idx]
        base_flavors = all_flavors[base_idx]
        base_intensity = all_intensity[base_idx]
        base_liquid = all_liquid[base_idx]
        base_qbar = all_median[base_idx]
        base_qlow = all_qlow[base_idx]
        base_qhigh = all_qhigh[base_idx]
        base_is_spirit = cache.is_spirit[base_idx]
        base_row_means = all_row_means[base_idx]

        n_base_spirits = int(np.sum(base_is_spirit))
        V_base_spirit = float(np.sum(base_q[base_is_spirit]))

        R_base_non_spirit = float(
            _drink_pour_realism(
                base_q[:, None], base_qbar, base_qlow, base_qhigh,
                base_sigma, base_intensity, base_liquid, base_is_spirit,
                n_base_spirits, V_base_spirit, n_total_new,
            )[0]
        )

        base_w_flv = flavor_weight(base_q, base_intensity, base_qbar)
        base_palate = 1.0 + PALATE_BOOST_VEC[None, :] * (base_flavors / 10.0)
        base_w_mat = base_w_flv[:, None] * base_palate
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
        B_all = np.zeros(n_catalog, dtype=float)
        Mean_compat_all = np.full(n_catalog, SINGLE_ING_COMPAT, dtype=float)
        Min_compat_all = np.full(n_catalog, SINGLE_ING_COMPAT, dtype=float)

    # 1. Flavor & ABV alignment across all grid points in one pass
    W_new_flat = W_base_vec[None, :] + cache.w_star_mat_flat
    F_new_flat = F_base_vec[None, :] + cache.wf_star_mat_flat
    f_new_flat = np.where(
        W_new_flat > 0.0,
        F_new_flat / np.where(W_new_flat > 0.0, W_new_flat, 1.0),
        0.0,
    )

    L_new_flat = L_base + q_flat * cache.liquid_flat
    S_new_flat = S_base + cache.sigma_flat * q_flat * cache.liquid_flat
    sigma_tilde_flat = np.where(L_new_flat > 0.0, S_new_flat / np.where(L_new_flat > 0.0, L_new_flat, 1.0), 0.0)
    S_align_flat = _alignment_score(sigma_P, f_P[None, :], sigma_tilde_flat, f_new_flat, salience=salience)

    # 2. Context-aware pour realism across all grid points
    hb_weight = max(
        0.0,
        1.0 - MIXER_HIGHBALL_TAPER_STEP * float(max(0, n_total_new - MIXER_HIGHBALL_MAX_INGS)),
    )
    if V_base_spirit > 0.0 and hb_weight > 0.0:
        R_cand_flat = cache.non_spirit_base_factor_flat.copy()
        mx_mask = cache.is_mixer_flat
        if np.any(mx_mask):
            mx_med = cache.median_flat[mx_mask]
            mx_low = cache.qlow_flat[mx_mask]
            mx_high_orig = cache.qhigh_flat[mx_mask]
            qmax_cap = MIXER_QMAX_FRAC * ALPHA * mx_med
            hb_target = np.minimum(
                np.minimum(MIXER_HIGHBALL_CAP_ML, MIXER_SPIRIT_MULT * V_base_spirit),
                qmax_cap,
            )
            expanded = np.maximum(mx_high_orig, hb_target)
            blended = mx_high_orig + hb_weight * (expanded - mx_high_orig)
            eff_high_mx = np.maximum(mx_med, blended)
            R_cand_flat[mx_mask] = pour_realism_factor(
                q_flat[mx_mask],
                mx_med,
                mx_low,
                eff_high_mx,
                ALPHA * mx_med,
                INNER_BETA_MIXER,
                UNDERSIZE_BETA_MIXER,
                OVERSIZE_BETA_MIXER,
            )
    else:
        R_cand_flat = cache.non_spirit_base_factor_flat

    R_new_flat = R_base_non_spirit * R_cand_flat
    sp_mask = cache.is_spirit_flat & cand_valid[cand_idx_flat]
    if np.any(sp_mask):
        q_sp = q_flat[sp_mask]
        n_spirits_new = n_base_spirits + 1
        v_spirit_new = V_base_spirit + q_sp
        if n_base > 0:
            base_q_grid = np.broadcast_to(base_q[:, None], (n_base, len(q_sp)))
            R_base_part = _drink_pour_realism(
                base_q_grid, base_qbar, base_qlow, base_qhigh,
                base_sigma, base_intensity, base_liquid, base_is_spirit,
                n_spirits_new, v_spirit_new, n_total_new,
            )
        else:
            R_base_part = 1.0
        sp_med = cache.median_flat[sp_mask]
        sp_low = cache.qlow_flat[sp_mask]
        sp_high = cache.qhigh_flat[sp_mask]
        if n_spirits_new >= 2:
            low_scale = float(n_spirits_new) ** SPLIT_BASE_EXPONENT
            med_scale = float(n_spirits_new) ** SPLIT_BASE_MED_EXPONENT
            eff_med_sp = np.maximum(1.0, sp_med * med_scale)
            eff_low_sp = np.maximum(1.0, np.minimum(sp_low * low_scale, eff_med_sp))
            eff_high_sp = np.maximum(eff_med_sp, sp_high)
            inner_b_sp = INNER_BETA_SPLIT
        else:
            eff_med_sp = sp_med
            eff_low_sp = sp_low
            eff_high_sp = sp_high
            inner_b_sp = INNER_BETA
        R_cand_sp = pour_realism_factor(
            q_sp, eff_med_sp, eff_low_sp, eff_high_sp, ALPHA * sp_med,
            inner_b_sp, UNDERSIZE_BETA, OVERSIZE_BETA,
        )
        R_new_flat[sp_mask] = R_base_part * R_cand_sp

    # 3. Compatibility across all grid points
    if n_base == 0:
        C_new_flat = np.full_like(q_flat, SINGLE_ING_COMPAT)
        c_marg_all = np.full(n_catalog, SINGLE_ING_COMPAT)
        c_min_all = np.full(n_catalog, SINGLE_ING_COMPAT)
        c_eff_marg_all = np.full(n_catalog, SINGLE_ING_COMPAT)
        compat_util_flat = np.zeros_like(q_flat)
        gate_new_flat = np.full_like(q_flat, float(compatibility_gate(SINGLE_ING_COMPAT, SINGLE_ING_COMPAT)))
    else:
        c_marg_all = (B_all / V_base_sum) if V_base_sum > 0.0 else Mean_compat_all
        c_min_all = Min_compat_all
        c_eff_marg_all = (1.0 - COMPAT_MIN_MIX) * c_marg_all + COMPAT_MIN_MIX * c_min_all
        g_star_all = asymmetric_compat_score(c_eff_marg_all, c_min_all, all_row_means, global_mean)

        denom_flat = D_base + v_star_flat * V_base_sum
        C_new_flat = np.where(
            denom_flat > 0.0,
            (N_base + v_star_flat * B_all[cand_idx_flat]) / np.where(denom_flat > 0.0, denom_flat, 1.0),
            SINGLE_ING_COMPAT,
        )

        valid_cands = np.where(cand_valid)[0]
        compat_util_flat = np.zeros_like(q_flat)
        gate_new_flat = np.zeros_like(q_flat)

        valid_grid_mask = cand_valid[cand_idx_flat]
        v_cidx = cand_idx_flat[valid_grid_mask]
        v_vstar = v_star_flat[valid_grid_mask]

        m_b_cand_valid = M_base_to_all[:, valid_cands]
        mean_b_fallback_valid = (base_M_row_sum[:, None] + m_b_cand_valid) / float(n_base)
        c_b_min_valid = np.minimum(base_min_other[:, None], m_b_cand_valid)

        cand_to_vpos = np.full(n_catalog, -1, dtype=int)
        cand_to_vpos[valid_cands] = np.arange(len(valid_cands), dtype=int)
        vpos_flat = cand_to_vpos[v_cidx]

        m_b_grid = m_b_cand_valid[:, vpos_flat]
        num_b = base_M_sum[:, None] + m_b_grid * v_vstar[None, :]
        den_b = base_V_other[:, None] + v_vstar[None, :]
        c_b_marg = np.where(
            den_b > 0.0,
            num_b / np.where(den_b > 0.0, den_b, 1.0),
            mean_b_fallback_valid[:, vpos_flat],
        )
        c_b_min = c_b_min_valid[:, vpos_flat]
        c_b_eff = (1.0 - COMPAT_MIN_MIX) * c_b_marg + COMPAT_MIN_MIX * c_b_min
        g_b = asymmetric_compat_score(c_b_eff, c_b_min, base_row_means[:, None], global_mean)

        V_new_sum = V_base_sum + v_vstar
        num_compat = np.sum(base_v[:, None] * g_b, axis=0) + v_vstar * g_star_all[v_cidx]
        fallback_compat = (np.sum(g_b, axis=0) + g_star_all[v_cidx]) / float(n_total_new)
        compat_util_flat[valid_grid_mask] = np.where(
            V_new_sum > 0.0,
            num_compat / np.where(V_new_sum > 0.0, V_new_sum, 1.0),
            fallback_compat,
        )

        whole_c_min = np.minimum(base_min_pair, c_min_all[v_cidx])
        min_c_eff_drink = np.minimum(np.min(c_b_eff, axis=0), c_eff_marg_all[v_cidx])
        gate_new_flat[valid_grid_mask] = compatibility_gate(min_c_eff_drink, whole_c_min)

    U_flat = _composite_score(R_new_flat, gate_new_flat, S_align_flat, compat_util_flat)

    offsets = cache.offsets
    q_mins = cache.q_mins
    q_maxs = cache.q_maxs
    results = []
    for idx in np.where(cand_valid)[0]:
        s0 = int(offsets[idx])
        s1 = int(offsets[idx + 1])
        best_pos = s0 + int(np.argmax(U_flat[s0:s1]))
        results.append({
            "ingredient": all_names[idx],
            "optimal_amount_ml": int(q_flat[best_pos]),
            "q_min_ml": int(q_mins[idx]),
            "q_max_ml": int(q_maxs[idx]),
            "score": float(U_flat[best_pos]),
            "compatibility": float(C_new_flat[best_pos]),
            "marginal_compatibility": float(c_marg_all[idx]),
            "min_compatibility": float(c_min_all[idx]),
            "effective_compatibility": float(c_eff_marg_all[idx]),
            "compat_utility": float(compat_util_flat[best_pos]),
            "oversize_factor": float(R_new_flat[best_pos]),
            "resulting_strength": float(sigma_tilde_flat[best_pos]),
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
    2-step beam-search wrapper for single-ingredient drink seeds.
    Falls back directly to 1-step find_best_additions() when |current_ingredients| != 1.
    """
    cache = _get_catalog(ing_df, compat_df, None)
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

    beam_indices = list(range(min(beam_width, len(one_step))))
    seen = set(beam_indices)

    non_vetoed = [
        (idx, rec)
        for idx, rec in enumerate(one_step)
        if rec["effective_compatibility"] >= COMPAT_TAU
        and rec["min_compatibility"] >= COMPAT_HARD_VETO_TAU
    ]
    non_vetoed.sort(
        key=lambda kv: (
            kv[1]["marginal_compatibility"]
            - COMPAT_HUB_DISCOUNT * max(0.0, float(cache.row_means[cache.name_to_idx[kv[1]["ingredient"]]]) - cache.global_mean),
            kv[1]["effective_compatibility"],
            kv[1]["score"],
        ),
        reverse=True,
    )
    for idx, _ in non_vetoed[:compat_beam]:
        if idx not in seen:
            beam_indices.append(idx)
            seen.add(idx)

    rescored = []
    for idx in beam_indices:
        base_rec = one_step[idx]
        ing_name = base_rec["ingredient"]
        ing_idx = cache.name_to_idx[ing_name]
        q_med = int(np.clip(round(float(cache.median_ml[ing_idx])), base_rec["q_min_ml"], base_rec["q_max_ml"]))

        candidate_pours = [base_rec["optimal_amount_ml"]]
        if q_med != base_rec["optimal_amount_ml"]:
            candidate_pours.append(q_med)

        best_la_score = -np.inf
        best_rec = dict(base_rec)

        for step1_amt in candidate_pours:
            next_recipe = {**current_ingredients, ing_name: step1_amt}
            if step1_amt == base_rec["optimal_amount_ml"]:
                s1 = base_rec
            else:
                ev = evaluate_drink(next_recipe, preference, ing_df, compat_df, _cache=cache)
                s1 = {
                    "score": ev["score"],
                    "compatibility": ev["compatibility"],
                    "compat_utility": ev["compat_utility"],
                    "oversize_factor": ev["oversize_factor"],
                    "resulting_strength": ev["strength"],
                }

            step2 = find_best_additions(
                next_recipe,
                preference,
                ing_df,
                compat_df,
                top_n=1,
                _cache=cache,
                enforce_zero_abv=enforce_zero_abv,
            )
            s2_score = float(step2[0]["score"]) if step2 else float(s1["score"])
            s2_ing = step2[0]["ingredient"] if step2 else None
            la_score = (1.0 - lookahead_weight) * float(s1["score"]) + lookahead_weight * s2_score

            if la_score > best_la_score:
                best_la_score = la_score
                best_rec = {
                    **base_rec,
                    "optimal_amount_ml": step1_amt,
                    "score": float(s1["score"]),
                    "compatibility": float(s1["compatibility"]),
                    "compat_utility": float(s1["compat_utility"]),
                    "oversize_factor": float(s1["oversize_factor"]),
                    "resulting_strength": float(s1["resulting_strength"]),
                    "step1_score": float(s1["score"]),
                    "step2_best_ingredient": s2_ing,
                    "step2_score": s2_score,
                    "lookahead_score": float(la_score),
                }

        rescored.append(best_rec)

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