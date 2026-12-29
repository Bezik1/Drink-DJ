"""
Cocktail Formulation Optimiser — Wide-Testing & Validation Suite (Version 17).

Fixes over previous tester:
  1. Exact Flavor-Blend Parity in `drink_profile_as_preference()`:
     - Calls `opt.blend_flavors(flavors, w_flv)` when available instead of computing an
       unboosted weighted average, eliminating the systematic citrus under-pouring and
       LOO mismatch caused by PALATE_BOOST_VEC divergence.
  2. Synchronized Compatibility Weighting in `compute_candidate_c_eff()`:
     - Uses `opt.compat_volume_weight()` (or `COMPAT_VOL_EXP`) when available.
  3. Accurate Base-Spirit Seed Selection in Test 3:
     - Uses `opt.is_base_spirit_scalar(abv, q_bar)` so 2 ml bitters (e.g., Angostura
       Bitters in Old Fashioned) are no longer selected over Whiskey as the "base spirit".
  4. Unbiased Preference Sensitivity Bases in Test 4:
     - Evaluates each flavor sweep over a balanced pool of both citrus-forward bases
       (Spirit + Lime) and neutral sweet bases (Spirit + Simple Syrup), removing the
       sourness saturation artifact when Lime Juice is already in the glass.
  5. Complete Score Consistency Audit in Test 7:
     - Audits BOTH top compatible recommendations AND bottom vetoed/clashing candidates
       so veto-branch parity between `evaluate_drink()` and `find_best_additions()` is
       explicitly verified.
  6. Custom Catalog File Support & Schema Guards:
     - Supports `--ingredients` and `--compat` CLI overrides (e.g., `ingredients_5.csv`
       and `compatibility_matrix_5.csv`), handles boolean `liquid` columns explicitly,
       and verifies ingredient/matrix index alignment in Test 1.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd

# ==============================================================================
# CONFIGURATION & CURATED BENCHMARK DRINKS
# ==============================================================================

RANDOM_SEED = 42
NOISE_TRIALS = 3
NOISE_FLAVOR = 1          # +/- 1 flavor unit noise
NOISE_ABV = 0.03          # +/- 3% ABV noise
RANDOM_STRESS_TRIALS = 40
SPARSE_ZERO_MIN = 4       # Realistic sparse user preferences: 4..6 zeroed flavor axes
SPARSE_ZERO_MAX = 6

POPULAR_DRINKS: dict[str, dict[str, int]] = {
    "Margarita":            {"Tequila": 50, "Triple Sec": 20, "Lime Juice": 25},
    "Daiquiri":             {"Rum": 60, "Lime Juice": 25, "Simple Syrup": 15},
    "Mojito":               {"Rum": 50, "Lime Juice": 25, "Simple Syrup": 15, "Mint": 4, "Club Soda": 60},
    "Moscow Mule":          {"Vodka": 50, "Ginger Beer": 120, "Lime Juice": 15},
    "Dark 'n' Stormy":      {"Rum": 60, "Ginger Beer": 100, "Lime Juice": 15},
    "Gin & Tonic":          {"Gin": 50, "Tonic Water": 120, "Lime Juice": 10},
    "Tom Collins":          {"Gin": 50, "Lemon Juice": 25, "Simple Syrup": 15, "Club Soda": 80},
    "Whiskey Sour":         {"Whiskey": 50, "Lemon Juice": 25, "Simple Syrup": 15},
    "Cosmopolitan":         {"Vodka": 45, "Triple Sec": 15, "Cranberry Juice": 30, "Lime Juice": 15},
    "Negroni":              {"Gin": 30, "Campari": 30, "Sweet Vermouth": 30},
    "Old Fashioned":        {"Whiskey": 60, "Simple Syrup": 10, "Angostura Bitters": 2},
    "Paloma":               {"Tequila": 50, "Grapefruit Juice": 90, "Lime Juice": 15, "Club Soda": 45},
    "Pina Colada":          {"Rum": 50, "Pineapple Juice": 90, "Coconut Cream": 30},
    "Screwdriver":          {"Vodka": 50, "Orange Juice": 120},
    "Tequila Sunrise":      {"Tequila": 45, "Orange Juice": 90, "Grenadine": 15},
    "Gimlet":               {"Gin": 60, "Lime Juice": 25, "Simple Syrup": 15},
    "Cuba Libre":           {"Rum": 50, "Cola": 120, "Lime Juice": 15},
    "Long Island Iced Tea": {
        "Vodka": 15, "Gin": 15, "Rum": 15, "Tequila": 15,
        "Triple Sec": 15, "Sour Mix": 30, "Cola": 60,
    },
}

INGREDIENT_ALIASES: dict[str, list[str]] = {
    "Rum":               ["White Rum", "Light Rum", "Dark Rum", "Gold Rum", "Spiced Rum"],
    "Whiskey":           ["Bourbon", "Rye Whiskey", "Scotch", "Blended Whiskey", "Irish Whiskey"],
    "Tequila":           ["Blanco Tequila", "Silver Tequila", "Reposado Tequila"],
    "Triple Sec":        ["Cointreau", "Orange Curacao", "Curacao"],
    "Simple Syrup":      ["Sugar Syrup", "Rich Simple Syrup", "Sugar"],
    "Club Soda":         ["Soda Water", "Sparkling Water", "Carbonated Water"],
    "Cola":              ["Coca-Cola", "Coke"],
    "Mint":              ["Mint Leaves", "Fresh Mint", "Mint Sprig"],
    "Coconut Cream":     ["Cream of Coconut", "Coconut Milk"],
    "Angostura Bitters": ["Aromatic Bitters", "Bitters"],
    "Sour Mix":          ["Sweet and Sour Mix", "Sweet & Sour Mix"],
}


# ==============================================================================
# MODULE LOADING & HELPERS
# ==============================================================================

def load_optimiser_module(base_dir: Path, explicit_path: str | None = None) -> tuple[ModuleType, Path]:
    if explicit_path:
        path = Path(explicit_path)
        if not path.is_absolute():
            path = base_dir / path
    else:
        candidates = [
            "optimiser.py",
            "optimiser_v17.py",
            "optimiser_v16.py",
            "optimiser_v15.py",
            "optimiser_v14.py",
            "optimiser_v13.py",
            "optimiser_v12.py",
        ]
        path = None
        for name in candidates:
            p = base_dir / name
            if p.exists():
                path = p
                break
        if path is None:
            raise FileNotFoundError(f"Could not find optimiser script in {base_dir}")

    spec = importlib.util.spec_from_file_location("cocktail_optimiser", str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to import optimiser from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cocktail_optimiser"] = mod
    spec.loader.exec_module(mod)
    return mod, path


def load_catalog_data(
    opt: ModuleType,
    base_dir: Path,
    ingredients_file: str | None = None,
    compat_file: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, str, str]:
    """Load catalog CSVs via opt.load_data(), supporting custom filenames (e.g., *_5.csv)."""
    orig_ing = getattr(opt, "INGREDIENTS_FILE", "ingredients.csv")
    orig_compat = getattr(opt, "COMPATIBILITY_FILE", "compatibility_matrix.csv")

    chosen_ing = ingredients_file or orig_ing
    if ingredients_file is None and not (base_dir / chosen_ing).exists() and (base_dir / "ingredients_5.csv").exists():
        chosen_ing = "ingredients_5.csv"

    chosen_compat = compat_file or orig_compat
    if compat_file is None and not (base_dir / chosen_compat).exists() and (base_dir / "compatibility_matrix_5.csv").exists():
        chosen_compat = "compatibility_matrix_5.csv"

    try:
        opt.INGREDIENTS_FILE = chosen_ing
        opt.COMPATIBILITY_FILE = chosen_compat
        ing_df, compat_df = opt.load_data(base_dir)
    finally:
        opt.INGREDIENTS_FILE = orig_ing
        opt.COMPATIBILITY_FILE = orig_compat

    return ing_df, compat_df, chosen_ing, chosen_compat


def resolve_recipe(
    recipe: dict[str, int],
    ing_index: pd.Index,
) -> tuple[dict[str, int] | None, list[str]]:
    lower_map = {str(name).strip().lower(): str(name) for name in ing_index}
    resolved: dict[str, int] = {}
    missing: list[str] = []

    for raw_name, amt in recipe.items():
        key = raw_name.strip().lower()
        found = lower_map.get(key)
        if found is None:
            for alias in INGREDIENT_ALIASES.get(raw_name, []):
                found = lower_map.get(alias.strip().lower())
                if found is not None:
                    break
        if found is None:
            missing.append(raw_name)
        else:
            resolved[found] = resolved.get(found, 0) + int(amt)

    if missing or len(resolved) < 2:
        return None, missing
    return resolved, []


def drink_profile_as_preference(
    opt: ModuleType,
    recipe: dict[str, int],
    ing_df: pd.DataFrame,
    flavor_cols: list[str],
    rng: np.random.Generator | None = None,
    flavor_noise: int = 0,
    abv_noise: float = 0.0,
) -> dict:
    """Derive ground-truth preference profile using the optimiser's exact flavor blending."""
    names = list(recipe.keys())
    q = np.array([recipe[n] for n in names], dtype=float)
    sub = ing_df.loc[names]

    sigma = sub["alcoholic_strength"].to_numpy(dtype=float)
    flavors = sub[flavor_cols].to_numpy(dtype=float)
    intensity = sub["intensity"].to_numpy(dtype=float)
    liquid = sub["liquid"].to_numpy(dtype=float)
    q_bar = sub["median_amount_ml"].to_numpy(dtype=float)

    flavor_weight_fn = getattr(opt, "flavor_weight", None)
    if callable(flavor_weight_fn):
        w_flv = np.asarray(flavor_weight_fn(q, intensity, q_bar), dtype=float)
    else:
        w_flv = q * intensity

    L_D = float(np.sum(q * liquid))
    abv = float(np.sum(sigma * q * liquid) / L_D) if L_D > 0 else 0.0

    # Match optimiser's palate-weighted blend_flavors() when exposed
    blend_fn = getattr(opt, "blend_flavors", None)
    if callable(blend_fn):
        f_D = np.asarray(blend_fn(flavors, w_flv), dtype=float)
    else:
        W_D = float(np.sum(w_flv))
        f_D = (flavors * w_flv[:, None]).sum(axis=0) / W_D if W_D > 0 else np.zeros(len(flavor_cols), dtype=float)

    if rng is not None and abv_noise > 0:
        abv = float(np.clip(abv + rng.uniform(-abv_noise, abv_noise), 0.0, 1.0))

    pref: dict[str, float | int] = {"alcoholic_strength": round(abv, 4)}
    for k, val in zip(flavor_cols, f_D):
        int_val = int(round(float(val)))
        if rng is not None and flavor_noise > 0:
            int_val += int(rng.integers(-flavor_noise, flavor_noise + 1))
        pref[k] = int(np.clip(int_val, 0, 10))
    return pref


def compute_candidate_c_eff(
    opt: ModuleType,
    base_recipe: dict[str, int],
    cand_name: str,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> tuple[float, float, float]:
    base_names = list(base_recipe.keys())
    if not base_names:
        prior = float(getattr(opt, "SINGLE_ING_COMPAT", 0.50))
        return prior, prior, prior

    base_q = np.array([base_recipe[n] for n in base_names], dtype=float)
    sub = ing_df.loc[base_names]
    intensity = sub["intensity"].to_numpy(dtype=float)
    q_bar = sub["median_amount_ml"].to_numpy(dtype=float)

    compat_vol_fn = getattr(opt, "compat_volume_weight", None)
    if callable(compat_vol_fn):
        v = np.asarray(compat_vol_fn(base_q, intensity, q_bar), dtype=float)
    else:
        vol_exp = float(getattr(opt, "COMPAT_VOL_EXP", 1.0))
        v = np.maximum(intensity, 0.0) * np.minimum(1.0, np.maximum(0.0, base_q / q_bar) ** vol_exp)

    m_vals = compat_df.loc[base_names, cand_name].to_numpy(dtype=float)
    v_sum = float(np.sum(v))
    c_marg = float(np.sum(v * m_vals) / v_sum) if v_sum > 0 else float(np.mean(m_vals))
    c_min = float(np.min(m_vals))
    min_mix = float(getattr(opt, "COMPAT_MIN_MIX", 0.35))
    c_eff = (1.0 - min_mix) * c_marg + min_mix * c_min
    return c_marg, c_min, c_eff


def _select_base_spirit_seed(
    opt: ModuleType,
    full_recipe: dict[str, int],
    ing_df: pd.DataFrame,
) -> str:
    """Pick the primary full-pour base spirit (excluding bitters/rinses like Angostura Bitters)."""
    is_spirit_fn = getattr(opt, "is_base_spirit_scalar", None)
    spirit_candidates = []
    for k in full_recipe:
        abv = float(ing_df.loc[k, "alcoholic_strength"])
        q_bar = float(ing_df.loc[k, "median_amount_ml"])
        if callable(is_spirit_fn):
            qualifies = bool(is_spirit_fn(abv, q_bar))
        else:
            qualifies = (abv >= 0.30) and (q_bar >= 30.0)
        if qualifies:
            spirit_candidates.append(k)

    pool = spirit_candidates if spirit_candidates else list(full_recipe.keys())
    return max(
        pool,
        key=lambda k: (full_recipe[k], float(ing_df.loc[k, "alcoholic_strength"])),
    )


def try_load_extra_drinks_from_csv(
    csv_path: Path,
    ing_df: pd.DataFrame,
    max_drinks: int = 80,
    rng: np.random.Generator | None = None,
) -> dict[str, dict[str, int]]:
    """
    Loader for drinks.csv supporting BOTH:
      1. JSON-array schema (e.g., columns: drink_id, name, rating, ingredients)
      2. Long-format schema (e.g., columns: drink_name, ingredient, amount_ml)
    """
    if not csv_path.exists():
        return {}
    try:
        df = pd.read_csv(csv_path)
    except Exception:
        return {}

    cols_lower = {c.lower().strip(): c for c in df.columns}
    lower_map = {str(name).strip().lower(): str(name) for name in ing_df.index}
    grouped: dict[str, dict[str, int]] = {}

    if "ingredients" in cols_lower:
        ing_col = cols_lower["ingredients"]
        name_col = next((cols_lower[k] for k in ["name", "drink", "drink_name", "cocktail"] if k in cols_lower), None)
        for idx, row in df.iterrows():
            raw = row.get(ing_col)
            if not isinstance(raw, str) or not raw.strip():
                continue
            try:
                items = json.loads(raw)
            except Exception:
                continue
            if not isinstance(items, list):
                continue
            recipe: dict[str, int] = {}
            valid = True
            for it in items:
                if not isinstance(it, dict):
                    valid = False
                    break
                ing_raw = str(it.get("name", "")).strip().lower()
                if ing_raw not in lower_map:
                    valid = False
                    break
                try:
                    amt = int(round(float(it.get("amount", 0))))
                except Exception:
                    valid = False
                    break
                if amt <= 0:
                    valid = False
                    break
                canon = lower_map[ing_raw]
                recipe[canon] = recipe.get(canon, 0) + amt
            if valid and 2 <= len(recipe) <= 7:
                d_name = str(row[name_col]).strip() if name_col and pd.notna(row.get(name_col)) else f"Drink_{idx}"
                if d_name not in grouped:
                    grouped[d_name] = recipe
    else:
        drink_col = next((cols_lower[k] for k in ["drink", "drink_name", "cocktail", "recipe", "name"] if k in cols_lower), None)
        ing_col = next((cols_lower[k] for k in ["ingredient", "ingredient_name"] if k in cols_lower), None)
        amt_col = next((cols_lower[k] for k in ["amount_ml", "amount", "quantity_ml", "quantity", "ml"] if k in cols_lower), None)
        if not (drink_col and ing_col and amt_col):
            return {}
        for d_name, grp in df.groupby(drink_col):
            recipe = {}
            valid = True
            for _, row in grp.iterrows():
                ing_raw = str(row[ing_col]).strip().lower()
                if ing_raw not in lower_map:
                    valid = False
                    break
                try:
                    amt = int(round(float(row[amt_col])))
                except Exception:
                    valid = False
                    break
                if amt <= 0:
                    valid = False
                    break
                canon = lower_map[ing_raw]
                recipe[canon] = recipe.get(canon, 0) + amt
            if valid and 2 <= len(recipe) <= 8:
                grouped[str(d_name)] = recipe

    if len(grouped) > max_drinks and rng is not None:
        chosen_keys = rng.choice(list(grouped.keys()), size=max_drinks, replace=False)
        grouped = {str(k): grouped[str(k)] for k in chosen_keys}
    return grouped


def print_banner(title: str) -> None:
    print("\n" + "=" * 88)
    print(f"  {title}")
    print("=" * 88)


# ==============================================================================
# TEST 1: DATA & COMPATIBILITY MATRIX AUDIT
# ==============================================================================

def run_data_audit(opt: ModuleType, ing_df: pd.DataFrame, compat_df: pd.DataFrame) -> None:
    print_banner("TEST 1: INGREDIENT & COMPATIBILITY MATRIX SANITY AUDIT")

    M = compat_df.to_numpy(dtype=float)
    n = M.shape[0]
    off_diag_mask = ~np.eye(n, dtype=bool)
    off_vals = M[off_diag_mask]

    max_asym = float(np.max(np.abs(M - M.T)))
    nan_count = int(np.isnan(M).sum())
    out_of_bounds = int(((M < 0.0) | (M > 1.0)).sum())
    diag_vals = np.diag(M)
    zero_frac = float(np.mean(off_vals <= 1e-12))

    tau = float(getattr(opt, "COMPAT_TAU", 0.45))
    below_tau_frac = float(np.mean(off_vals < tau))

    print(f"Ingredients loaded: {len(ing_df)} | Matrix shape: {M.shape}")
    print(f"NaN entries: {nan_count} | Out-of-[0,1] entries: {out_of_bounds} | Max asymmetry |M - M^T|: {max_asym:.6f}")
    print(f"Diagonal min/max: [{diag_vals.min():.3f}, {diag_vals.max():.3f}]")
    print(
        f"Off-diagonal stats: min={off_vals.min():.3f}, median={np.median(off_vals):.3f}, "
        f"mean={off_vals.mean():.3f}, p90={np.percentile(off_vals, 90):.3f}, max={off_vals.max():.3f}"
    )
    print(f"Zero pairs: {zero_frac * 100:.1f}% | Pairs below COMPAT_TAU ({tau:.2f}): {below_tau_frac * 100:.1f}%")
    if "q25_ml" in ing_df.columns and "q75_ml" in ing_df.columns:
        ratio_hi = ing_df["q75_ml"] / np.maximum(ing_df["median_amount_ml"], 1e-6)
        print(
            f"Pour deadzone bands [q25_ml, q75_ml] loaded | "
            f"median q75/q50={ratio_hi.median():.2f}x, max q75/q50={ratio_hi.max():.2f}x"
        )

    row_means = np.array([M[i, np.arange(n) != i].mean() for i in range(n)])
    row_medians = np.array([np.median(M[i, np.arange(n) != i]) for i in range(n)])
    names = compat_df.index.to_numpy()

    top_hubs = np.argsort(row_means)[::-1][:5]
    dead_items = np.argsort(row_means)[:5]
    print("\nHighest mean-compatibility ingredients (potential universal hubs):")
    for idx in top_hubs:
        print(f"  - {names[idx]:<28} mean={row_means[idx]:.3f}  median={row_medians[idx]:.3f}")
    print("Lowest mean-compatibility ingredients (frequently vetoed):")
    for idx in dead_items:
        print(f"  - {names[idx]:<28} mean={row_means[idx]:.3f}  median={row_medians[idx]:.3f}")

    issues = []
    if not compat_df.index.equals(compat_df.columns):
        issues.append("Compatibility matrix row index and column headers do not match in order/labels")
    if not ing_df.index.equals(compat_df.index):
        issues.append("Ingredient index and compatibility matrix index do not match in order/labels")
    bad_med = ing_df[ing_df["median_amount_ml"] <= 0]
    if len(bad_med):
        issues.append(f"median_amount_ml <= 0: {bad_med.index.tolist()[:8]}")
    if "q25_ml" in ing_df.columns and "q75_ml" in ing_df.columns:
        inv_band = ing_df[(ing_df["q25_ml"] > ing_df["median_amount_ml"]) | (ing_df["q75_ml"] < ing_df["median_amount_ml"])]
        if len(inv_band):
            issues.append(f"Inverted pour band (q25 > med or q75 < med): {inv_band.index.tolist()[:8]}")
    huge_nonliq = ing_df[(~ing_df["liquid"].astype(bool)) & (ing_df["median_amount_ml"] > 50)]
    if len(huge_nonliq):
        issues.append(
            "Non-liquid with median_amount_ml > 50 ml: "
            + ", ".join(f"{k} ({v:.0f})" for k, v in huge_nonliq["median_amount_ml"].items())
        )
    bad_int = ing_df[ing_df["intensity"] <= 0]
    if len(bad_int):
        issues.append(f"intensity <= 0: {bad_int.index.tolist()[:8]}")
    bad_abv = ing_df[(ing_df["alcoholic_strength"] < 0) | (ing_df["alcoholic_strength"] > 1)]
    if len(bad_abv):
        issues.append(f"alcoholic_strength outside [0,1]: {bad_abv.index.tolist()[:8]}")

    if issues:
        print("\n[!] Attribute warnings found in ingredients CSV:")
        for msg in issues:
            print(f"  * {msg}")
    else:
        print("\n[OK] All ingredient attribute sanity checks passed.")


# ==============================================================================
# TEST 2: LEAVE-ONE-OUT (LOO) RECOVERY
# ==============================================================================

def run_loo_test(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    label: str,
    rng: np.random.Generator | None = None,
    flavor_noise: int = 0,
    abv_noise: float = 0.0,
    trials_per_holdout: int = 1,
    verbose: bool = True,
) -> pd.DataFrame:
    print_banner(f"TEST 2: LEAVE-ONE-OUT RECOVERY — {label}")

    flavor_cols = list(opt.FLAVOR_COLS)
    n_all = len(ing_df)
    rows = []

    for drink_name, full_recipe in drinks.items():
        if len(full_recipe) < 2:
            continue
        for holdout_ing, true_ml in full_recipe.items():
            partial_recipe = {k: v for k, v in full_recipe.items() if k != holdout_ing}
            for trial in range(trials_per_holdout):
                pref = drink_profile_as_preference(
                    opt,
                    full_recipe,
                    ing_df,
                    flavor_cols,
                    rng=rng if (flavor_noise > 0 or abv_noise > 0) else None,
                    flavor_noise=flavor_noise,
                    abv_noise=abv_noise,
                )
                base_metrics = opt.evaluate_drink(partial_recipe, pref, ing_df, compat_df)
                ranked = opt.find_best_additions(
                    partial_recipe, pref, ing_df, compat_df, top_n=n_all
                )

                top1 = ranked[0]
                match_idx = next(i for i, r in enumerate(ranked) if r["ingredient"] == holdout_ing)
                match = ranked[match_idx]
                rank = match_idx + 1

                c_eff_true = match.get("effective_compatibility")
                if c_eff_true is None:
                    _, _, c_eff_true = compute_candidate_c_eff(
                        opt, partial_recipe, holdout_ing, ing_df, compat_df
                    )

                rows.append({
                    "drink": drink_name,
                    "n_ingredients": len(full_recipe),
                    "holdout": holdout_ing,
                    "true_ml": true_ml,
                    "pred_ml": match["optimal_amount_ml"],
                    "ml_abs_err": abs(match["optimal_amount_ml"] - true_ml),
                    "ml_rel_err": abs(match["optimal_amount_ml"] - true_ml) / max(1, true_ml),
                    "rank": rank,
                    "total_candidates": len(ranked),
                    "percentile": 100.0 * (1.0 - (rank - 1) / max(1, len(ranked) - 1)),
                    "delta_true": match["score"] - base_metrics["score"],
                    "score_gap_to_top1": top1["score"] - match["score"],
                    "compat_true": match["compatibility"],
                    "c_eff_true": float(c_eff_true),
                    "top1_ing": top1["ingredient"],
                    "top1_ml": top1["optimal_amount_ml"],
                    "top1_compat": top1["compatibility"],
                    "hit_qmin": match["optimal_amount_ml"] == match["q_min_ml"],
                    "hit_qmax": match["optimal_amount_ml"] == match["q_max_ml"],
                    "trial": trial,
                })

    res_df = pd.DataFrame(rows)
    if res_df.empty:
        print("No valid drinks to test.")
        return res_df

    ranks = res_df["rank"].to_numpy(dtype=float)
    hit1 = float(np.mean(ranks <= 1)) * 100
    hit3 = float(np.mean(ranks <= 3)) * 100
    hit5 = float(np.mean(ranks <= 5)) * 100
    hit10 = float(np.mean(ranks <= 10)) * 100
    hit20 = float(np.mean(ranks <= 20)) * 100
    mrr = float(np.mean(1.0 / ranks))
    med_rank = float(np.median(ranks))
    mean_rank = float(np.mean(ranks))
    pos_delta = float(np.mean(res_df["delta_true"] > 0)) * 100
    med_ml_err = float(res_df["ml_abs_err"].median())
    med_rel_err = float(res_df["ml_rel_err"].median()) * 100

    print(f"Evaluated {len(res_df)} holdout cases across {res_df['drink'].nunique()} drinks ({n_all} total ingredients in DB):")
    print(
        f"  Hit@1: {hit1:5.1f}% | Hit@3: {hit3:5.1f}% | Hit@5: {hit5:5.1f}% | "
        f"Hit@10: {hit10:5.1f}% | Hit@20: {hit20:5.1f}%"
    )
    print(
        f"  MRR: {mrr:.4f} | Median Rank: {med_rank:.1f} | Mean Rank: {mean_rank:.1f} | "
        f"Positive Delta Rate: {pos_delta:.1f}%"
    )
    print(
        f"  Quantity Accuracy (on true ingredient): Median Abs Error = {med_ml_err:.1f} ml "
        f"(Median Rel Error = {med_rel_err:.1f}%)"
    )

    if verbose and trials_per_holdout == 1:
        print("\nPer-Holdout Breakdown (sorted by Drink):")
        hdr = (
            f"{'Drink':<20} {'Missing':<20} {'Rank':>5} {'True':>5} {'Pred':>5} "
            f"{'Gap#1':>7} {'C_D':>6} {'C_eff':>6}  {'#1 Recommended'}"
        )
        print(hdr)
        print("-" * len(hdr))
        for _, r in res_df.iterrows():
            mark = " *" if r["rank"] <= 5 else (" !" if r["rank"] > 30 else "")
            print(
                f"{r['drink'][:20]:<20} {r['holdout'][:20]:<20} {int(r['rank']):>5d} "
                f"{int(r['true_ml']):>4d}m {int(r['pred_ml']):>4d}m "
                f"{r['score_gap_to_top1']:>7.2f} {r['compat_true']:>6.3f} {r['c_eff_true']:>6.3f}  "
                f"{r['top1_ing'][:22]} ({int(r['top1_ml'])}ml){mark}"
            )
        print("  (* = Top-5 hit, ! = Rank > 30)")

    worst = res_df.groupby(["drink", "holdout"], as_index=False).agg(
        mean_rank=("rank", "mean"),
        compat=("compat_true", "mean"),
        c_eff=("c_eff_true", "mean"),
        gap=("score_gap_to_top1", "mean"),
        top1=("top1_ing", lambda s: s.mode().iloc[0]),
    ).sort_values("mean_rank", ascending=False).head(8)

    print("\nHardest Holdouts (worst average rank — check matrix/flavors for these):")
    for _, w in worst.iterrows():
        print(
            f"  - {w['drink']:<20} missing {w['holdout']:<20} | "
            f"avg rank {w['mean_rank']:6.1f} | C_D={w['compat']:.3f} C_eff={w['c_eff']:.3f} | "
            f"gap={w['gap']:6.2f} | beat by {w['top1']}"
        )

    return res_df


# ==============================================================================
# TEST 3: SINGLE-SPIRIT SEED (1-STEP & OPTIONAL 2-STEP LOOKAHEAD)
# ==============================================================================

def run_seed_completion_test(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> None:
    print_banner("TEST 3: SINGLE-INGREDIENT SEED COMPLETION (STARTING FROM BASE SPIRIT)")

    flavor_cols = list(opt.FLAVOR_COLS)
    n_all = len(ing_df)
    best_remaining_ranks = []
    mean_remaining_ranks = []

    hdr = f"{'Drink':<21} {'Seed':<18} {'Best Rem Rank':>13} {'Avg Rem Rank':>12}  {'Remaining Ingredient Ranks'}"
    print(hdr)
    print("-" * len(hdr))

    for drink_name, full_recipe in drinks.items():
        if len(full_recipe) < 3:
            continue
        seed_ing = _select_base_spirit_seed(opt, full_recipe, ing_df)
        seed_recipe = {seed_ing: full_recipe[seed_ing]}
        remaining = [k for k in full_recipe if k != seed_ing]

        pref = drink_profile_as_preference(opt, full_recipe, ing_df, flavor_cols)
        ranked = opt.find_best_additions(seed_recipe, pref, ing_df, compat_df, top_n=n_all)
        rank_map = {r["ingredient"]: i + 1 for i, r in enumerate(ranked)}

        rem_ranks = {k: rank_map[k] for k in remaining}
        best_r = min(rem_ranks.values())
        avg_r = float(np.mean(list(rem_ranks.values())))
        best_remaining_ranks.append(best_r)
        mean_remaining_ranks.append(avg_r)

        detail = ", ".join(f"{k}=#{v}" for k, v in sorted(rem_ranks.items(), key=lambda kv: kv[1]))
        print(f"{drink_name[:21]:<21} {seed_ing[:18]:<18} {best_r:>13d} {avg_r:>12.1f}  {detail}")

    if best_remaining_ranks:
        arr = np.array(best_remaining_ranks, dtype=float)
        print(
            f"\n1-Step Summary ({len(arr)} drinks >= 3 ingredients): "
            f"Best remaining in Top-5: {np.mean(arr <= 5)*100:.1f}% | "
            f"Top-10: {np.mean(arr <= 10)*100:.1f}% | "
            f"Median Best Rank: {np.median(arr):.1f} | "
            f"Median Avg Remaining Rank: {np.median(mean_remaining_ranks):.1f}"
        )

    lookahead_fn = getattr(opt, "find_best_additions_lookahead", None)
    if callable(lookahead_fn):
        la_top5 = 0
        la_top10 = 0
        la_total = 0
        for drink_name, full_recipe in drinks.items():
            if len(full_recipe) < 3:
                continue
            la_total += 1
            seed_ing = _select_base_spirit_seed(opt, full_recipe, ing_df)
            seed_recipe = {seed_ing: full_recipe[seed_ing]}
            remaining = set(full_recipe.keys()) - {seed_ing}
            pref = drink_profile_as_preference(opt, full_recipe, ing_df, flavor_cols)
            top10_la = lookahead_fn(seed_recipe, pref, ing_df, compat_df, top_n=10)
            la_names = [r["ingredient"] for r in top10_la]
            if any(x in remaining for x in la_names[:5]):
                la_top5 += 1
            if any(x in remaining for x in la_names[:10]):
                la_top10 += 1
        if la_total:
            print(
                f"2-Step Lookahead Summary ({la_total} drinks): "
                f"Best remaining in Top-5: {100.0 * la_top5 / la_total:.1f}% | "
                f"Top-10: {100.0 * la_top10 / la_total:.1f}%"
            )


# ==============================================================================
# TEST 4: PREFERENCE SENSITIVITY & MONOTONICITY SWEEP
# ==============================================================================

def run_preference_sensitivity_test(
    opt: ModuleType,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> None:
    print_banner("TEST 4: PREFERENCE SENSITIVITY & MONOTONICITY SWEEP")

    flavor_cols = list(opt.FLAVOR_COLS)
    # Balanced base pool: avoids saturating sourness (via Lime) or sweetness (via Simple Syrup)
    citrus_bases_raw = [
        {"Vodka": 45, "Lime Juice": 20},
        {"Gin": 45, "Lime Juice": 20},
        {"Rum": 45, "Lime Juice": 20},
    ]
    sweet_bases_raw = [
        {"Vodka": 45, "Simple Syrup": 15},
        {"Gin": 45, "Simple Syrup": 15},
        {"Rum": 45, "Simple Syrup": 15},
    ]

    citrus_bases = [r for b in citrus_bases_raw for r, _ in [resolve_recipe(b, ing_df.index)] if r]
    sweet_bases = [r for b in sweet_bases_raw for r, _ in [resolve_recipe(b, ing_df.index)] if r]
    all_bases = citrus_bases + sweet_bases
    if not all_bases:
        first_two = ing_df.index[:2].tolist()
        all_bases = [{first_two[0]: 45, first_two[1]: 20}]

    neutral_pref = {
        "alcoholic_strength": 0.15,
        **{k: 3 for k in flavor_cols},
    }

    print(
        "Sweeping each preference from LOW to HIGH while holding others fixed.\n"
        "Checks whether Top-5 recommended additions actually shift toward the requested attribute\n"
        "(uses neutral Spirit+Syrup bases for sourness, Spirit+Lime for sweetness, and both otherwise):\n"
    )
    hdr = f"{'Dimension':<20} {'Low Target':>10} {'High Target':>11} {'Avg Attr @Low':>14} {'Avg Attr @High':>15} {'Shift':>9}  {'Status'}"
    print(hdr)
    print("-" * len(hdr))

    for dim in flavor_cols:
        if dim == "sourness" and sweet_bases:
            dim_bases = sweet_bases
        elif dim == "sweetness" and citrus_bases:
            dim_bases = citrus_bases
        else:
            dim_bases = all_bases

        low_vals, high_vals = [], []
        for base in dim_bases:
            p_low = {**neutral_pref, dim: 0}
            p_high = {**neutral_pref, dim: 9}
            top_low = opt.find_best_additions(base, p_low, ing_df, compat_df, top_n=5)
            top_high = opt.find_best_additions(base, p_high, ing_df, compat_df, top_n=5)
            low_vals.extend(float(ing_df.loc[r["ingredient"], dim]) for r in top_low)
            high_vals.extend(float(ing_df.loc[r["ingredient"], dim]) for r in top_high)

        m_low = float(np.mean(low_vals))
        m_high = float(np.mean(high_vals))
        shift = m_high - m_low
        status = "OK" if shift >= 1.5 else ("WEAK" if shift > 0.2 else "FLAT/INVERTED [!]")
        print(f"{dim:<20} {'0':>10} {'9':>11} {m_low:>14.2f} {m_high:>15.2f} {shift:>+9.2f}  {status}")

    abv_low_res, abv_high_res = [], []
    for base in all_bases:
        p_low = {**neutral_pref, "alcoholic_strength": 0.05}
        p_high = {**neutral_pref, "alcoholic_strength": 0.35}
        top_low = opt.find_best_additions(base, p_low, ing_df, compat_df, top_n=5)
        top_high = opt.find_best_additions(base, p_high, ing_df, compat_df, top_n=5)
        abv_low_res.extend(r["resulting_strength"] * 100.0 for r in top_low)
        abv_high_res.extend(r["resulting_strength"] * 100.0 for r in top_high)

    m_low = float(np.mean(abv_low_res))
    m_high = float(np.mean(abv_high_res))
    shift = m_high - m_low
    status = "OK" if shift >= 4.0 else ("WEAK" if shift > 1.0 else "FLAT/INVERTED [!]")
    print(f"{'ABV (resulting %)':<20} {'5.0%':>10} {'35.0%':>11} {m_low:>13.1f}% {m_high:>14.1f}% {shift:>+8.1f}%  {status}")


# ==============================================================================
# TEST 5 & 6: STRESS TEST — QUANTITY REALISM, HUB BIAS & MARGINAL VETO INTEGRITY
# ==============================================================================

def _run_stress_pass(
    opt: ModuleType,
    base_pool: list[dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    rng: np.random.Generator,
    n_trials: int,
    sparse: bool,
    title: str,
) -> None:
    print_banner(title)

    flavor_cols = list(opt.FLAVOR_COLS)
    n_dims = len(flavor_cols)
    tau = float(getattr(opt, "COMPAT_TAU", 0.45))

    top5_counts: dict[str, int] = {}
    ratios = []
    hit_min_count = 0
    hit_max_count = 0
    total_recs = 0

    cd_veto_leaks = 0
    cd_severe_clashes = 0
    ceff_veto_leaks = 0
    ceff_severe_clashes = 0
    cmin_severe_clashes = 0

    for _ in range(n_trials):
        base = base_pool[int(rng.integers(0, len(base_pool)))]
        flav_vals = {k: int(rng.integers(0, 10)) for k in flavor_cols}
        if sparse:
            n_zero = int(rng.integers(SPARSE_ZERO_MIN, SPARSE_ZERO_MAX + 1))
            zero_dims = rng.choice(flavor_cols, size=min(n_zero, n_dims - 1), replace=False)
            for dim in zero_dims:
                flav_vals[str(dim)] = 0

        pref = {
            "alcoholic_strength": round(float(rng.uniform(0.05, 0.35)), 3),
            **flav_vals,
        }
        top10 = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=10)
        for rank_idx, rec in enumerate(top10):
            total_recs += 1
            ing = rec["ingredient"]
            med = float(ing_df.loc[ing, "median_amount_ml"])
            ratios.append(rec["optimal_amount_ml"] / max(1e-9, med))

            if rec["optimal_amount_ml"] == rec["q_min_ml"] and rec["q_min_ml"] < rec["q_max_ml"]:
                hit_min_count += 1
            if rec["optimal_amount_ml"] == rec["q_max_ml"] and rec["q_min_ml"] < rec["q_max_ml"]:
                hit_max_count += 1

            c_d = float(rec["compatibility"])
            c_eff = rec.get("effective_compatibility")
            c_min = rec.get("min_compatibility")
            if c_eff is None or c_min is None:
                _, c_min, c_eff = compute_candidate_c_eff(opt, base, ing, ing_df, compat_df)
            else:
                c_eff = float(c_eff)
                c_min = float(c_min)

            if c_d < tau:
                cd_veto_leaks += 1
            if c_d < 0.30:
                cd_severe_clashes += 1
            if c_eff < tau:
                ceff_veto_leaks += 1
            if c_eff < 0.30:
                ceff_severe_clashes += 1
            if c_min < 0.30:
                cmin_severe_clashes += 1

            if rank_idx < 5:
                top5_counts[ing] = top5_counts.get(ing, 0) + 1

    ratios_arr = np.array(ratios, dtype=float)
    print("Quantity Realism across Top-10 recommendations:")
    print(
        f"  opt_ml / median_ml: p10={np.percentile(ratios_arr, 10):.2f}x | "
        f"median={np.median(ratios_arr):.2f}x | p90={np.percentile(ratios_arr, 90):.2f}x"
    )
    print(
        f"  Floor-hugging (opt == q_min): {hit_min_count}/{total_recs} ({100*hit_min_count/total_recs:.1f}%) | "
        f"Ceiling-slamming (opt == q_max): {hit_max_count}/{total_recs} ({100*hit_max_count/total_recs:.1f}%)"
    )

    print("\nCompatibility Veto Integrity (Marginal C_eff, Worst-Pair C_min & Whole-Drink C_D):")
    print(
        f"  Marginal C_eff < COMPAT_TAU ({tau:.2f}): "
        f"{ceff_veto_leaks}/{total_recs} ({100*ceff_veto_leaks/total_recs:.1f}%) | "
        f"Severe (C_eff < 0.30): {ceff_severe_clashes}/{total_recs} ({100*ceff_severe_clashes/total_recs:.1f}%)"
    )
    print(
        f"  Worst-pair C_min < 0.30 (single-pair clash): "
        f"{cmin_severe_clashes}/{total_recs} ({100*cmin_severe_clashes/total_recs:.1f}%)"
    )
    print(
        f"  Whole-drink C_D < COMPAT_TAU ({tau:.2f}): "
        f"{cd_veto_leaks}/{total_recs} ({100*cd_veto_leaks/total_recs:.1f}%) | "
        f"Severe (C_D < 0.30): {cd_severe_clashes}/{total_recs} ({100*cd_severe_clashes/total_recs:.1f}%)"
    )

    print(f"\nMost Frequently Recommended Ingredients in Top-5 (out of {n_trials} queries):")
    sorted_hubs = sorted(top5_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]
    for ing, cnt in sorted_hubs:
        pct = 100.0 * cnt / n_trials
        flag = "  [!] DOMINANT" if pct >= 50.0 else ""
        print(f"  - {ing:<28} {cnt:>3d} / {n_trials} ({pct:5.1f}%){flag}")


def run_stress_diagnostics(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    rng: np.random.Generator,
    n_trials: int = RANDOM_STRESS_TRIALS,
    include_uniform: bool = True,
) -> None:
    base_pool = []
    for recipe in drinks.values():
        keys = list(recipe.keys())
        if len(keys) >= 2:
            base_pool.append({keys[0]: recipe[keys[0]], keys[1]: recipe[keys[1]]})
        if len(keys) >= 4:
            base_pool.append({keys[0]: recipe[keys[0]], keys[1]: recipe[keys[1]], keys[2]: recipe[keys[2]]})
    if not base_pool:
        names = ing_df.index.tolist()
        for _ in range(10):
            pair = rng.choice(names, size=2, replace=False)
            base_pool.append({pair[0]: 45, pair[1]: 20})

    _run_stress_pass(
        opt,
        base_pool,
        ing_df,
        compat_df,
        rng,
        n_trials=n_trials,
        sparse=True,
        title=f"TEST 5 & 6 (SPARSE REALISTIC): QUANTITY, HUB BIAS & MARGINAL VETO ({n_trials} QUERIES)",
    )

    if include_uniform:
        _run_stress_pass(
            opt,
            base_pool,
            ing_df,
            compat_df,
            rng,
            n_trials=n_trials,
            sparse=False,
            title=f"TEST 5 & 6 (UNIFORM DENSE STRESS): QUANTITY, HUB BIAS & MARGINAL VETO ({n_trials} QUERIES)",
        )


# ==============================================================================
# TEST 7: SCORE CONSISTENCY AUDIT (evaluate_drink vs find_best_additions)
# ==============================================================================

def run_score_consistency_audit(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> None:
    print_banner("TEST 7: SCORE CONSISTENCY AUDIT (evaluate_drink vs find_best_additions)")

    flavor_cols = list(opt.FLAVOR_COLS)
    n_all = len(ing_df)

    checked = 0
    max_diff = 0.0
    mismatches = 0

    for drink_name, full_recipe in list(drinks.items())[:10]:
        keys = list(full_recipe.keys())
        base = {k: full_recipe[k] for k in keys[:-1]}
        pref = drink_profile_as_preference(opt, full_recipe, ing_df, flavor_cols)
        ranked = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=n_all)

        # Audit top-5 (compatible) AND bottom-5 (clashing / vetoed) recommendations
        sample_recs = ranked[:5] + ranked[-5:]
        for rec in sample_recs:
            cand_recipe = {**base, rec["ingredient"]: rec["optimal_amount_ml"]}
            eval_res = opt.evaluate_drink(cand_recipe, pref, ing_df, compat_df)
            diff = abs(eval_res["score"] - rec["score"])
            max_diff = max(max_diff, diff)
            checked += 1
            if diff > 1e-6:
                mismatches += 1

    status = "[OK] Exact match!" if mismatches == 0 else f"[!] {mismatches}/{checked} mismatches"
    print(f"Checked {checked} recommendations (top-5 compatible + bottom-5 vetoed) across 10 popular drinks.")
    print(f"Max |evaluate_drink(base + rec) - find_best_additions.score|: {max_diff:.8f}  {status}")


# ==============================================================================
# MAIN
# ==============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Wide-testing & validation suite for the cocktail optimiser (V17).")
    parser.add_argument("--optimiser", type=str, default=None, help="Path to optimiser script (default: auto-detect).")
    parser.add_argument("--ingredients", type=str, default=None, help="Ingredients CSV filename/path (default: optimiser default or ingredients_5.csv).")
    parser.add_argument("--compat", type=str, default=None, help="Compatibility matrix CSV filename/path (default: optimiser default or compatibility_matrix_5.csv).")
    parser.add_argument("--drinks-csv", type=str, default="drinks.csv", help="Optional drinks.csv for wide corpus LOO testing.")
    parser.add_argument("--max-csv-drinks", type=int, default=80, help="Max recipes to sample from drinks.csv if present.")
    parser.add_argument("--stress-trials", type=int, default=RANDOM_STRESS_TRIALS, help="Number of random preference stress trials.")
    parser.add_argument("--no-uniform-stress", action="store_true", help="Skip the uniform dense stress pass in Test 5/6.")
    parser.add_argument("--save-csv", action="store_true", help="Save detailed LOO results to test_results_loo_17.csv.")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    opt, opt_path = load_optimiser_module(script_dir, args.optimiser)
    ing_df, compat_df, ing_file, compat_file = load_catalog_data(
        opt, script_dir, args.ingredients, args.compat
    )
    rng = np.random.default_rng(RANDOM_SEED)

    print(f"Loaded optimiser: {opt_path.name}")
    print(f"Loaded catalog:   ingredients={ing_file} | compat={compat_file}")
    print(
        f"Constants: ALPHA={getattr(opt, 'ALPHA', '?')}, "
        f"MIN_RATIO={getattr(opt, 'MIN_RATIO', '?')}, "
        f"ABV_SCALE={getattr(opt, 'ABV_SCALE', '?')}, "
        f"ABV_WEIGHT={getattr(opt, 'ABV_WEIGHT', '?')}, "
        f"FLAVOR_SCALE={getattr(opt, 'FLAVOR_SCALE', '?')}, "
        f"FLAVOR_SALIENCE={getattr(opt, 'FLAVOR_SALIENCE', '?')}, "
        f"INNER_BETA={getattr(opt, 'INNER_BETA', '?')}, "
        f"UNDERSIZE_BETA={getattr(opt, 'UNDERSIZE_BETA', '?')}, "
        f"OVERSIZE_BETA={getattr(opt, 'OVERSIZE_BETA', '?')}, "
        f"COMPAT_TAU={getattr(opt, 'COMPAT_TAU', '?')}, "
        f"COMPAT_MIN_TAU={getattr(opt, 'COMPAT_MIN_TAU', '?')}, "
        f"COMPAT_WEIGHT={getattr(opt, 'COMPAT_WEIGHT', '?')}"
    )

    run_data_audit(opt, ing_df, compat_df)

    resolved_popular: dict[str, dict[str, int]] = {}
    skipped: list[tuple[str, list[str]]] = []
    for d_name, recipe in POPULAR_DRINKS.items():
        res, missing = resolve_recipe(recipe, ing_df.index)
        if res is not None:
            resolved_popular[d_name] = res
        else:
            skipped.append((d_name, missing))

    if skipped:
        print(f"\nNote: {len(skipped)} preset popular drinks skipped due to missing ingredient names:")
        for d_name, miss in skipped:
            print(f"  - {d_name}: missing {miss}")

    loo_exact = run_loo_test(
        opt,
        resolved_popular,
        ing_df,
        compat_df,
        label="CURATED POPULAR DRINKS (EXACT PROFILE PREFERENCES)",
        verbose=True,
    )

    run_loo_test(
        opt,
        resolved_popular,
        ing_df,
        compat_df,
        label=f"CURATED POPULAR DRINKS (NOISY USER PREFERENCES: ±{NOISE_FLAVOR} FLAVOR, ±{NOISE_ABV*100:.0f}% ABV)",
        rng=rng,
        flavor_noise=NOISE_FLAVOR,
        abv_noise=NOISE_ABV,
        trials_per_holdout=NOISE_TRIALS,
        verbose=False,
    )

    csv_drinks = try_load_extra_drinks_from_csv(
        script_dir / args.drinks_csv, ing_df, max_drinks=args.max_csv_drinks, rng=rng
    )
    if csv_drinks:
        run_loo_test(
            opt,
            csv_drinks,
            ing_df,
            compat_df,
            label=f"WIDE CORPUS SAMPLE FROM {args.drinks_csv} ({len(csv_drinks)} DRINKS)",
            verbose=False,
        )

    run_seed_completion_test(opt, resolved_popular, ing_df, compat_df)
    run_preference_sensitivity_test(opt, ing_df, compat_df)
    run_stress_diagnostics(
        opt,
        resolved_popular,
        ing_df,
        compat_df,
        rng=rng,
        n_trials=args.stress_trials,
        include_uniform=not args.no_uniform_stress,
    )
    run_score_consistency_audit(opt, resolved_popular, ing_df, compat_df)

    if args.save_csv and not loo_exact.empty:
        out_csv = script_dir / "test_results_loo_17.csv"
        loo_exact.to_csv(out_csv, index=False)
        print(f"\nSaved detailed exact LOO results to: {out_csv}")


if __name__ == "__main__":
    main()