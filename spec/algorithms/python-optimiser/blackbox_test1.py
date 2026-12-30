from pathlib import Path

"""
Cocktail Formulation Optimiser — Pure Black-Box Core Validation Suite (Test 1).

Tests the optimiser strictly through its external inputs (CSV files + user preference
dictionaries) and outputs (recommended ingredient lists & optional evaluation dicts),
without importing or inspecting any internal constants, helper functions, or formulas.

Expected folder layout:
    general_folder/
    ├── blackbox_test1.py
    ├── blackbox_test2.py
    ├── drinks.csv
    └── <version_subfolder>/
        ├── optimiser.py              (or optimiser_*.py)
        ├── ingredients.csv           (or ingredients_*.csv)
        ├── compatibility_matrix.csv  (or compatibility_matrix_*.csv)
        └── blackbox_test1_results.txt  <-- generated automatically here

Usage:
    python blackbox_test1.py --folder v1
    python blackbox_test1.py --subfolder v1
    python blackbox_test1.py v1
"""

import argparse
from collections import Counter
from datetime import datetime
import importlib.util
import io
import json
from pathlib import Path
import sys
import time
from types import ModuleType
from typing import TextIO

import numpy as np
import pandas as pd


# ==============================================================================
# BLACK-BOX DOMAIN CONSTANTS (INDEPENDENT OF OPTIMISER INTERNALS)
# ==============================================================================

RANDOM_SEED = 42
NOISE_TRIALS = 3
NOISE_FLAVOR = 1          # +/- 1 flavor unit noise
NOISE_ABV = 0.03          # +/- 3% ABV noise
RANDOM_STRESS_TRIALS = 40
SPARSE_ZERO_MIN = 4       # Realistic sparse preferences: 4..6 zeroed flavor axes
SPARSE_ZERO_MAX = 6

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

REQUIRED_ING_COLS = [
    "name",
    "alcoholic_strength",
    *FLAVOR_COLS,
    "intensity",
    "liquid",
    "median_amount_ml",
]

# Domain-level compatibility & spirit thresholds (external evaluation benchmarks)
SOFT_COMPAT_THRESHOLD = 0.45
CLASH_COMPAT_THRESHOLD = 0.30
SPIRIT_MIN_ABV = 0.30
SPIRIT_MIN_MEDIAN_ML = 30.0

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
# TEE OUTPUT (CONSOLE + SUBFOLDER .TXT REPORT)
# ==============================================================================

class TeeOutput:
    """Mirrors stdout writes to both the terminal and a UTF-8 .txt report file."""

    def __init__(self, txt_path: Path, console: TextIO):
        self.txt_path = txt_path
        self.console = console
        self.file = open(txt_path, "w", encoding="utf-8")

    def write(self, data: str) -> int:
        self.console.write(data)
        self.file.write(data)
        return len(data)

    def flush(self) -> None:
        self.console.flush()
        self.file.flush()

    def close(self) -> None:
        self.flush()
        self.file.close()


# ==============================================================================
# PATH RESOLUTION, MODULE & CSV LOADING (PURE BLACK-BOX)
# ==============================================================================

def resolve_subfolder(general_dir: Path, folder_arg: str) -> Path:
    candidate = Path(folder_arg)
    if candidate.is_absolute() and candidate.is_dir():
        return candidate.resolve()
    rel_to_general = (general_dir / candidate).resolve()
    if rel_to_general.is_dir():
        return rel_to_general
    rel_to_cwd = (Path.cwd() / candidate).resolve()
    if rel_to_cwd.is_dir():
        return rel_to_cwd
    raise FileNotFoundError(
        f"Subfolder '{folder_arg}' not found (checked '{general_dir / candidate}' and '{Path.cwd() / candidate}')."
    )


def find_file_in_dir(
    target_dir: Path,
    explicit_name: str | None,
    preferred_names: list[str],
    glob_pattern: str,
    exclude_substr: str | None = None,
    label: str = "file",
) -> Path:
    if explicit_name:
        p = Path(explicit_name)
        if not p.is_absolute():
            p = target_dir / p
        if not p.exists():
            raise FileNotFoundError(f"Specified {label} not found: {p}")
        return p.resolve()

    for name in preferred_names:
        p = target_dir / name
        if p.exists():
            return p.resolve()

    matches = sorted(target_dir.glob(glob_pattern))
    if exclude_substr:
        matches = [m for m in matches if exclude_substr not in m.name.lower()]
    if matches:
        return matches[0].resolve()

    raise FileNotFoundError(f"Could not find {label} in {target_dir} (pattern '{glob_pattern}').")


def load_optimiser_module(subfolder: Path, explicit_opt: str | None = None) -> tuple[ModuleType, Path]:
    opt_path = find_file_in_dir(
        subfolder,
        explicit_opt,
        preferred_names=["optimiser.py"],
        glob_pattern="optimiser*.py",
        exclude_substr="test",
        label="optimiser script",
    )
    mod_name = f"blackbox_optimiser_{subfolder.name}_{opt_path.stem}"
    spec = importlib.util.spec_from_file_location(mod_name, str(opt_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to import optimiser from {opt_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)

    if not callable(getattr(mod, "find_best_additions", None)):
        raise AttributeError(
            f"{opt_path.name} does not expose required black-box function 'find_best_additions(...)'."
        )
    return mod, opt_path


def load_catalog_csvs(
    subfolder: Path,
    explicit_ing: str | None = None,
    explicit_compat: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, Path, Path]:
    """Load ingredients and compatibility CSVs directly without calling internal optimiser helpers."""
    ing_path = find_file_in_dir(
        subfolder,
        explicit_ing,
        preferred_names=["ingredients.csv"],
        glob_pattern="ingredients*.csv",
        label="ingredients CSV",
    )
    compat_path = find_file_in_dir(
        subfolder,
        explicit_compat,
        preferred_names=["compatibility_matrix.csv"],
        glob_pattern="compatibility_matrix*.csv",
        label="compatibility matrix CSV",
    )

    header_cols = pd.read_csv(ing_path, nrows=0).columns.tolist()
    optional_cols = [c for c in ["q25_ml", "q75_ml", "drink_count"] if c in header_cols]
    usecols = [c for c in [*REQUIRED_ING_COLS, *optional_cols] if c in header_cols]
    ing_df = pd.read_csv(ing_path, usecols=usecols)
    ing_df["name"] = ing_df["name"].astype(str).str.strip()

    if ing_df["liquid"].dtype == object:
        ing_df["liquid"] = (
            ing_df["liquid"].astype(str).str.strip().str.lower().map({"true": 1, "false": 0})
        )
    ing_df["liquid"] = ing_df["liquid"].astype(int)
    ing_df = ing_df.set_index("name")

    compat_df = pd.read_csv(compat_path, index_col=0)
    compat_df.index = compat_df.index.astype(str).str.strip()
    compat_df.columns = compat_df.columns.astype(str).str.strip()
    compat_df = compat_df.loc[ing_df.index, ing_df.index]

    return ing_df, compat_df, ing_path, compat_path


def resolve_drinks_csv(general_dir: Path, subfolder: Path, drinks_arg: str) -> Path | None:
    p = Path(drinks_arg)
    if p.is_absolute() and p.exists():
        return p.resolve()
    for base in [general_dir, subfolder, Path.cwd()]:
        cand = (base / p).resolve()
        if cand.exists():
            return cand
    return None


# ==============================================================================
# BLACK-BOX DOMAIN EVALUATION & NORMALIZATION HELPERS
# ==============================================================================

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


def compute_drink_abv(recipe: dict[str, int], ing_df: pd.DataFrame) -> float:
    names = list(recipe.keys())
    if not names:
        return 0.0
    q = np.array([recipe[n] for n in names], dtype=float)
    sub = ing_df.loc[names]
    liq_vol = float(np.sum(q * sub["liquid"].to_numpy(dtype=float)))
    if liq_vol <= 0.0:
        return 0.0
    alc_vol = float(np.sum(q * sub["liquid"].to_numpy(dtype=float) * sub["alcoholic_strength"].to_numpy(dtype=float)))
    return alc_vol / liq_vol


def compute_pair_compat_stats(
    base_recipe: dict[str, int],
    cand_name: str,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> tuple[float, float, float]:
    """
    Pure black-box compatibility statistics derived directly from compatibility_matrix.csv
    and ingredients.csv:
      - mean_pair: intensity-weighted average pairwise compatibility with base ingredients
      - min_pair:  worst single-pair compatibility between candidate and any base ingredient
      - whole_mean: unweighted mean across all pairs in (base + candidate)
    """
    base_names = list(base_recipe.keys())
    if not base_names:
        return 0.50, 0.50, 0.50

    m_vals = compat_df.loc[base_names, cand_name].to_numpy(dtype=float)
    base_q = np.array([base_recipe[n] for n in base_names], dtype=float)
    sub = ing_df.loc[base_names]
    intensity = np.maximum(sub["intensity"].to_numpy(dtype=float), 0.1)
    q_bar = np.maximum(sub["median_amount_ml"].to_numpy(dtype=float), 1.0)
    weights = intensity * np.minimum(1.0, np.sqrt(np.maximum(0.0, base_q / q_bar)))

    w_sum = float(np.sum(weights))
    mean_pair = float(np.sum(weights * m_vals) / w_sum) if w_sum > 0 else float(np.mean(m_vals))
    min_pair = float(np.min(m_vals))

    all_names = [*base_names, cand_name]
    M_sub = compat_df.loc[all_names, all_names].to_numpy(dtype=float)
    tri_i, tri_j = np.triu_indices(len(all_names), k=1)
    whole_mean = float(np.mean(M_sub[tri_i, tri_j])) if len(tri_i) > 0 else mean_pair
    return mean_pair, min_pair, whole_mean


def enrich_recommendation(
    rec: dict,
    base_recipe: dict[str, int],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> dict:
    """
    Normalizes an optimiser output dict so tests work even if optional diagnostic
    fields (like 'resulting_strength', 'compatibility', 'q_min_ml', 'q_max_ml')
    are omitted in a simplified optimiser.
    """
    ing = str(rec["ingredient"])
    opt_ml = int(round(float(rec["optimal_amount_ml"])))
    med_ml = float(ing_df.loc[ing, "median_amount_ml"])

    q_min = int(rec["q_min_ml"]) if "q_min_ml" in rec else max(1, round(0.25 * med_ml))
    q_max = int(rec["q_max_ml"]) if "q_max_ml" in rec else max(1, int(3.0 * med_ml))

    new_recipe = {**base_recipe, ing: opt_ml}
    res_abv = (
        float(rec["resulting_strength"])
        if "resulting_strength" in rec
        else compute_drink_abv(new_recipe, ing_df)
    )
    mean_pair, min_pair, whole_mean = compute_pair_compat_stats(base_recipe, ing, ing_df, compat_df)

    return {
        "ingredient": ing,
        "optimal_amount_ml": opt_ml,
        "q_min_ml": q_min,
        "q_max_ml": q_max,
        "score": float(rec["score"]) if "score" in rec else None,
        "whole_compat": float(rec["compatibility"]) if "compatibility" in rec else whole_mean,
        "mean_pair_compat": mean_pair,
        "min_pair_compat": min_pair,
        "resulting_strength": res_abv,
    }


def derive_drink_preference(
    recipe: dict[str, int],
    ing_df: pd.DataFrame,
    rng: np.random.Generator | None = None,
    flavor_noise: int = 0,
    abv_noise: float = 0.0,
) -> dict:
    """
    Independent black-box target preference generator computed solely from
    ingredients.csv attributes (without calling any optimiser internal functions).
    """
    names = list(recipe.keys())
    q = np.array([recipe[n] for n in names], dtype=float)
    sub = ing_df.loc[names]

    flavors = sub[FLAVOR_COLS].to_numpy(dtype=float)
    intensity = np.maximum(sub["intensity"].to_numpy(dtype=float), 0.1)
    q_bar = np.maximum(sub["median_amount_ml"].to_numpy(dtype=float), 1.0)

    # Perceptual weight based purely on CSV columns (amount relative to median & intensity)
    w = intensity * (np.maximum(q_bar, 8.0) ** 0.35) * ((np.maximum(q / q_bar, 1e-6)) ** 0.75)
    w_sum = float(np.sum(w))
    f_D = (flavors * w[:, None]).sum(axis=0) / w_sum if w_sum > 0 else np.zeros(len(FLAVOR_COLS))

    abv = compute_drink_abv(recipe, ing_df)
    if rng is not None and abv_noise > 0:
        abv = float(np.clip(abv + rng.uniform(-abv_noise, abv_noise), 0.0, 1.0))

    pref: dict[str, float | int] = {"alcoholic_strength": round(abv, 4)}
    for k, val in zip(FLAVOR_COLS, f_D):
        int_val = int(round(float(val)))
        if rng is not None and flavor_noise > 0:
            int_val += int(rng.integers(-flavor_noise, flavor_noise + 1))
        pref[k] = int(np.clip(int_val, 0, 10))
    return pref


def select_base_spirit_seed(full_recipe: dict[str, int], ing_df: pd.DataFrame) -> str:
    """Select the primary base spirit using CSV columns alone."""
    spirits = [
        k for k in full_recipe
        if float(ing_df.loc[k, "alcoholic_strength"]) >= SPIRIT_MIN_ABV
        and float(ing_df.loc[k, "median_amount_ml"]) >= SPIRIT_MIN_MEDIAN_ML
    ]
    pool = spirits if spirits else list(full_recipe.keys())
    return max(pool, key=lambda k: (full_recipe[k], float(ing_df.loc[k, "alcoholic_strength"])))


def try_load_extra_drinks_from_csv(
    csv_path: Path | None,
    ing_df: pd.DataFrame,
    max_drinks: int = 80,
    rng: np.random.Generator | None = None,
) -> dict[str, dict[str, int]]:
    if csv_path is None or not csv_path.exists():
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

def run_data_audit(ing_df: pd.DataFrame, compat_df: pd.DataFrame) -> None:
    print_banner("TEST 1: INGREDIENT & COMPATIBILITY MATRIX SANITY AUDIT")

    M = compat_df.to_numpy(dtype=float)
    n = M.shape[0]
    off_vals = M[~np.eye(n, dtype=bool)]

    max_asym = float(np.max(np.abs(M - M.T)))
    nan_count = int(np.isnan(M).sum())
    out_of_bounds = int(((M < 0.0) | (M > 1.0)).sum())
    diag_vals = np.diag(M)
    zero_frac = float(np.mean(off_vals <= 1e-12))
    below_soft_frac = float(np.mean(off_vals < SOFT_COMPAT_THRESHOLD))

    print(f"Ingredients loaded: {len(ing_df)} | Matrix shape: {M.shape}")
    print(f"NaN entries: {nan_count} | Out-of-[0,1] entries: {out_of_bounds} | Max asymmetry |M - M^T|: {max_asym:.6f}")
    print(f"Diagonal min/max: [{diag_vals.min():.3f}, {diag_vals.max():.3f}]")
    print(
        f"Off-diagonal stats: min={off_vals.min():.3f}, median={np.median(off_vals):.3f}, "
        f"mean={off_vals.mean():.3f}, p90={np.percentile(off_vals, 90):.3f}, max={off_vals.max():.3f}"
    )
    print(f"Zero pairs: {zero_frac * 100:.1f}% | Pairs below {SOFT_COMPAT_THRESHOLD:.2f}: {below_soft_frac * 100:.1f}%")
    if "q25_ml" in ing_df.columns and "q75_ml" in ing_df.columns:
        ratio_hi = ing_df["q75_ml"] / np.maximum(ing_df["median_amount_ml"], 1e-6)
        print(
            f"Pour deadzone bands [q25_ml, q75_ml] loaded | "
            f"median q75/q50={ratio_hi.median():.2f}x, max q75/q50={ratio_hi.max():.2f}x"
        )

    row_means = np.array([M[i, np.arange(n) != i].mean() for i in range(n)])
    row_medians = np.array([np.median(M[i, np.arange(n) != i]) for i in range(n)])
    names = compat_df.index.to_numpy()

    print("\nHighest mean-compatibility ingredients (potential universal hubs):")
    for idx in np.argsort(row_means)[::-1][:5]:
        print(f"  - {names[idx]:<28} mean={row_means[idx]:.3f}  median={row_medians[idx]:.3f}")
    print("Lowest mean-compatibility ingredients (frequently avoided):")
    for idx in np.argsort(row_means)[:5]:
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
        print("\n[!] Attribute warnings found in CSVs:")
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

    n_all = len(ing_df)
    eval_fn = getattr(opt, "evaluate_drink", None)
    rows = []

    for drink_name, full_recipe in drinks.items():
        if len(full_recipe) < 2:
            continue
        for holdout_ing, true_ml in full_recipe.items():
            partial_recipe = {k: v for k, v in full_recipe.items() if k != holdout_ing}
            for trial in range(trials_per_holdout):
                pref = derive_drink_preference(
                    full_recipe,
                    ing_df,
                    rng=rng if (flavor_noise > 0 or abv_noise > 0) else None,
                    flavor_noise=flavor_noise,
                    abv_noise=abv_noise,
                )
                base_score = None
                if callable(eval_fn):
                    try:
                        base_eval = eval_fn(partial_recipe, pref, ing_df, compat_df)
                        if isinstance(base_eval, dict) and "score" in base_eval:
                            base_score = float(base_eval["score"])
                    except Exception:
                        base_score = None

                raw_ranked = opt.find_best_additions(
                    partial_recipe, pref, ing_df, compat_df, top_n=n_all
                )
                ranked = [enrich_recommendation(r, partial_recipe, ing_df, compat_df) for r in raw_ranked]

                top1 = ranked[0]
                match_idx = next(i for i, r in enumerate(ranked) if r["ingredient"] == holdout_ing)
                match = ranked[match_idx]
                rank = match_idx + 1

                delta_true = (
                    (match["score"] - base_score)
                    if (match["score"] is not None and base_score is not None)
                    else np.nan
                )
                gap_top1 = (
                    (top1["score"] - match["score"])
                    if (top1["score"] is not None and match["score"] is not None)
                    else np.nan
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
                    "delta_true": delta_true,
                    "score_gap_to_top1": gap_top1,
                    "compat_true": match["whole_compat"],
                    "mean_pair_true": match["mean_pair_compat"],
                    "min_pair_true": match["min_pair_compat"],
                    "top1_ing": top1["ingredient"],
                    "top1_ml": top1["optimal_amount_ml"],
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
    med_ml_err = float(res_df["ml_abs_err"].median())
    med_rel_err = float(res_df["ml_rel_err"].median()) * 100

    valid_deltas = res_df["delta_true"].dropna()
    delta_str = (
        f" | Positive Delta Rate: {float(np.mean(valid_deltas > 0)) * 100:.1f}%"
        if len(valid_deltas) > 0
        else ""
    )

    print(f"Evaluated {len(res_df)} holdout cases across {res_df['drink'].nunique()} drinks ({n_all} total ingredients in DB):")
    print(
        f"  Hit@1: {hit1:5.1f}% | Hit@3: {hit3:5.1f}% | Hit@5: {hit5:5.1f}% | "
        f"Hit@10: {hit10:5.1f}% | Hit@20: {hit20:5.1f}%"
    )
    print(f"  MRR: {mrr:.4f} | Median Rank: {med_rank:.1f} | Mean Rank: {mean_rank:.1f}{delta_str}")
    print(
        f"  Quantity Accuracy (on true ingredient): Median Abs Error = {med_ml_err:.1f} ml "
        f"(Median Rel Error = {med_rel_err:.1f}%)"
    )

    if verbose and trials_per_holdout == 1:
        print("\nPer-Holdout Breakdown (sorted by Drink):")
        hdr = (
            f"{'Drink':<20} {'Missing':<20} {'Rank':>5} {'True':>5} {'Pred':>5} "
            f"{'Gap#1':>7} {'PairM':>6} {'PairMin':>7}  {'#1 Recommended'}"
        )
        print(hdr)
        print("-" * len(hdr))
        for _, r in res_df.iterrows():
            mark = " *" if r["rank"] <= 5 else (" !" if r["rank"] > 30 else "")
            gap_disp = f"{r['score_gap_to_top1']:>7.2f}" if pd.notna(r["score_gap_to_top1"]) else f"{'N/A':>7}"
            print(
                f"{r['drink'][:20]:<20} {r['holdout'][:20]:<20} {int(r['rank']):>5d} "
                f"{int(r['true_ml']):>4d}m {int(r['pred_ml']):>4d}m "
                f"{gap_disp} {r['mean_pair_true']:>6.3f} {r['min_pair_true']:>7.3f}  "
                f"{r['top1_ing'][:22]} ({int(r['top1_ml'])}ml){mark}"
            )
        print("  (* = Top-5 hit, ! = Rank > 30)")

    worst = res_df.groupby(["drink", "holdout"], as_index=False).agg(
        mean_rank=("rank", "mean"),
        pair_m=("mean_pair_true", "mean"),
        pair_min=("min_pair_true", "mean"),
        gap=("score_gap_to_top1", "mean"),
        top1=("top1_ing", lambda s: s.mode().iloc[0]),
    ).sort_values("mean_rank", ascending=False).head(8)

    print("\nHardest Holdouts (worst average rank):")
    for _, w in worst.iterrows():
        gap_s = f"gap={w['gap']:6.2f} | " if pd.notna(w["gap"]) else ""
        print(
            f"  - {w['drink']:<20} missing {w['holdout']:<20} | "
            f"avg rank {w['mean_rank']:6.1f} | PairMean={w['pair_m']:.3f} PairMin={w['pair_min']:.3f} | "
            f"{gap_s}beat by {w['top1']}"
        )

    return res_df


# ==============================================================================
# TEST 3: SINGLE-SPIRIT SEED COMPLETION
# ==============================================================================

def run_seed_completion_test(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> None:
    print_banner("TEST 3: SINGLE-INGREDIENT SEED COMPLETION (STARTING FROM BASE SPIRIT)")

    n_all = len(ing_df)
    best_remaining_ranks = []
    mean_remaining_ranks = []

    hdr = f"{'Drink':<21} {'Seed':<18} {'Best Rem Rank':>13} {'Avg Rem Rank':>12}  {'Remaining Ingredient Ranks'}"
    print(hdr)
    print("-" * len(hdr))

    for drink_name, full_recipe in drinks.items():
        if len(full_recipe) < 3:
            continue
        seed_ing = select_base_spirit_seed(full_recipe, ing_df)
        seed_recipe = {seed_ing: full_recipe[seed_ing]}
        remaining = [k for k in full_recipe if k != seed_ing]

        pref = derive_drink_preference(full_recipe, ing_df)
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
            seed_ing = select_base_spirit_seed(full_recipe, ing_df)
            seed_recipe = {seed_ing: full_recipe[seed_ing]}
            remaining = set(full_recipe.keys()) - {seed_ing}
            pref = derive_drink_preference(full_recipe, ing_df)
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
        **{k: 3 for k in FLAVOR_COLS},
    }

    print(
        "Sweeping each preference from LOW to HIGH while holding others fixed.\n"
        "Checks whether Top-5 recommended additions shift toward the requested attribute:\n"
    )
    hdr = f"{'Dimension':<20} {'Low Target':>10} {'High Target':>11} {'Avg Attr @Low':>14} {'Avg Attr @High':>15} {'Shift':>9}  {'Status'}"
    print(hdr)
    print("-" * len(hdr))

    for dim in FLAVOR_COLS:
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
        top_low = [enrich_recommendation(r, base, ing_df, compat_df) for r in opt.find_best_additions(base, p_low, ing_df, compat_df, top_n=5)]
        top_high = [enrich_recommendation(r, base, ing_df, compat_df) for r in opt.find_best_additions(base, p_high, ing_df, compat_df, top_n=5)]
        abv_low_res.extend(r["resulting_strength"] * 100.0 for r in top_low)
        abv_high_res.extend(r["resulting_strength"] * 100.0 for r in top_high)

    m_low = float(np.mean(abv_low_res))
    m_high = float(np.mean(abv_high_res))
    shift = m_high - m_low
    status = "OK" if shift >= 4.0 else ("WEAK" if shift > 1.0 else "FLAT/INVERTED [!]")
    print(f"{'ABV (resulting %)':<20} {'5.0%':>10} {'35.0%':>11} {m_low:>13.1f}% {m_high:>14.1f}% {shift:>+8.1f}%  {status}")


# ==============================================================================
# TEST 5 & 6: STRESS TEST — QUANTITY REALISM, HUB BIAS & COMPATIBILITY INTEGRITY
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

    n_dims = len(FLAVOR_COLS)
    top5_counts: Counter = Counter()
    ratios = []
    hit_min_count = 0
    hit_max_count = 0
    total_recs = 0

    whole_soft_leaks = 0
    whole_clash_leaks = 0
    pair_mean_soft_leaks = 0
    pair_min_clash_leaks = 0

    for _ in range(n_trials):
        base = base_pool[int(rng.integers(0, len(base_pool)))]
        flav_vals = {k: int(rng.integers(0, 10)) for k in FLAVOR_COLS}
        if sparse:
            n_zero = int(rng.integers(SPARSE_ZERO_MIN, SPARSE_ZERO_MAX + 1))
            zero_dims = rng.choice(FLAVOR_COLS, size=min(n_zero, n_dims - 1), replace=False)
            for dim in zero_dims:
                flav_vals[str(dim)] = 0

        pref = {
            "alcoholic_strength": round(float(rng.uniform(0.05, 0.35)), 3),
            **flav_vals,
        }
        raw_top10 = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=10)
        for rank_idx, raw_rec in enumerate(raw_top10):
            rec = enrich_recommendation(raw_rec, base, ing_df, compat_df)
            total_recs += 1
            ing = rec["ingredient"]
            med = float(ing_df.loc[ing, "median_amount_ml"])
            ratios.append(rec["optimal_amount_ml"] / max(1e-9, med))

            if rec["optimal_amount_ml"] <= rec["q_min_ml"] and rec["q_min_ml"] < rec["q_max_ml"]:
                hit_min_count += 1
            if rec["optimal_amount_ml"] >= rec["q_max_ml"] and rec["q_min_ml"] < rec["q_max_ml"]:
                hit_max_count += 1

            if rec["whole_compat"] < SOFT_COMPAT_THRESHOLD:
                whole_soft_leaks += 1
            if rec["whole_compat"] < CLASH_COMPAT_THRESHOLD:
                whole_clash_leaks += 1
            if rec["mean_pair_compat"] < SOFT_COMPAT_THRESHOLD:
                pair_mean_soft_leaks += 1
            if rec["min_pair_compat"] < CLASH_COMPAT_THRESHOLD:
                pair_min_clash_leaks += 1

            if rank_idx < 5:
                top5_counts[ing] += 1

    ratios_arr = np.array(ratios, dtype=float)
    print("Quantity Realism across Top-10 recommendations:")
    print(
        f"  opt_ml / median_ml: p10={np.percentile(ratios_arr, 10):.2f}x | "
        f"median={np.median(ratios_arr):.2f}x | p90={np.percentile(ratios_arr, 90):.2f}x"
    )
    print(
        f"  Floor-hugging (opt <= q_min): {hit_min_count}/{total_recs} ({100*hit_min_count/total_recs:.1f}%) | "
        f"Ceiling-slamming (opt >= q_max): {hit_max_count}/{total_recs} ({100*hit_max_count/total_recs:.1f}%)"
    )

    print("\nCompatibility Integrity (evaluated directly from compatibility_matrix.csv):")
    print(
        f"  Candidate Pair-Mean < {SOFT_COMPAT_THRESHOLD:.2f}: "
        f"{pair_mean_soft_leaks}/{total_recs} ({100*pair_mean_soft_leaks/total_recs:.1f}%) | "
        f"Worst-Pair < {CLASH_COMPAT_THRESHOLD:.2f}: "
        f"{pair_min_clash_leaks}/{total_recs} ({100*pair_min_clash_leaks/total_recs:.1f}%)"
    )
    print(
        f"  Whole-Drink Compat < {SOFT_COMPAT_THRESHOLD:.2f}: "
        f"{whole_soft_leaks}/{total_recs} ({100*whole_soft_leaks/total_recs:.1f}%) | "
        f"Severe (< {CLASH_COMPAT_THRESHOLD:.2f}): "
        f"{whole_clash_leaks}/{total_recs} ({100*whole_clash_leaks/total_recs:.1f}%)"
    )

    print(f"\nMost Frequently Recommended Ingredients in Top-5 (out of {n_trials} queries):")
    for ing, cnt in top5_counts.most_common(10):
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
        title=f"TEST 5 & 6 (SPARSE REALISTIC): QUANTITY, HUB BIAS & COMPATIBILITY ({n_trials} QUERIES)",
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
            title=f"TEST 5 & 6 (UNIFORM DENSE STRESS): QUANTITY, HUB BIAS & COMPATIBILITY ({n_trials} QUERIES)",
        )


# ==============================================================================
# TEST 7: SCORE CONSISTENCY AUDIT (OPTIONAL evaluate_drink vs find_best_additions)
# ==============================================================================

def run_score_consistency_audit(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> None:
    print_banner("TEST 7: SCORE CONSISTENCY AUDIT (evaluate_drink vs find_best_additions)")

    eval_fn = getattr(opt, "evaluate_drink", None)
    if not callable(eval_fn):
        print("[SKIP] evaluate_drink() is not exposed by this optimiser — skipping internal score parity check.")
        return

    n_all = len(ing_df)
    checked = 0
    max_diff = 0.0
    mismatches = 0

    for drink_name, full_recipe in list(drinks.items())[:10]:
        keys = list(full_recipe.keys())
        base = {k: full_recipe[k] for k in keys[:-1]}
        pref = derive_drink_preference(full_recipe, ing_df)
        ranked = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=n_all)

        if not ranked or "score" not in ranked[0]:
            print("[SKIP] find_best_additions() output does not include 'score' — skipping score parity check.")
            return

        sample_recs = ranked[:5] + ranked[-5:]
        for rec in sample_recs:
            cand_recipe = {**base, rec["ingredient"]: int(round(float(rec["optimal_amount_ml"])))}
            eval_res = eval_fn(cand_recipe, pref, ing_df, compat_df)
            if not isinstance(eval_res, dict) or "score" not in eval_res:
                print("[SKIP] evaluate_drink() output does not include 'score' — skipping score parity check.")
                return
            diff = abs(float(eval_res["score"]) - float(rec["score"]))
            max_diff = max(max_diff, diff)
            checked += 1
            if diff > 1e-6:
                mismatches += 1

    status = "[OK] Exact match!" if mismatches == 0 else f"[!] {mismatches}/{checked} mismatches"
    print(f"Checked {checked} recommendations (top-5 + bottom-5) across 10 popular drinks.")
    print(f"Max |evaluate_drink(base + rec) - find_best_additions.score|: {max_diff:.8f}  {status}")


# ==============================================================================
# MAIN
# ==============================================================================

def main() -> None:
    t0 = time.perf_counter()
    parser = argparse.ArgumentParser(
        description="Pure black-box core validation suite (Test 1) for the cocktail optimiser."
    )
    parser.add_argument(
        "folder_pos",
        nargs="?",
        default=None,
        help="Version subfolder name/path containing optimiser, ingredients CSV, and compatibility matrix CSV.",
    )
    parser.add_argument(
        "--folder", "--subfolder", "-f", "-s",
        dest="folder_flag",
        type=str,
        default=None,
        help="Version subfolder name/path (e.g., --folder v1).",
    )
    parser.add_argument("--optimiser", type=str, default=None, help="Optional explicit optimiser filename inside subfolder.")
    parser.add_argument("--ingredients", type=str, default=None, help="Optional explicit ingredients CSV filename inside subfolder.")
    parser.add_argument("--compat", type=str, default=None, help="Optional explicit compatibility CSV filename inside subfolder.")
    parser.add_argument("--drinks-csv", type=str, default="drinks.csv", help="Drinks CSV filename in general folder (default: drinks.csv).")
    parser.add_argument("--max-csv-drinks", type=int, default=80, help="Max recipes to sample from drinks.csv.")
    parser.add_argument("--stress-trials", type=int, default=RANDOM_STRESS_TRIALS, help="Number of random preference stress trials.")
    parser.add_argument("--no-uniform-stress", action="store_true", help="Skip the uniform dense stress pass in Test 5/6.")
    parser.add_argument("--out-txt", type=str, default="blackbox_test1_results.txt", help="Output .txt filename written into subfolder.")
    parser.add_argument("--save-csv", action="store_true", help="Also save detailed exact LOO CSV into subfolder.")
    args = parser.parse_args()

    folder_arg = args.folder_flag or args.folder_pos
    if not folder_arg:
        parser.error("Please specify which version subfolder to test using --folder <subfolder> (or positional <subfolder>).")

    general_dir = Path(__file__).resolve().parent
    subfolder = resolve_subfolder(general_dir, folder_arg)

    out_path = Path(args.out_txt)
    out_txt_path = subfolder / out_path.with_name(
        f"{out_path.stem}_{subfolder.name}{out_path.suffix}")

    tee = TeeOutput(out_txt_path, sys.stdout)
    orig_stdout = sys.stdout
    sys.stdout = tee
    try:
        opt, opt_path = load_optimiser_module(subfolder, args.optimiser)
        ing_df, compat_df, ing_path, compat_path = load_catalog_csvs(
            subfolder, args.ingredients, args.compat
        )
        drinks_path = resolve_drinks_csv(general_dir, subfolder, args.drinks_csv)
        rng = np.random.default_rng(RANDOM_SEED)

        print(f"Run Timestamp:    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Mode:             Pure Black-Box (external CSVs + public recommender output only)")
        print(f"Target Subfolder: {subfolder}")
        print(f"Optimiser File:   {opt_path.name}")
        print(f"Ingredients CSV:  {ing_path.name}")
        print(f"Compat Matrix:    {compat_path.name}")
        print(f"Drinks Corpus:    {drinks_path if drinks_path else 'Not found (skipping corpus LOO)'}")
        print(f"Output TXT File:  {out_txt_path}")

        run_data_audit(ing_df, compat_df)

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
            drinks_path, ing_df, max_drinks=args.max_csv_drinks, rng=rng
        )
        if csv_drinks:
            run_loo_test(
                opt,
                csv_drinks,
                ing_df,
                compat_df,
                label=f"WIDE CORPUS SAMPLE FROM {drinks_path.name} ({len(csv_drinks)} DRINKS)",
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
            out_csv = subfolder / "blackbox_test1_loo_details.csv"
            loo_exact.to_csv(out_csv, index=False)
            print(f"\nSaved detailed exact LOO results to: {out_csv}")

        elapsed = time.perf_counter() - t0
        print(f"\nCompleted blackbox_test1 in {elapsed:.2f}s -> saved to {out_txt_path}")
    finally:
        sys.stdout = orig_stdout
        tee.close()


if __name__ == "__main__":
    main()