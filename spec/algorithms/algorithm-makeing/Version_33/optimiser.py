"""
Cocktail Formulation Optimiser - Version 33.
"""

from __future__ import annotations

from dataclasses import dataclass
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

# Candidate search bounds & mocktail filter
ALPHA = 3.0                   # Upper-bound multiplier: q_max = max(1, floor(3 * q_bar))
MIN_AMOUNT_ML = 1             # Absolute minimum candidate pour (ml)
MIN_RATIO = 0.25              # Relative minimum candidate pour: 0.25 * q_bar
MOCKTAIL_ABV_EPS = 1e-9       # Strict 0% ABV threshold for mocktail filtering

# Preference alignment (Section 2.3.3)
ABV_SCALE = 0.30
ABV_WEIGHT = 2.35
FLAVOR_SCALE = 5.0
FLAVOR_SALIENCE = 1.05
FLAVOR_SALIENCE_POWER = 1.90

# Flavor blending (Section 2.2)
FLAVOR_MEDIAN_EXP = 0.35
FLAVOR_MEDIAN_FLOOR_ML = 8.0
FLAVOR_RATIO_EXP = 0.75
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

# Context-aware pour realism (Section 2.3.1)
INNER_BETA = 0.015
INNER_BETA_SPLIT = 0.004
UNDERSIZE_BETA = 0.050
OVERSIZE_BETA = 0.300
OVERSIZE_POWER = 2.2
CEILING_ONSET = 0.82
CEILING_BETA = 0.90

SPIRIT_ABV_THRESHOLD = 0.30
SPIRIT_MIN_MEDIAN_ML = 30.0
SPLIT_BASE_EXPONENT = -0.55
SPLIT_BASE_MED_EXPONENT = -0.35

MIXER_MAX_INTENSITY = 6.0
MIXER_MIN_MEDIAN_ML = 30.0
MIXER_HIGHBALL_MAX_INGS = 4
MIXER_HIGHBALL_TAPER_STEP = 0.50
MIXER_SPIRIT_MULT = 2.25
MIXER_HIGHBALL_CAP_ML = 145.0
MIXER_QMAX_FRAC = 0.85
INNER_BETA_MIXER = 0.004
UNDERSIZE_BETA_MIXER = 0.045
OVERSIZE_BETA_MIXER = 0.115

# Compatibility & clash veto (Section 2.3.2)
COMPAT_VOL_EXP = 0.50
COMPAT_TAU = 0.45
COMPAT_MIN_TAU = 0.32
COMPAT_HARD_VETO_TAU = 0.30
COMPAT_MIN_MIX = 0.35
COMPAT_GATE_POWER = 2.0
COMPAT_MIN_POWER = 2.0
COMPAT_SOFT_TAPER_POWER = 1.60

COMPAT_POS_TAU = 0.50
COMPAT_POS_POWER = 1.40
COMPAT_POS_WEIGHT = 212.0
COMPAT_HUB_DISCOUNT = 0.18

COMPAT_RARE_TAU = 0.55
COMPAT_RARE_LIFT_MIN = 0.11
COMPAT_RARE_WEIGHT = 450.0
COMPAT_RARE_CAP = 4.5

COMPAT_NEG_MAX = 42.0
COMPAT_NEG_SCALE = 0.065
COMPAT_PAIR_MAX = 45.0
COMPAT_PAIR_SCALE = 0.07

SINGLE_ING_COMPAT = 0.50


# ==============================================================================
# CATALOG CACHE & DATA LOADING
# ==============================================================================

@dataclass(frozen=True)
class CatalogCache:
    """Pre-extracted catalog arrays and flattened candidate-pour grid."""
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
    is_mixer: np.ndarray
    compat_matrix: np.ndarray
    row_means: np.ndarray
    global_mean: float
    q_mins: np.ndarray
    q_maxs: np.ndarray
    offsets: np.ndarray
    cand_idx_flat: np.ndarray
    q_flat: np.ndarray
    q_liquid_flat: np.ndarray
    sigma_q_liquid_flat: np.ndarray
    w_star_mat_flat: np.ndarray
    wf_star_mat_flat: np.ndarray
    v_star_flat: np.ndarray
    is_spirit_flat: np.ndarray
    is_mixer_flat: np.ndarray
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
    _AUTO_CACHE_KEY = key
    _AUTO_CACHE_VAL = prepare_catalog(ing_df, compat_df)
    return _AUTO_CACHE_VAL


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
    is_mixer = (
        (sigma == 0.0)
        & (liquid >= 0.5)
        & (intensity <= MIXER_MAX_INTENSITY)
        & (median_ml >= MIXER_MIN_MEDIAN_ML)
    )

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

    cand_idx_flat = np.repeat(np.arange(n, dtype=int), counts)
    q_flat = np.concatenate([np.arange(lo, hi + 1, dtype=float) for lo, hi in zip(q_mins, q_maxs)])

    q_liquid_flat = q_flat * liquid[cand_idx_flat]
    sigma_q_liquid_flat = sigma[cand_idx_flat] * q_liquid_flat

    median_flat = median_ml[cand_idx_flat]
    qlow_flat = q25_ml[cand_idx_flat]
    qhigh_flat = q75_ml[cand_idx_flat]
    is_spirit_flat = is_spirit[cand_idx_flat]
    is_mixer_flat = is_mixer[cand_idx_flat]

    w_star_mat_flat, wf_star_mat_flat = palate_flavor_weights(
        q_flat, intensity[cand_idx_flat], median_flat, flavors[cand_idx_flat]
    )
    v_star_flat = compat_volume_weight(q_flat, intensity[cand_idx_flat], median_flat, qlow_flat)

    non_spirit_base_factor_flat = pour_realism_factor(
        q_flat,
        median_flat,
        qlow_flat,
        qhigh_flat,
        ALPHA * median_flat,
        np.where(is_mixer_flat, INNER_BETA_MIXER, INNER_BETA),
        np.where(is_mixer_flat, UNDERSIZE_BETA_MIXER, UNDERSIZE_BETA),
        np.where(is_mixer_flat, OVERSIZE_BETA_MIXER, OVERSIZE_BETA),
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
        is_mixer=is_mixer,
        compat_matrix=M,
        row_means=row_means,
        global_mean=global_mean,
        q_mins=q_mins,
        q_maxs=q_maxs,
        cand_idx_flat=cand_idx_flat,
        q_flat=q_flat,
        q_liquid_flat=q_liquid_flat,
        sigma_q_liquid_flat=sigma_q_liquid_flat,
        w_star_mat_flat=w_star_mat_flat,
        wf_star_mat_flat=wf_star_mat_flat,
        v_star_flat=v_star_flat,
        non_spirit_base_factor_flat=non_spirit_base_factor_flat,
        offsets=offsets,
        is_spirit_flat=is_spirit_flat,
        is_mixer_flat=is_mixer_flat

    )


def load_data(base_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load ingredient attributes and aligned pairwise compatibility matrix."""
    ing_df = pd.read_csv(base_dir / INGREDIENTS_FILE, usecols=REQUIRED_COLS)
    ing_df["name"] = ing_df["name"].astype(str).str.strip()
    if ing_df["liquid"].dtype == object:
        ing_df["liquid"] = (
            ing_df["liquid"].astype(str).str.strip().str.lower().map({"true": 1, "false": 0, "1": 1, "0": 0})
        )
    ing_df["liquid"] = ing_df["liquid"].astype(int)
    ing_df = ing_df.set_index("name")

    compat_df = pd.read_csv(base_dir / COMPATIBILITY_FILE, index_col=0)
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

def _safe_div(num: np.ndarray, den: np.ndarray, fallback: np.ndarray | float = 0.0) -> np.ndarray:
    """Elementwise num / den where den > 0, else fallback."""
    mask = den > 0.0
    return np.where(mask, num / np.where(mask, den, 1.0), fallback)


def palate_flavor_weights(
    q: np.ndarray,
    intensity: np.ndarray,
    q_bar: np.ndarray,
    flavors: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Per-axis palate-weighted flavor weights w_{i,k} and weighted values w_{i,k} * f_{i,k}."""
    safe_qbar = np.maximum(q_bar, 1e-6)
    w_base = (
        np.maximum(intensity, 0.0)
        * (np.maximum(safe_qbar, FLAVOR_MEDIAN_FLOOR_ML) ** FLAVOR_MEDIAN_EXP)
        * (np.maximum(q / safe_qbar, 1e-9) ** FLAVOR_RATIO_EXP)
    )
    w_mat = w_base[:, None] * (1.0 + PALATE_BOOST_VEC[None, :] * (flavors / 10.0))
    return w_mat, w_mat * flavors


def compat_volume_weight(
    q: np.ndarray,
    intensity: np.ndarray,
    q_bar: np.ndarray,
    q_low: np.ndarray,
) -> np.ndarray:
    """Sublinear presence weight saturating at min(q_low, q_bar)."""
    sat_anchor = np.maximum(1e-6, np.minimum(q_low, np.maximum(q_bar, 1e-6)))
    ratio = np.maximum(0.0, q / sat_anchor)
    return np.asarray(np.maximum(intensity, 0.0) * np.minimum(1.0, ratio ** COMPAT_VOL_EXP), dtype=float)


def pour_realism_factor(
    q: np.ndarray,
    q_bar: np.ndarray,
    q_low: np.ndarray,
    q_high: np.ndarray,
    q_ceil: np.ndarray,
    inner_beta: np.ndarray | float,
    undersize_beta: np.ndarray | float,
    oversize_beta: np.ndarray | float,
) -> np.ndarray:
    """Empirical IQR deadzone [q_low, q_high] + asymmetric log-ratio penalty + ceiling brake."""
    safe_qbar = np.maximum(q_bar, 1e-6)
    safe_low = np.maximum(1e-6, np.minimum(q_low, safe_qbar))
    safe_high = np.maximum(safe_qbar, q_high)
    ceil_onset = np.maximum(safe_high, CEILING_ONSET * q_ceil)

    log_q = np.log(np.maximum(q, 1e-9))
    over = np.maximum(0.0, log_q - np.log(safe_high))
    under = np.maximum(0.0, np.log(safe_low) - log_q)
    inner = log_q - np.log(safe_qbar)
    ceil_over = np.maximum(0.0, log_q - np.log(ceil_onset))
    return np.exp(
        -oversize_beta * (over ** OVERSIZE_POWER)
        - undersize_beta * (under ** 2.0)
        - inner_beta * (inner ** 2.0)
        - CEILING_BETA * (ceil_over ** 2.0)
    )


def _split_base_bands(
    q_bar: np.ndarray,
    q_low: np.ndarray,
    q_high: np.ndarray,
    n_spirits: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Context-adjusted pour band (eff_low, eff_med, eff_high, inner_beta) for base spirits."""
    if n_spirits < 2:
        return q_low, q_bar, q_high, INNER_BETA
    sp_med = np.maximum(1.0, q_bar * (n_spirits ** SPLIT_BASE_MED_EXPONENT))
    sp_low = np.maximum(1.0, np.minimum(q_low * (n_spirits ** SPLIT_BASE_EXPONENT), sp_med))
    sp_high = np.maximum(sp_med, q_high)
    return sp_low, sp_med, sp_high, INNER_BETA_SPLIT


def _highball_weight(n_total: int) -> float:
    """Linearly tapered highball expansion weight (1 for n<=4, 0.5 for n=5, 0 for n>=6)."""
    return max(0.0, 1.0 - MIXER_HIGHBALL_TAPER_STEP * max(0, n_total - MIXER_HIGHBALL_MAX_INGS))


def _highball_upper_bound(
    q_bar: np.ndarray,
    q_high: np.ndarray,
    v_spirit: np.ndarray | float,
    hb_weight: float,
) -> np.ndarray:
    """Context-adjusted upper pour bound eff_high for non-alcoholic mixers."""
    hb_target = np.minimum(
        np.minimum(MIXER_HIGHBALL_CAP_ML, MIXER_SPIRIT_MULT * np.maximum(0.0, v_spirit)),
        MIXER_QMAX_FRAC * ALPHA * q_bar,
    )
    return np.maximum(q_bar, q_high + hb_weight * np.maximum(0.0, hb_target - q_high))


def _drink_pour_realism(
    q_mat: np.ndarray,
    q_bar: np.ndarray,
    q_low: np.ndarray,
    q_high: np.ndarray,
    is_spirit: np.ndarray,
    is_mixer: np.ndarray,
    n_spirits: int,
    v_spirit: np.ndarray | float,
    n_total: int,
) -> np.ndarray:
    """Vectorized context-aware pour realism across ingredient rows and Q grid columns."""
    n_rows = q_mat.shape[0]
    eff_low = q_low[:, None].copy()
    eff_med = q_bar[:, None].copy()
    eff_high = q_high[:, None].copy()
    inner_b = np.full((n_rows, 1), INNER_BETA, dtype=float)
    under_b = np.full((n_rows, 1), UNDERSIZE_BETA, dtype=float)
    over_b = np.full((n_rows, 1), OVERSIZE_BETA, dtype=float)

    if n_spirits >= 2 and np.any(is_spirit):
        sp_low, sp_med, sp_high, sp_inner = _split_base_bands(
            q_bar[is_spirit], q_low[is_spirit], q_high[is_spirit], n_spirits
        )
        eff_low[is_spirit, 0] = sp_low
        eff_med[is_spirit, 0] = sp_med
        eff_high[is_spirit, 0] = sp_high
        inner_b[is_spirit, 0] = sp_inner

    if np.any(is_mixer):
        hb_w = _highball_weight(n_total)
        if hb_w > 0.0:
            eff_high = np.broadcast_to(eff_high, q_mat.shape).copy()
            v_sp_row = np.asarray(v_spirit, dtype=float).reshape(1, -1)
            eff_high[is_mixer, :] = _highball_upper_bound(
                q_bar[is_mixer, None], q_high[is_mixer, None], v_sp_row, hb_w
            )
        inner_b[is_mixer, 0] = INNER_BETA_MIXER
        under_b[is_mixer, 0] = UNDERSIZE_BETA_MIXER
        over_b[is_mixer, 0] = OVERSIZE_BETA_MIXER

    raw_q_ceil = (ALPHA * np.maximum(q_bar, 1e-6))[:, None]
    factors = pour_realism_factor(q_mat, eff_med, eff_low, eff_high, raw_q_ceil, inner_b, under_b, over_b)
    return np.prod(factors, axis=0)


def compatibility_gate(
    c_eff: np.ndarray | float,
    c_min: np.ndarray | float,
) -> np.ndarray | float:
    """Dual-stage multiplicative clash gate (hard quadratic veto + convex soft taper)."""
    safe_ceff = np.maximum(0.0, c_eff)
    return (
        (np.minimum(1.0, safe_ceff / COMPAT_HARD_VETO_TAU) ** COMPAT_GATE_POWER)
        * (np.minimum(1.0, safe_ceff / COMPAT_TAU) ** COMPAT_SOFT_TAPER_POWER)
        * (np.minimum(1.0, np.maximum(0.0, c_min) / COMPAT_HARD_VETO_TAU) ** COMPAT_MIN_POWER)
    )


def asymmetric_compat_score(
    c_eff: np.ndarray | float,
    c_min: np.ndarray | float,
    row_mean: np.ndarray | float,
    global_mean: float,
) -> np.ndarray | float:
    """Asymmetric per-ingredient compatibility utility (positive reward + rare lift - clash penalty)."""
    c_pos = c_eff - COMPAT_HUB_DISCOUNT * np.maximum(0.0, row_mean - global_mean)
    pos_reward = COMPAT_POS_WEIGHT * (np.maximum(0.0, c_pos - COMPAT_POS_TAU) ** COMPAT_POS_POWER)

    raw_rare = (
        COMPAT_RARE_WEIGHT
        * np.maximum(0.0, c_eff - COMPAT_RARE_TAU)
        * np.maximum(0.0, (c_eff - row_mean) - COMPAT_RARE_LIFT_MIN)
        * np.maximum(0.0, global_mean - row_mean)
    )
    rare_bonus = COMPAT_RARE_CAP * np.tanh(raw_rare / COMPAT_RARE_CAP)

    neg_pen = (
        COMPAT_NEG_MAX * np.tanh(np.maximum(0.0, COMPAT_TAU - c_eff) / COMPAT_NEG_SCALE)
        + COMPAT_PAIR_MAX * np.tanh(np.maximum(0.0, COMPAT_MIN_TAU - c_min) / COMPAT_PAIR_SCALE)
    )
    return pos_reward + rare_bonus - neg_pen


def _flavor_salience_weights(f_P: np.ndarray) -> np.ndarray:
    """Normalized convex dimension weights prioritizing strongly requested flavor axes."""
    raw = 1.0 + FLAVOR_SALIENCE * (np.clip(np.asarray(f_P, dtype=float).ravel() / 10.0, 0.0, 1.0) ** FLAVOR_SALIENCE_POWER)
    return raw * (len(raw) / np.sum(raw))


def _alignment_score(
    sigma_P: float,
    f_P: np.ndarray,
    sigma_tilde: np.ndarray | float,
    f_D: np.ndarray,
    salience: np.ndarray | None = None,
) -> np.ndarray | float:
    """Salience-weighted Cauchy alignment score."""
    phi_str = 100.0 / (1.0 + ((sigma_P - sigma_tilde) / ABV_SCALE) ** 2)
    phi_flavors = 100.0 / (1.0 + ((f_P - f_D) / FLAVOR_SCALE) ** 2)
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
    """Composite drink utility U(D, P), applying R_D exclusively to non-negative utility."""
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
    """Compute composite score U(D, P) and component metrics for a single drink D."""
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
    intensity = cache.intensity[ing_idx]
    liquid = cache.liquid[ing_idx]
    q_bar = cache.median_ml[ing_idx]
    q_low = cache.q25_ml[ing_idx]
    q_high = cache.q75_ml[ing_idx]
    is_spirit = cache.is_spirit[ing_idx]
    is_mixer = cache.is_mixer[ing_idx]

    A_D = int(np.sum(q))
    L_D = float(np.sum(q * liquid))
    sigma_tilde = float(np.sum(sigma * q * liquid) / L_D) if L_D > 0 else 0.0

    w_mat, wf_mat = palate_flavor_weights(q, intensity, q_bar, cache.flavors[ing_idx])
    f_D = _safe_div(np.sum(wf_mat, axis=0), np.sum(w_mat, axis=0))

    R_D = float(
        _drink_pour_realism(
            q[:, None], q_bar, q_low, q_high, is_spirit, is_mixer,
            int(np.sum(is_spirit)), float(np.sum(q[is_spirit])), n,
        )[0]
    )

    if n == 1:
        C_D = C_min = C_eff = SINGLE_ING_COMPAT
        compat_util = 0.0
        gate = 1.0
    else:
        v = compat_volume_weight(q, intensity, q_bar, q_low)
        M_sub = cache.compat_matrix[np.ix_(ing_idx, ing_idx)]

        tri_i, tri_j = np.triu_indices(n, k=1)
        vv = v[tri_i] * v[tri_j]
        pair_vals = M_sub[tri_i, tri_j]
        vv_sum = float(np.sum(vv))
        C_D = float(np.sum(vv * pair_vals) / vv_sum) if vv_sum > 0 else float(np.mean(pair_vals))
        C_min = float(np.min(pair_vals))
        C_eff = (1.0 - COMPAT_MIN_MIX) * C_D + COMPAT_MIN_MIX * C_min

        M_zero = M_sub.copy()
        np.fill_diagonal(M_zero, 0.0)
        M_inf = M_sub.copy()
        np.fill_diagonal(M_inf, np.inf)

        V_sum = float(np.sum(v))
        c_i_marg = _safe_div(M_zero @ v, V_sum - v, np.sum(M_zero, axis=1) / float(n - 1))
        c_i_min = np.min(M_inf, axis=1)
        c_i_eff = (1.0 - COMPAT_MIN_MIX) * c_i_marg + COMPAT_MIN_MIX * c_i_min

        g_i = asymmetric_compat_score(c_i_eff, c_i_min, cache.row_means[ing_idx], cache.global_mean)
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
    Evaluate every feasible candidate s* across integer pours q_min <= q* <= q_max
    in a single vectorized pass over the valid candidate-pour grid.
    """
    cache = _get_catalog(ing_df, compat_df, _cache)
    base_names = list(current_ingredients.keys())
    n_base = len(base_names)
    n_total_new = n_base + 1
    n_catalog = len(cache.names)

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
        cand_valid &= cache.sigma <= MOCKTAIL_ABV_EPS

    valid_cands = np.flatnonzero(cand_valid)
    if len(valid_cands) == 0:
        return []

    if n_base > 0:
        base_q = np.array([current_ingredients[name] for name in base_names], dtype=float)
        base_qbar = cache.median_ml[base_idx]
        base_qlow = cache.q25_ml[base_idx]
        base_qhigh = cache.q75_ml[base_idx]
        base_is_spirit = cache.is_spirit[base_idx]
        base_is_mixer = cache.is_mixer[base_idx]

        n_base_spirits = int(np.sum(base_is_spirit))
        V_base_spirit = float(np.sum(base_q[base_is_spirit]))
        R_base_non_spirit = float(
            _drink_pour_realism(
                base_q[:, None], base_qbar, base_qlow, base_qhigh,
                base_is_spirit, base_is_mixer, n_base_spirits, V_base_spirit, n_total_new,
            )[0]
        )

        base_w_mat, base_wf_mat = palate_flavor_weights(
            base_q, cache.intensity[base_idx], base_qbar, cache.flavors[base_idx]
        )
        W_base_vec = np.sum(base_w_mat, axis=0)
        F_base_vec = np.sum(base_wf_mat, axis=0)

        base_v = compat_volume_weight(base_q, cache.intensity[base_idx], base_qbar, base_qlow)
        V_base_sum = float(np.sum(base_v))
        base_V_other = V_base_sum - base_v

        base_ql = base_q * cache.liquid[base_idx]
        L_base = float(np.sum(base_ql))
        S_base = float(np.sum(cache.sigma[base_idx] * base_ql))

        M_base = cache.compat_matrix[np.ix_(base_idx, base_idx)]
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
            N_base = D_base = 0.0
            base_min_pair = np.inf
            base_min_other = np.full(n_base, np.inf, dtype=float)

        M_base_to_all = cache.compat_matrix[base_idx, :]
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

    g_cidx = cache.cand_idx_flat
    g_q = cache.q_flat
    g_vstar = cache.v_star_flat

    # 1. Flavor & ABV alignment
    f_new = _safe_div(
        F_base_vec[None, :] + cache.wf_star_mat_flat,
        W_base_vec[None, :] + cache.w_star_mat_flat,
    )
    sigma_tilde = _safe_div(
        S_base + cache.sigma_q_liquid_flat,
        L_base + cache.q_liquid_flat,
    )
    S_align = _alignment_score(sigma_P, f_P[None, :], sigma_tilde, f_new, salience=salience)

    # 2. Context-aware pour realism
    R_cand = cache.non_spirit_base_factor_flat
    hb_w = _highball_weight(n_total_new)
    if V_base_spirit > 0.0 and hb_w > 0.0 and np.any(cache.is_mixer_flat):
        R_cand = R_cand.copy()
        mx_mask = cache.is_mixer_flat
        mx_idx = g_cidx[mx_mask]
        mx_med = cache.median_ml[mx_idx]
        eff_high_mx = _highball_upper_bound(mx_med, cache.q75_ml[mx_idx], V_base_spirit, hb_w)
        R_cand[mx_mask] = pour_realism_factor(
            g_q[mx_mask], mx_med, cache.q25_ml[mx_idx], eff_high_mx, ALPHA * mx_med,
            INNER_BETA_MIXER, UNDERSIZE_BETA_MIXER, OVERSIZE_BETA_MIXER,
        )

    R_new = R_base_non_spirit * R_cand
    sp_mask = cache.is_spirit_flat
    if not mocktail_mode and np.any(sp_mask):
        q_sp = g_q[sp_mask]
        n_spirits_new = n_base_spirits + 1
        if n_base > 0:
            base_q_grid = np.broadcast_to(base_q[:, None], (n_base, len(q_sp)))
            R_base_part: np.ndarray | float = _drink_pour_realism(
                base_q_grid, base_qbar, base_qlow, base_qhigh,
                base_is_spirit, base_is_mixer, n_spirits_new, V_base_spirit + q_sp, n_total_new,
            )
        else:
            R_base_part = 1.0

        sp_idx = g_cidx[sp_mask]
        sp_med = cache.median_ml[sp_idx]
        eff_low_sp, eff_med_sp, eff_high_sp, inner_b_sp = _split_base_bands(
            sp_med, cache.q25_ml[sp_idx], cache.q75_ml[sp_idx], n_spirits_new
        )
        R_cand_sp = pour_realism_factor(
            q_sp, eff_med_sp, eff_low_sp, eff_high_sp, ALPHA * sp_med,
            inner_b_sp, UNDERSIZE_BETA, OVERSIZE_BETA,
        )
        R_new[sp_mask] = R_base_part * R_cand_sp

    # 3. Compatibility & clash gate
    if n_base == 0:
        c_marg_all = np.full(n_catalog, SINGLE_ING_COMPAT)
        c_min_all = np.full(n_catalog, SINGLE_ING_COMPAT)
        c_eff_marg_all = np.full(n_catalog, SINGLE_ING_COMPAT)
        compat_util = np.zeros_like(g_q)
        gate_new = np.ones_like(g_q)
    else:
        c_marg_all = (B_all / V_base_sum) if V_base_sum > 0.0 else Mean_compat_all
        c_min_all = Min_compat_all
        c_eff_marg_all = (1.0 - COMPAT_MIN_MIX) * c_marg_all + COMPAT_MIN_MIX * c_min_all
        g_star_all = asymmetric_compat_score(c_eff_marg_all, c_min_all, cache.row_means, cache.global_mean)

        mean_b_fallback_all = (base_M_row_sum[:, None] + M_base_to_all) / float(n_base)
        c_b_min_all = np.minimum(base_min_other[:, None], M_base_to_all)

        m_b_grid = M_base_to_all[:, g_cidx]
        c_b_marg = _safe_div(
            base_M_sum[:, None] + m_b_grid * g_vstar[None, :],
            base_V_other[:, None] + g_vstar[None, :],
            mean_b_fallback_all[:, g_cidx],
        )
        c_b_min = c_b_min_all[:, g_cidx]
        c_b_eff = (1.0 - COMPAT_MIN_MIX) * c_b_marg + COMPAT_MIN_MIX * c_b_min
        g_b = asymmetric_compat_score(c_b_eff, c_b_min, cache.row_means[base_idx, None], cache.global_mean)

        V_new_sum = V_base_sum + g_vstar
        compat_util = _safe_div(
            np.sum(base_v[:, None] * g_b, axis=0) + g_vstar * g_star_all[g_cidx],
            V_new_sum,
            (np.sum(g_b, axis=0) + g_star_all[g_cidx]) / float(n_total_new),
        )
        gate_new = compatibility_gate(
            np.minimum(np.min(c_b_eff, axis=0), c_eff_marg_all[g_cidx]),
            np.minimum(base_min_pair, c_min_all[g_cidx]),
        )

    U = _composite_score(R_new, gate_new, S_align, compat_util)

    # Select optimal pour per candidate and compute diagnostic C_D only for winners
    results = []
    for idx in valid_cands:
        s0 = int(cache.offsets[idx])
        best = s0 + int(np.argmax(U[s0 : int(cache.offsets[idx + 1])]))

        if n_base == 0:
            c_drink = SINGLE_ING_COMPAT
        else:
            v_best = float(g_vstar[best])
            denom = D_base + v_best * V_base_sum
            c_drink = (N_base + v_best * float(B_all[idx])) / denom if denom > 0.0 else SINGLE_ING_COMPAT

        results.append({
            "ingredient": cache.names[idx],
            "optimal_amount_ml": int(g_q[best]),
            "q_min_ml": int(cache.q_mins[idx]),
            "q_max_ml": int(cache.q_maxs[idx]),
            "score": float(U[best]),
            "compatibility": float(c_drink),
            "marginal_compatibility": float(c_marg_all[idx]),
            "min_compatibility": float(c_min_all[idx]),
            "effective_compatibility": float(c_eff_marg_all[idx]),
            "compat_utility": float(compat_util[best]),
            "oversize_factor": float(R_new[best]),
            "resulting_strength": float(sigma_tilde[best]),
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