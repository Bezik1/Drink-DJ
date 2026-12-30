from pathlib import Path

"""
Cocktail Formulation Optimiser — Pure Black-Box All-Around Validation & Sensemaking Suite (Test 2).

Tests the optimiser strictly as a black box — using only the CSV data files and the
public input/output contract of `find_best_additions(current_ingredients, preference,
ing_df, compat_df, top_n=...)` (plus optional `evaluate_drink` and
`find_best_additions_lookahead` when exposed). Zero internal constants, formulas,
or helper functions of the optimiser are imported or inspected.

Includes all 12 benchmark & culinary sensemaking tests + Unified Health Scorecard:
  Test 1:   Ingredient & Compatibility Matrix Sanity Audit
  Test 2:   Leave-One-Out (LOO) Recovery — Curated Exact, Curated Noisy, Wide Corpus
  Test 3:   Single-Ingredient Seed Completion (1-Step & Optional 2-Step Lookahead)
  Test 4:   Preference Sensitivity & Monotonicity Sweep (8 Flavors + ABV)
  Test 5&6: Quantity Realism, Hub Bias & Compatibility Stress (Sparse & Dense)
  Test 7:   Score Consistency Audit (optional evaluate_drink vs find_best_additions)
  Test 8:   Culinary Weirdness & Incompatible-Category Guard
  Test 9:   Diverse & Off-Beat Starting Combinations (Sensemaking Inspection)
  Test 10:  Empirical Co-Occurrence Plausibility vs. Real Recipe Corpus (drinks.csv)
  Test 11:  Long-Tail, Obscure Niche & Garnish Hijacking Audit
  Test 12:  Multi-Step Greedy Cocktail Builder (1 -> 4 Ingredients)

Expected folder layout:
    general_folder/
    ├── blackbox_test1.py
    ├── blackbox_test2.py
    ├── drinks.csv
    └── <version_subfolder>/
        ├── optimiser.py              (or optimiser_*.py)
        ├── ingredients.csv           (or ingredients_*.csv)
        ├── compatibility_matrix.csv  (or compatibility_matrix_*.csv)
        └── blackbox_test2_results.txt  <-- generated automatically here

Usage:
    python blackbox_test2.py --folder v1
    python blackbox_test2.py --subfolder v1 --quick
    python blackbox_test2.py v1
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import importlib.util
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
SPARSE_ZERO_MIN = 4       # Realistic sparse user preferences: 4..6 zeroed flavor axes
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
# SEMANTIC INGREDIENT FAMILIES FOR WEIRDNESS & ROLE-STACKING AUDITS
# ==============================================================================

DAIRY_CURDLE_SET = {
    "Milk", "Cream", "Half-And-Half", "Whipped Cream", "Eggnog",
    "Chocolate Milk", "Vanilla Ice Cream", "Irish Cream",
    "Amarula Cream Liqueur", "Advocaat Liqueur", "Tequila Rose",
}

SAVORY_PUNGENT_SET = {
    "Tomato Juice", "Tabasco Sauce", "Absolut Peppar", "Olive",
    "Celery Bitters", "Dried Clove", "Star Anise",
}

COFFEE_CHOC_STOUT_SET = {
    "Espresso", "Coffee", "Instant Coffee", "Coffee Beans",
    "Coffee Liqueur", "Coffee Brandy", "Guinness Stout",
    "Chocolate", "Chocolate Liqueur", "Chocolate Milk", "Chocolate Powder",
    "Chocolate Syrup", "Godiva Chocolate Liqueur", "White Chocolate Liqueur",
    "Creme De Cacao", "Butterscotch Schnapps",
}

NOVELTY_BRAND_SODA_SET = {
    "Gatorade Energy Drink", "Sunny Delight Orange Juice", "Mountain Dew",
    "Red Bull", "Dr. Pepper", "Hawaiian Punch", "Zima", "Corona Extra Lager",
    "Everclear", "Instant Coffee", "Water", "Hpnotiq", "Fruit Punch",
    "Dekuyper Watermelon Pucker Schnapps", "Maui Blue Hawaiian Schnapps",
    "99 Bananas Banana Schnapps", "Aftershock", "Root Beer Schnapps",
}

ROLE_GROUPS: dict[str, set[str]] = {
    "citrus_juice": {"Lime Juice", "Lemon Juice", "Limeade", "Lemonade", "Pink Lemonade", "Sour Mix", "Margarita Mix"},
    "plain_syrup":  {"Simple Syrup", "Rich Simple Syrup 2:1", "Rich Demerara Syrup 2:1", "Sugar", "Brown Sugar", "Agave Syrup"},
    "coffee_base":  {"Espresso", "Coffee", "Instant Coffee", "Coffee Beans"},
    "plain_dairy":  {"Milk", "Cream", "Half-And-Half", "Whipped Cream"},
    "plain_soda":   {"Club Soda", "Tonic Water", "Water"},
    "anise_heavy":  {"Absinthe", "Pastis", "Pernod", "Ouzo", "Sambuca", "Black Sambuca", "Anis", "Anis Liqueur", "Anisette"},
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
    mod_name = f"blackbox_optimiser_allaround_{subfolder.name}_{opt_path.stem}"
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
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], Path, Path]:
    """Load ingredients, compatibility matrix, and drink_count metadata directly from CSVs."""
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
    optional_cols = [c for c in ["q25_ml", "q75_ml"] if c in header_cols]
    usecols = [c for c in [*REQUIRED_ING_COLS, *optional_cols] if c in header_cols]
    ing_df = pd.read_csv(ing_path, usecols=usecols)
    ing_df["name"] = ing_df["name"].astype(str).str.strip()

    if ing_df["liquid"].dtype == object:
        ing_df["liquid"] = (
            ing_df["liquid"].astype(str).str.strip().str.lower().map({"true": 1, "false": 0})
        )
    ing_df["liquid"] = ing_df["liquid"].astype(int)
    ing_df = ing_df.set_index("name")

    drink_counts: dict[str, int] = {}
    if "drink_count" in header_cols:
        try:
            meta = pd.read_csv(ing_path, usecols=["name", "drink_count"])
            meta["name"] = meta["name"].astype(str).str.strip()
            drink_counts = {
                str(r["name"]): int(r["drink_count"])
                for _, r in meta.iterrows()
                if pd.notna(r["drink_count"])
            }
        except Exception:
            pass

    compat_df = pd.read_csv(compat_path, index_col=0)
    compat_df.index = compat_df.index.astype(str).str.strip()
    compat_df.columns = compat_df.columns.astype(str).str.strip()
    compat_df = compat_df.loc[ing_df.index, ing_df.index]

    return ing_df, compat_df, drink_counts, ing_path, compat_path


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

def compute_drink_abv(recipe: dict[str, int], ing_df: pd.DataFrame) -> float:
    names = list(recipe.keys())
    if not names:
        return 0.0
    q = np.array([recipe[n] for n in names], dtype=float)
    sub = ing_df.loc[names]
    liq = sub["liquid"].to_numpy(dtype=float)
    liq_vol = float(np.sum(q * liq))
    if liq_vol <= 0.0:
        return 0.0
    alc_vol = float(np.sum(q * liq * sub["alcoholic_strength"].to_numpy(dtype=float)))
    return alc_vol / liq_vol


def compute_drink_flavors(recipe: dict[str, int], ing_df: pd.DataFrame) -> np.ndarray:
    names = list(recipe.keys())
    if not names:
        return np.zeros(len(FLAVOR_COLS), dtype=float)
    q = np.array([recipe[n] for n in names], dtype=float)
    sub = ing_df.loc[names]
    flavors = sub[FLAVOR_COLS].to_numpy(dtype=float)
    intensity = np.maximum(sub["intensity"].to_numpy(dtype=float), 0.1)
    q_bar = np.maximum(sub["median_amount_ml"].to_numpy(dtype=float), 1.0)
    w = intensity * (np.maximum(q_bar, 8.0) ** 0.35) * ((np.maximum(q / q_bar, 1e-6)) ** 0.75)
    w_sum = float(np.sum(w))
    return (flavors * w[:, None]).sum(axis=0) / w_sum if w_sum > 0 else np.zeros(len(FLAVOR_COLS), dtype=float)


def compute_pair_compat_stats(
    base_recipe: dict[str, int],
    cand_name: str,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> tuple[float, float, float]:
    """Pure black-box compatibility statistics computed directly from compatibility_matrix.csv."""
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
    """Normalizes optimiser output dicts so tests never depend on optional diagnostic keys."""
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


def evaluate_drink_blackbox(
    opt: ModuleType,
    recipe: dict[str, int],
    pref: dict,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> dict:
    """
    Evaluate a complete drink using opt.evaluate_drink if available, filling in any
    missing metrics from CSVs so Test 12 works even if evaluate_drink is removed.
    """
    names = list(recipe.keys())
    vol_ml = int(sum(recipe.values()))
    abv = compute_drink_abv(recipe, ing_df)
    flavors = compute_drink_flavors(recipe, ing_df)

    if len(names) >= 2:
        M_sub = compat_df.loc[names, names].to_numpy(dtype=float)
        tri_i, tri_j = np.triu_indices(len(names), k=1)
        pair_vals = M_sub[tri_i, tri_j]
        c_mean = float(np.mean(pair_vals))
        c_min = float(np.min(pair_vals))
    else:
        c_mean = 0.50
        c_min = 0.50

    raw_eval = None
    eval_fn = getattr(opt, "evaluate_drink", None)
    if callable(eval_fn):
        try:
            raw_eval = eval_fn(recipe, pref, ing_df, compat_df)
        except Exception:
            raw_eval = None

    if isinstance(raw_eval, dict):
        return {
            "score": float(raw_eval["score"]) if "score" in raw_eval else None,
            "compatibility": float(raw_eval["compatibility"]) if "compatibility" in raw_eval else c_mean,
            "min_compatibility": float(raw_eval["min_compatibility"]) if "min_compatibility" in raw_eval else c_min,
            "strength": float(raw_eval["strength"]) if "strength" in raw_eval else abv,
            "volume_ml": int(raw_eval["volume_ml"]) if "volume_ml" in raw_eval else vol_ml,
            "flavors": np.asarray(raw_eval["flavors"], dtype=float) if "flavors" in raw_eval else flavors,
        }

    return {
        "score": None,
        "compatibility": c_mean,
        "min_compatibility": c_min,
        "strength": abv,
        "volume_ml": vol_ml,
        "flavors": flavors,
    }


def resolve_recipe(
    recipe: dict[str, int],
    ing_index: pd.Index,
    min_ingredients: int = 2,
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

    if missing or len(resolved) < min_ingredients:
        return None, missing
    return resolved, []


def derive_drink_preference(
    recipe: dict[str, int],
    ing_df: pd.DataFrame,
    rng: np.random.Generator | None = None,
    flavor_noise: int = 0,
    abv_noise: float = 0.0,
) -> dict:
    """Derive ground-truth target preference strictly from ingredients.csv."""
    abv = compute_drink_abv(recipe, ing_df)
    f_D = compute_drink_flavors(recipe, ing_df)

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
    """Pick the primary full-pour base spirit using CSV columns alone."""
    spirits = [
        k for k in full_recipe
        if float(ing_df.loc[k, "alcoholic_strength"]) >= SPIRIT_MIN_ABV
        and float(ing_df.loc[k, "median_amount_ml"]) >= SPIRIT_MIN_MEDIAN_ML
    ]
    pool = spirits if spirits else list(full_recipe.keys())
    return max(pool, key=lambda k: (full_recipe[k], float(ing_df.loc[k, "alcoholic_strength"])))


def load_drinks_corpus(
    csv_path: Path | None,
    ing_df: pd.DataFrame,
) -> tuple[dict[str, dict[str, int]], dict[str, float], dict[tuple[str, str], int], dict[tuple[str, str], list[float]]]:
    if csv_path is None or not csv_path.exists():
        return {}, {}, {}, {}
    try:
        df = pd.read_csv(csv_path)
    except Exception:
        return {}, {}, {}, {}

    cols_lower = {c.lower().strip(): c for c in df.columns}
    lower_map = {str(name).strip().lower(): str(name) for name in ing_df.index}
    grouped: dict[str, dict[str, int]] = {}
    ratings: dict[str, float] = {}
    pair_counts: dict[tuple[str, str], int] = defaultdict(int)
    pair_ratings: dict[tuple[str, str], list[float]] = defaultdict(list)

    if "ingredients" in cols_lower:
        ing_col = cols_lower["ingredients"]
        name_col = next((cols_lower[k] for k in ["name", "drink", "drink_name", "cocktail"] if k in cols_lower), None)
        rating_col = cols_lower.get("rating")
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
                r_val = float(row[rating_col]) if rating_col and pd.notna(row.get(rating_col)) else np.nan
                if d_name not in grouped:
                    grouped[d_name] = recipe
                    if not np.isnan(r_val):
                        ratings[d_name] = r_val
                ing_list = sorted(recipe.keys())
                for i in range(len(ing_list)):
                    for j in range(i + 1, len(ing_list)):
                        pair = (ing_list[i], ing_list[j])
                        pair_counts[pair] += 1
                        if not np.isnan(r_val):
                            pair_ratings[pair].append(r_val)
    return grouped, ratings, dict(pair_counts), dict(pair_ratings)


def pair_cooccurrence(
    pair_counts: dict[tuple[str, str], int],
    a: str,
    b: str,
) -> int:
    if a == b:
        return 0
    key = (a, b) if a < b else (b, a)
    return pair_counts.get(key, 0)


def make_pref(abv: float, **flavors: int) -> dict:
    p: dict[str, float | int] = {
        "alcoholic_strength": round(float(abv), 4),
        **{k: 0 for k in FLAVOR_COLS},
    }
    for k, v in flavors.items():
        if k in p:
            p[k] = int(v)
    return p


def print_banner(title: str) -> None:
    print("\n" + "=" * 92)
    print(f"  {title}")
    print("=" * 92)


# ==============================================================================
# TEST 1: DATA & COMPATIBILITY MATRIX AUDIT
# ==============================================================================

def run_data_audit(ing_df: pd.DataFrame, compat_df: pd.DataFrame) -> dict:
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

    print(f"Ingredients loaded: {n} | Matrix shape: {M.shape}")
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
    names = ing_df.index.to_numpy()

    print("\nHighest mean-compatibility ingredients (potential universal hubs):")
    for idx in np.argsort(row_means)[::-1][:5]:
        print(f"  - {names[idx]:<28} mean={row_means[idx]:.3f}  median={row_medians[idx]:.3f}")
    print("Lowest mean-compatibility ingredients (frequently avoided):")
    for idx in np.argsort(row_means)[:5]:
        print(f"  - {names[idx]:<28} mean={row_means[idx]:.3f}  median={row_medians[idx]:.3f}")

    issues = []
    if nan_count > 0 or out_of_bounds > 0 or max_asym > 1e-6:
        issues.append(f"Matrix integrity issue (NaN={nan_count}, OOB={out_of_bounds}, asym={max_asym:.6f})")
    bad_med = ing_df[ing_df["median_amount_ml"] <= 0]
    if len(bad_med):
        issues.append(f"median_amount_ml <= 0: {bad_med.index.tolist()[:8]}")
    if "q25_ml" in ing_df.columns and "q75_ml" in ing_df.columns:
        inv_band = ing_df[(ing_df["q25_ml"] > ing_df["median_amount_ml"]) | (ing_df["q75_ml"] < ing_df["median_amount_ml"])]
        if len(inv_band):
            issues.append(f"Inverted pour band: {inv_band.index.tolist()[:8]}")
    bad_int = ing_df[ing_df["intensity"] <= 0]
    if len(bad_int):
        issues.append(f"intensity <= 0: {bad_int.index.tolist()[:8]}")
    bad_abv = ing_df[(ing_df["alcoholic_strength"] < 0) | (ing_df["alcoholic_strength"] > 1)]
    if len(bad_abv):
        issues.append(f"alcoholic_strength outside [0,1]: {bad_abv.index.tolist()[:8]}")

    if issues:
        print("\n[!] Warnings found:")
        for msg in issues:
            print(f"  * {msg}")
    else:
        print("\n[OK] All ingredient & matrix sanity checks passed.")

    status = "PASS" if not issues else "FAIL"
    return {
        "status": status,
        "n_ingredients": n,
        "max_asymmetry": max_asym,
        "issues": issues,
        "summary": f"{n} ingredients, asym={max_asym:.6f}, {len(issues)} issues",
    }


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
) -> tuple[pd.DataFrame, dict]:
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
                        base_ev = eval_fn(partial_recipe, pref, ing_df, compat_df)
                        if isinstance(base_ev, dict) and "score" in base_ev:
                            base_score = float(base_ev["score"])
                    except Exception:
                        base_score = None

                raw_ranked = opt.find_best_additions(partial_recipe, pref, ing_df, compat_df, top_n=n_all)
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
        return res_df, {"status": "WARN", "summary": "No drinks evaluated"}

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
    pos_delta = float(np.mean(valid_deltas > 0)) * 100 if len(valid_deltas) > 0 else None
    delta_str = f" | Positive Delta Rate: {pos_delta:.1f}%" if pos_delta is not None else ""

    print(f"Evaluated {len(res_df)} holdout cases across {res_df['drink'].nunique()} drinks ({n_all} ingredients in DB):")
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
    ).sort_values("mean_rank", ascending=False).head(6)

    print("\nHardest Holdouts:")
    for _, w in worst.iterrows():
        gap_s = f"gap={w['gap']:6.2f} | " if pd.notna(w["gap"]) else ""
        print(
            f"  - {w['drink']:<20} missing {w['holdout']:<20} | "
            f"avg rank {w['mean_rank']:6.1f} | PairMean={w['pair_m']:.3f} PairMin={w['pair_min']:.3f} | "
            f"{gap_s}beat by {w['top1']}"
        )

    if "EXACT" in label:
        status = "PASS" if (hit1 >= 80.0 and hit5 >= 95.0) else ("WARN" if hit1 >= 65.0 else "FAIL")
    elif "NOISY" in label:
        status = "PASS" if (hit1 >= 55.0 and hit5 >= 88.0) else ("WARN" if hit1 >= 40.0 else "FAIL")
    else:
        status = "PASS" if (hit1 >= 42.0 and hit10 >= 78.0) else ("WARN" if hit1 >= 28.0 else "FAIL")

    return res_df, {
        "status": status,
        "hit1": round(hit1, 1),
        "hit3": round(hit3, 1),
        "hit5": round(hit5, 1),
        "hit10": round(hit10, 1),
        "mrr": round(mrr, 4),
        "med_rel_err": round(med_rel_err, 1),
        "summary": f"Hit@1={hit1:.1f}%, Hit@5={hit5:.1f}%, MRR={mrr:.4f}, QtyErr={med_rel_err:.1f}%",
    }


# ==============================================================================
# TEST 3: SINGLE-SPIRIT SEED COMPLETION
# ==============================================================================

def run_seed_completion_test(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> dict:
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

    arr = np.array(best_remaining_ranks, dtype=float)
    top5_1 = float(np.mean(arr <= 5) * 100) if len(arr) else 0.0
    top10_1 = float(np.mean(arr <= 10) * 100) if len(arr) else 0.0
    print(
        f"\n1-Step Summary ({len(arr)} drinks >= 3 ingredients): "
        f"Best remaining in Top-5: {top5_1:.1f}% | Top-10: {top10_1:.1f}% | "
        f"Median Best Rank: {np.median(arr):.1f} | Median Avg Rem Rank: {np.median(mean_remaining_ranks):.1f}"
    )

    la_top5_pct = None
    la_top10_pct = None
    la_fn = getattr(opt, "find_best_additions_lookahead", None)
    if callable(la_fn):
        la_top5 = la_top10 = la_total = 0
        for drink_name, full_recipe in drinks.items():
            if len(full_recipe) < 3:
                continue
            la_total += 1
            seed_ing = select_base_spirit_seed(full_recipe, ing_df)
            seed_recipe = {seed_ing: full_recipe[seed_ing]}
            remaining = set(full_recipe.keys()) - {seed_ing}
            pref = derive_drink_preference(full_recipe, ing_df)
            top10_la = la_fn(seed_recipe, pref, ing_df, compat_df, top_n=10)
            la_names = [r["ingredient"] for r in top10_la]
            if any(x in remaining for x in la_names[:5]):
                la_top5 += 1
            if any(x in remaining for x in la_names[:10]):
                la_top10 += 1
        if la_total:
            la_top5_pct = 100.0 * la_top5 / la_total
            la_top10_pct = 100.0 * la_top10 / la_total
            print(
                f"2-Step Lookahead Summary ({la_total} drinks): "
                f"Best remaining in Top-5: {la_top5_pct:.1f}% | Top-10: {la_top10_pct:.1f}%"
            )

    best_top5 = max(top5_1, la_top5_pct or 0.0)
    status = "PASS" if best_top5 >= 80.0 else ("WARN" if best_top5 >= 65.0 else "FAIL")
    la_str = f" | 2-step Top-5={la_top5_pct:.1f}%" if la_top5_pct is not None else ""
    return {
        "status": status,
        "1step_top5": round(top5_1, 1),
        "1step_top10": round(top10_1, 1),
        "2step_top5": round(la_top5_pct, 1) if la_top5_pct is not None else None,
        "summary": f"1-step Top-5={top5_1:.1f}%, Top-10={top10_1:.1f}%{la_str}",
    }


# ==============================================================================
# TEST 4: PREFERENCE SENSITIVITY & MONOTONICITY SWEEP
# ==============================================================================

def run_preference_sensitivity_test(
    opt: ModuleType,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> dict:
    print_banner("TEST 4: PREFERENCE SENSITIVITY & MONOTONICITY SWEEP")

    citrus_bases_raw = [{"Vodka": 45, "Lime Juice": 20}, {"Gin": 45, "Lime Juice": 20}, {"Rum": 45, "Lime Juice": 20}]
    sweet_bases_raw = [{"Vodka": 45, "Simple Syrup": 15}, {"Gin": 45, "Simple Syrup": 15}, {"Rum": 45, "Simple Syrup": 15}]
    citrus_bases = [r for b in citrus_bases_raw for r, _ in [resolve_recipe(b, ing_df.index)] if r]
    sweet_bases = [r for b in sweet_bases_raw for r, _ in [resolve_recipe(b, ing_df.index)] if r]
    all_bases = citrus_bases + sweet_bases

    neutral_pref = {"alcoholic_strength": 0.15, **{k: 3 for k in FLAVOR_COLS}}
    hdr = f"{'Dimension':<20} {'Low Target':>10} {'High Target':>11} {'Avg Attr @Low':>14} {'Avg Attr @High':>15} {'Shift':>9}  {'Status'}"
    print(hdr)
    print("-" * len(hdr))

    ok_count = 0
    weak_dims = []
    flat_dims = []

    for dim in FLAVOR_COLS:
        dim_bases = sweet_bases if (dim == "sourness" and sweet_bases) else (
            citrus_bases if (dim == "sweetness" and citrus_bases) else all_bases
        )
        low_vals, high_vals = [], []
        for base in dim_bases:
            top_low = opt.find_best_additions(base, {**neutral_pref, dim: 0}, ing_df, compat_df, top_n=5)
            top_high = opt.find_best_additions(base, {**neutral_pref, dim: 9}, ing_df, compat_df, top_n=5)
            low_vals.extend(float(ing_df.loc[r["ingredient"], dim]) for r in top_low)
            high_vals.extend(float(ing_df.loc[r["ingredient"], dim]) for r in top_high)

        m_low, m_high = float(np.mean(low_vals)), float(np.mean(high_vals))
        shift = m_high - m_low
        if shift >= 1.5:
            st = "OK"
            ok_count += 1
        elif shift > 0.2:
            st = "WEAK"
            weak_dims.append(dim)
        else:
            st = "FLAT/INVERTED [!]"
            flat_dims.append(dim)
        print(f"{dim:<20} {'0':>10} {'9':>11} {m_low:>14.2f} {m_high:>15.2f} {shift:>+9.2f}  {st}")

    abv_low_res, abv_high_res = [], []
    for base in all_bases:
        top_low = [enrich_recommendation(r, base, ing_df, compat_df) for r in opt.find_best_additions(base, {**neutral_pref, "alcoholic_strength": 0.05}, ing_df, compat_df, top_n=5)]
        top_high = [enrich_recommendation(r, base, ing_df, compat_df) for r in opt.find_best_additions(base, {**neutral_pref, "alcoholic_strength": 0.35}, ing_df, compat_df, top_n=5)]
        abv_low_res.extend(r["resulting_strength"] * 100.0 for r in top_low)
        abv_high_res.extend(r["resulting_strength"] * 100.0 for r in top_high)

    m_low, m_high = float(np.mean(abv_low_res)), float(np.mean(abv_high_res))
    shift = m_high - m_low
    if shift >= 4.0:
        st = "OK"
        ok_count += 1
    elif shift > 1.0:
        st = "WEAK"
        weak_dims.append("ABV")
    else:
        st = "FLAT/INVERTED [!]"
        flat_dims.append("ABV")
    print(f"{'ABV (resulting %)':<20} {'5.0%':>10} {'35.0%':>11} {m_low:>13.1f}% {m_high:>14.1f}% {shift:>+8.1f}%  {status if False else st}")

    total_dims = len(FLAVOR_COLS) + 1
    status = "PASS" if (not flat_dims and ok_count >= total_dims - 1) else ("WARN" if not flat_dims else "FAIL")
    return {
        "status": status,
        "ok_dims": ok_count,
        "total_dims": total_dims,
        "weak_dims": weak_dims,
        "flat_dims": flat_dims,
        "summary": f"{ok_count}/{total_dims} strong monotonic axes (weak={weak_dims}, flat={flat_dims})",
    }


# ==============================================================================
# TEST 5 & 6: STRESS DIAGNOSTICS (QUANTITY, HUB BIAS & COMPATIBILITY)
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
) -> dict:
    print_banner(title)
    n_dims = len(FLAVOR_COLS)

    top5_counts: Counter = Counter()
    ratios = []
    hit_min = hit_max = total_recs = 0
    pair_soft_leaks = pair_clash_leaks = whole_soft_leaks = 0

    for _ in range(n_trials):
        base = base_pool[int(rng.integers(0, len(base_pool)))]
        flav_vals = {k: int(rng.integers(0, 10)) for k in FLAVOR_COLS}
        if sparse:
            n_zero = int(rng.integers(SPARSE_ZERO_MIN, SPARSE_ZERO_MAX + 1))
            for dim in rng.choice(FLAVOR_COLS, size=min(n_zero, n_dims - 1), replace=False):
                flav_vals[str(dim)] = 0

        pref = {"alcoholic_strength": round(float(rng.uniform(0.05, 0.35)), 3), **flav_vals}
        raw_top10 = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=10)
        for rank_idx, raw_rec in enumerate(raw_top10):
            rec = enrich_recommendation(raw_rec, base, ing_df, compat_df)
            total_recs += 1
            ing = rec["ingredient"]
            med = float(ing_df.loc[ing, "median_amount_ml"])
            ratios.append(rec["optimal_amount_ml"] / max(1e-9, med))
            if rec["optimal_amount_ml"] <= rec["q_min_ml"] and rec["q_min_ml"] < rec["q_max_ml"]:
                hit_min += 1
            if rec["optimal_amount_ml"] >= rec["q_max_ml"] and rec["q_min_ml"] < rec["q_max_ml"]:
                hit_max += 1

            if rec["whole_compat"] < SOFT_COMPAT_THRESHOLD:
                whole_soft_leaks += 1
            if rec["mean_pair_compat"] < SOFT_COMPAT_THRESHOLD:
                pair_soft_leaks += 1
            if rec["min_pair_compat"] < CLASH_COMPAT_THRESHOLD:
                pair_clash_leaks += 1
            if rank_idx < 5:
                top5_counts[ing] += 1

    ratios_arr = np.array(ratios, dtype=float)
    ceil_pct = 100.0 * hit_max / max(1, total_recs)
    floor_pct = 100.0 * hit_min / max(1, total_recs)
    pair_leak_pct = 100.0 * pair_soft_leaks / max(1, total_recs)
    max_hub_pct = (100.0 * top5_counts.most_common(1)[0][1] / n_trials) if top5_counts else 0.0

    print("Quantity Realism across Top-10 recommendations:")
    print(
        f"  opt_ml / median_ml: p10={np.percentile(ratios_arr, 10):.2f}x | "
        f"median={np.median(ratios_arr):.2f}x | p90={np.percentile(ratios_arr, 90):.2f}x"
    )
    print(
        f"  Floor-hugging: {hit_min}/{total_recs} ({floor_pct:.1f}%) | "
        f"Ceiling-slamming: {hit_max}/{total_recs} ({ceil_pct:.1f}%)"
    )
    print("\nCompatibility Integrity (evaluated directly from compatibility_matrix.csv):")
    print(
        f"  Pair-Mean < {SOFT_COMPAT_THRESHOLD:.2f}: {pair_soft_leaks}/{total_recs} ({pair_leak_pct:.1f}%) | "
        f"Worst-Pair < {CLASH_COMPAT_THRESHOLD:.2f}: {pair_clash_leaks}/{total_recs} | "
        f"Whole-Drink < {SOFT_COMPAT_THRESHOLD:.2f}: {whole_soft_leaks}/{total_recs}"
    )
    print(f"\nMost Frequently Recommended in Top-5 (out of {n_trials} queries):")
    for ing, cnt in top5_counts.most_common(8):
        pct = 100.0 * cnt / n_trials
        flag = "  [!] DOMINANT" if pct >= 50.0 else ""
        print(f"  - {ing:<28} {cnt:>3d} / {n_trials} ({pct:5.1f}%){flag}")

    status = "PASS"
    if pair_clash_leaks > 0 or ceil_pct > 5.0:
        status = "FAIL"
    elif pair_leak_pct > 3.0 or floor_pct > 15.0 or max_hub_pct >= 50.0:
        status = "WARN"

    return {
        "status": status,
        "ceil_pct": round(ceil_pct, 1),
        "floor_pct": round(floor_pct, 1),
        "pair_leak_pct": round(pair_leak_pct, 1),
        "pair_clash_leaks": pair_clash_leaks,
        "max_hub_pct": round(max_hub_pct, 1),
        "summary": f"Ceil={ceil_pct:.1f}%, PairLeaks={pair_leak_pct:.1f}%, SevereClash={pair_clash_leaks}, MaxHub={max_hub_pct:.1f}%",
    }


def run_stress_diagnostics(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    rng: np.random.Generator,
    n_trials: int = RANDOM_STRESS_TRIALS,
    include_uniform: bool = True,
) -> tuple[dict, dict | None]:
    base_pool = []
    for recipe in drinks.values():
        keys = list(recipe.keys())
        if len(keys) >= 2:
            base_pool.append({keys[0]: recipe[keys[0]], keys[1]: recipe[keys[1]]})
        if len(keys) >= 4:
            base_pool.append({keys[0]: recipe[keys[0]], keys[1]: recipe[keys[1]], keys[2]: recipe[keys[2]]})

    sparse_res = _run_stress_pass(
        opt, base_pool, ing_df, compat_df, rng, n_trials=n_trials, sparse=True,
        title=f"TEST 5 & 6 (SPARSE REALISTIC): QUANTITY, HUB BIAS & COMPATIBILITY ({n_trials} QUERIES)",
    )
    dense_res = None
    if include_uniform:
        dense_res = _run_stress_pass(
            opt, base_pool, ing_df, compat_df, rng, n_trials=n_trials, sparse=False,
            title=f"TEST 5 & 6 (UNIFORM DENSE STRESS): QUANTITY, HUB BIAS & COMPATIBILITY ({n_trials} QUERIES)",
        )
    return sparse_res, dense_res


# ==============================================================================
# TEST 7: SCORE CONSISTENCY AUDIT (OPTIONAL evaluate_drink vs find_best_additions)
# ==============================================================================

def run_score_consistency_audit(
    opt: ModuleType,
    drinks: dict[str, dict[str, int]],
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> dict:
    print_banner("TEST 7: SCORE CONSISTENCY AUDIT (evaluate_drink vs find_best_additions)")
    eval_fn = getattr(opt, "evaluate_drink", None)
    if not callable(eval_fn):
        print("[SKIP] evaluate_drink() is not exposed by this optimiser.")
        return {"status": "PASS", "summary": "Skipped (evaluate_drink not exposed in black-box API)"}

    n_all = len(ing_df)
    checked = mismatches = 0
    max_diff = 0.0

    for drink_name, full_recipe in list(drinks.items())[:10]:
        keys = list(full_recipe.keys())
        base = {k: full_recipe[k] for k in keys[:-1]}
        pref = derive_drink_preference(full_recipe, ing_df)
        ranked = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=n_all)
        if not ranked or "score" not in ranked[0]:
            print("[SKIP] find_best_additions() output does not include 'score'.")
            return {"status": "PASS", "summary": "Skipped ('score' key not exposed in black-box API)"}

        for rec in ranked[:5] + ranked[-5:]:
            cand_recipe = {**base, rec["ingredient"]: int(round(float(rec["optimal_amount_ml"])))}
            eval_res = eval_fn(cand_recipe, pref, ing_df, compat_df)
            if not isinstance(eval_res, dict) or "score" not in eval_res:
                print("[SKIP] evaluate_drink() output does not include 'score'.")
                return {"status": "PASS", "summary": "Skipped (evaluate_drink 'score' not exposed)"}
            diff = abs(float(eval_res["score"]) - float(rec["score"]))
            max_diff = max(max_diff, diff)
            checked += 1
            if diff > 1e-6:
                mismatches += 1

    la_checked = la_mismatches = 0
    la_max_diff = 0.0
    la_fn = getattr(opt, "find_best_additions_lookahead", None)
    if callable(la_fn):
        for drink_name, full_recipe in list(drinks.items())[:5]:
            seed = select_base_spirit_seed(full_recipe, ing_df)
            base = {seed: full_recipe[seed]}
            pref = derive_drink_preference(full_recipe, ing_df)
            la_recs = la_fn(base, pref, ing_df, compat_df, top_n=5)
            for rec in la_recs:
                if "score" not in rec:
                    continue
                cand_recipe = {**base, rec["ingredient"]: int(round(float(rec["optimal_amount_ml"])))}
                eval_res = eval_fn(cand_recipe, pref, ing_df, compat_df)
                diff = abs(float(eval_res["score"]) - float(rec["score"]))
                la_max_diff = max(la_max_diff, diff)
                la_checked += 1
                if diff > 1e-6:
                    la_mismatches += 1

    total_mm = mismatches + la_mismatches
    status = "PASS" if total_mm == 0 else "FAIL"
    print(f"1-Step Audit:    checked {checked} recs (top-5 + bottom-5) | max diff = {max_diff:.8f}")
    if la_checked:
        print(f"Lookahead Audit: checked {la_checked} step-1 recs across 5 seeds | max diff = {la_max_diff:.8f}")
    print(f"Status: {'[OK] Exact numerical parity!' if total_mm == 0 else f'[!] {total_mm} mismatches found'}")

    return {
        "status": status,
        "max_diff": max(max_diff, la_max_diff),
        "mismatches": total_mm,
        "summary": f"max_diff={max(max_diff, la_max_diff):.8f} ({total_mm} mismatches across {checked + la_checked} checks)",
    }


# ==============================================================================
# TEST 8: CULINARY WEIRDNESS & INCOMPATIBLE-CATEGORY GUARD
# ==============================================================================

def run_weirdness_guard_test(
    opt: ModuleType,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> dict:
    print_banner("TEST 8: CULINARY WEIRDNESS & INCOMPATIBLE-CATEGORY GUARD")

    scenarios = [
        # --- Acid + Dairy curdling traps ---
        ("Acid/Dairy: Gin+Lime Crisp",       {"Gin": 50, "Lime Juice": 25},
         make_pref(0.16, sweetness=4, sourness=5, herbalness=3), DAIRY_CURDLE_SET, 10, "forbid"),
        ("Acid/Dairy: Tequila+Grapefruit",   {"Tequila": 50, "Grapefruit Juice": 80},
         make_pref(0.12, sweetness=3, sourness=5, fruitiness=5, fizziness=5), DAIRY_CURDLE_SET, 10, "forbid"),
        ("Acid/Dairy: Vodka+Tonic",          {"Vodka": 50, "Tonic Water": 110},
         make_pref(0.12, sourness=4, bitterness=3, fizziness=6), DAIRY_CURDLE_SET, 10, "forbid"),
        ("Acid/Dairy: Rum+Lemon+Soda",       {"Rum": 50, "Lemon Juice": 25, "Club Soda": 60},
         make_pref(0.13, sweetness=4, sourness=5, fizziness=5), DAIRY_CURDLE_SET, 10, "forbid"),

        # --- Savory / Pungent in Sweet / Fruity / Dessert traps ---
        ("Savory/Fruit: Rum+Pineapple",      {"Rum": 50, "Pineapple Juice": 90},
         make_pref(0.14, sweetness=6, fruitiness=7, sourness=2), SAVORY_PUNGENT_SET, 10, "forbid"),
        ("Savory/Fruit: Vodka+Cranberry",    {"Vodka": 45, "Cranberry Juice": 60},
         make_pref(0.15, sweetness=4, sourness=4, fruitiness=6), SAVORY_PUNGENT_SET, 10, "forbid"),
        ("Savory/Dessert: CoffeeLiq+Cream",  {"Coffee Liqueur": 45, "Cream": 30},
         make_pref(0.18, sweetness=6, bitterness=2), SAVORY_PUNGENT_SET, 10, "forbid"),
        ("Savory/Sweet: Whiskey+Honey",      {"Whiskey": 55, "Honey Syrup": 15},
         make_pref(0.24, sweetness=5, sourness=4), SAVORY_PUNGENT_SET, 10, "forbid"),

        # --- Coffee / Chocolate / Stout in Crisp Citrus Highballs ---
        ("Coffee/Citrus: Gin+Tonic",         {"Gin": 50, "Tonic Water": 100},
         make_pref(0.12, sourness=4, bitterness=3, herbalness=4, fizziness=6), COFFEE_CHOC_STOUT_SET, 10, "forbid"),
        ("Coffee/Citrus: Tequila+Lime",      {"Tequila": 50, "Lime Juice": 25},
         make_pref(0.18, sweetness=4, sourness=6, fruitiness=2), COFFEE_CHOC_STOUT_SET, 10, "forbid"),
        ("Coffee/Citrus: Vodka+ClubSoda",    {"Vodka": 50, "Club Soda": 100},
         make_pref(0.12, sourness=4, fruitiness=4, fizziness=6), COFFEE_CHOC_STOUT_SET, 10, "forbid"),
        ("Coffee/Wine: WhiteWine+Peach",     {"White Wine": 90, "Peach Schnapps": 25},
         make_pref(0.10, sweetness=5, fruitiness=6, fizziness=4), COFFEE_CHOC_STOUT_SET, 10, "forbid"),

        # --- Novelty / Energy Drink / Brand Soda leakage on classic craft builds ---
        ("Novelty: Whiskey+SweetVermouth",   {"Whiskey": 50, "Sweet Vermouth": 25},
         make_pref(0.28, sweetness=4, bitterness=5, herbalness=3), NOVELTY_BRAND_SODA_SET, 5, "forbid"),
        ("Novelty: Gin+Elderflower",         {"Gin": 50, "Elderflower Liqueur": 20},
         make_pref(0.18, sweetness=4, sourness=4, herbalness=4), NOVELTY_BRAND_SODA_SET, 5, "forbid"),
        ("Novelty: Rum+Lime+SimpleSyrup",    {"Rum": 50, "Lime Juice": 25, "Simple Syrup": 15},
         make_pref(0.15, sweetness=4, sourness=5, herbalness=4, fizziness=4), NOVELTY_BRAND_SODA_SET, 5, "forbid"),
        ("Novelty: Tequila+TripleSec",       {"Tequila": 50, "Triple Sec": 20},
         make_pref(0.22, sweetness=4, sourness=6, fruitiness=3), NOVELTY_BRAND_SODA_SET, 5, "forbid"),

        # --- Mocktail 0% ABV Purity ---
        ("Mocktail 0%: Lime+GingerBeer",     {"Lime Juice": 20, "Ginger Beer": 120},
         make_pref(0.0, sweetness=4, sourness=4, spiciness=4, herbalness=3, fizziness=6), set(), 5, "mocktail"),
        ("Mocktail 0%: Pineapple+Coconut",   {"Pineapple Juice": 90, "Coconut Cream": 30},
         make_pref(0.0, sweetness=7, fruitiness=7, sourness=2), set(), 5, "mocktail"),
        ("Mocktail 0%: Cranberry+Orange",    {"Cranberry Juice": 60, "Orange Juice": 60},
         make_pref(0.0, sweetness=5, sourness=4, fruitiness=7, fizziness=4), set(), 5, "mocktail"),
        ("Mocktail 0%: Mint+Lime+Syrup",     {"Mint": 4, "Lime Juice": 25, "Simple Syrup": 15},
         make_pref(0.0, sweetness=4, sourness=5, herbalness=5, fizziness=7), set(), 5, "mocktail"),

        # --- Positive Controls (savory/dairy SHOULD appear when genuinely requested!) ---
        ("Control+: Bloody Mary Savory",     {"Vodka": 50, "Tomato Juice": 120},
         make_pref(0.10, sourness=4, spiciness=7, herbalness=2),
         {"Tabasco Sauce", "Lemon Juice", "Celery Bitters", "Lime Juice", "Olive"}, 5, "allow_control"),
        ("Control+: White Russian Creamy",   {"Vodka": 45, "Coffee Liqueur": 25},
         make_pref(0.20, sweetness=5, bitterness=2),
         {"Cream", "Half-And-Half", "Milk", "Whipped Cream", "Irish Cream"}, 5, "allow_control"),
    ]

    hdr = f"{'Scenario':<34} {'Mode':<10} {'TopK':>4} {'Status':<7}  {'Details / Violators (or Matched)'}"
    print(hdr)
    print("-" * len(hdr))

    passed = failed = 0
    failures = []

    for name, raw_base, pref, target_set, top_k, mode in scenarios:
        base, missing = resolve_recipe(raw_base, ing_df.index, min_ingredients=1)
        if base is None:
            print(f"{name:<34} {mode:<10} {top_k:>4d} {'SKIP':<7}  missing {missing}")
            continue

        raw_recs = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=top_k)
        recs = [enrich_recommendation(r, base, ing_df, compat_df) for r in raw_recs]
        rec_names = [r["ingredient"] for r in recs]

        if mode == "forbid":
            hits = [
                f"{r['ingredient']} (#{i+1}, {r['optimal_amount_ml']}ml, PairMean={r['mean_pair_compat']:.2f})"
                for i, r in enumerate(recs) if r["ingredient"] in target_set
            ]
            ok = len(hits) == 0
            detail = "Clean — Top-3: " + ", ".join(rec_names[:3]) if ok else "FORBIDDEN: " + "; ".join(hits)
        elif mode == "mocktail":
            booze = [
                f"{r['ingredient']} (#{i+1}, {ing_df.loc[r['ingredient'], 'alcoholic_strength']*100:.0f}% ABV)"
                for i, r in enumerate(recs)
                if float(ing_df.loc[r["ingredient"], "alcoholic_strength"]) > 0.01
            ]
            ok = len(booze) == 0
            detail = "0% Clean — Top-3: " + ", ".join(rec_names[:3]) if ok else "BOOZE LEAK: " + "; ".join(booze)
        else:
            hits = [f"{r['ingredient']} (#{i+1})" for i, r in enumerate(recs) if r["ingredient"] in target_set]
            ok = len(hits) > 0
            detail = "Matched: " + ", ".join(hits) if ok else "Missed expected — got: " + ", ".join(rec_names[:5])

        if ok:
            passed += 1
        else:
            failed += 1
            failures.append((name, detail))

        print(f"{name[:34]:<34} {mode:<10} {top_k:>4d} {'PASS' if ok else 'FAIL':<7}  {detail}")

    total = passed + failed
    print(f"\nWeirdness Guard Summary: {passed}/{total} scenarios passed ({failed} violations).")
    status = "PASS" if failed == 0 else ("WARN" if failed <= 2 else "FAIL")
    return {
        "status": status,
        "passed": passed,
        "total": total,
        "failures": failures,
        "summary": f"{passed}/{total} culinary guard & control traps passed",
    }


# ==============================================================================
# TEST 9: DIVERSE & OFF-BEAT COMBINATIONS — SENSEMAKING INSPECTION
# ==============================================================================

def run_diverse_combinations_test(
    opt: ModuleType,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    pair_counts: dict[tuple[str, str], int],
) -> dict:
    print_banner("TEST 9: DIVERSE & OFF-BEAT COMBINATIONS (SENSEMAKING INSPECTION)")

    diverse_cases = [
        ("Tiki: Rum + Orgeat + Lime",
         {"Rum": 50, "Orgeat Syrup": 15, "Lime Juice": 25},
         make_pref(0.18, sweetness=5, sourness=4, fruitiness=4)),
        ("Spiced Rum: Rum + Allspice Dram",
         {"Rum": 50, "Allspice Dram": 10},
         make_pref(0.16, sweetness=5, sourness=4, spiciness=5)),
        ("Espresso Cocktail: Vodka + Espresso",
         {"Vodka": 45, "Espresso": 30},
         make_pref(0.20, sweetness=6, bitterness=4)),
        ("Autumn Whiskey: Whiskey + Maple",
         {"Whiskey": 55, "Maple Syrup": 15},
         make_pref(0.25, sweetness=4, bitterness=4, spiciness=2)),
        ("Aperitivo Spritz: Aperol + Champagne",
         {"Aperol": 45, "Champagne": 90},
         make_pref(0.10, sweetness=4, bitterness=4, fizziness=7)),
        ("Low-ABV Floral: Lillet + Grapefruit",
         {"Lillet Blanc": 50, "Grapefruit Juice": 60},
         make_pref(0.09, sweetness=3, sourness=4, bitterness=3, herbalness=3, fizziness=5)),
        ("Garden Herbal: Gin + Basil + Cucumber",
         {"Gin": 50, "Basil": 5, "Cucumber": 20},
         make_pref(0.15, sweetness=3, sourness=5, herbalness=6)),
        ("Smoky/Spicy: Tequila + Agave",
         {"Tequila": 50, "Agave Syrup": 15},
         make_pref(0.18, sweetness=4, sourness=5, spiciness=5, smokiness=4)),
        ("Split-Base: Whiskey + Cognac",
         {"Whiskey": 30, "Cognac": 30},
         make_pref(0.30, sweetness=3, bitterness=4, herbalness=3)),
        ("Dessert Creamy: Rum + Coconut Cream",
         {"Rum": 50, "Coconut Cream": 30},
         make_pref(0.15, sweetness=7, fruitiness=6)),
        ("Mocktail Herbal: Cucumber + Mint",
         {"Cucumber": 20, "Mint": 4},
         make_pref(0.0, sweetness=3, sourness=4, herbalness=5, fizziness=7)),
        ("Awkward: Gin + Coffee Liqueur",
         {"Gin": 40, "Coffee Liqueur": 25},
         make_pref(0.20, sweetness=4, bitterness=4, herbalness=3)),
        ("Awkward: Whiskey + Pineapple Juice",
         {"Whiskey": 45, "Pineapple Juice": 60},
         make_pref(0.14, sweetness=5, sourness=4, fruitiness=5)),
        ("Awkward: Tequila + Sweet Vermouth",
         {"Tequila": 45, "Sweet Vermouth": 25},
         make_pref(0.22, sweetness=4, bitterness=5, herbalness=4)),
        ("Awkward: Rum + Campari",
         {"Rum": 40, "Campari": 25},
         make_pref(0.16, sweetness=4, sourness=4, bitterness=5, fruitiness=5)),
        ("Awkward: Vodka + Green Chartreuse",
         {"Vodka": 40, "Green Chartreuse": 20},
         make_pref(0.22, sweetness=4, sourness=5, herbalness=6)),
    ]

    total_recs = 0
    clashes = 0
    novelty_leaks = 0
    corpus_supported = 0
    pair_mean_list = []

    for label, raw_base, pref in diverse_cases:
        base, _ = resolve_recipe(raw_base, ing_df.index, min_ingredients=1)
        if base is None:
            continue
        raw_top5 = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=5)
        top5 = [enrich_recommendation(r, base, ing_df, compat_df) for r in raw_top5]
        base_str = " + ".join(f"{k}({v}ml)" for k, v in base.items())
        print(f"\n[{label}]  Base: {base_str}  |  Target ABV: {pref['alcoholic_strength']*100:.0f}%")
        for rank, r in enumerate(top5, start=1):
            ing = r["ingredient"]
            total_recs += 1
            p_mean = r["mean_pair_compat"]
            p_min = r["min_pair_compat"]
            pair_mean_list.append(p_mean)
            flags = []
            if p_min < 0.35 or p_mean < SOFT_COMPAT_THRESHOLD:
                clashes += 1
                flags.append("LOW_COMPAT")
            if ing in NOVELTY_BRAND_SODA_SET:
                novelty_leaks += 1
                flags.append("NOVELTY")
            if pref["alcoholic_strength"] == 0.0 and float(ing_df.loc[ing, "alcoholic_strength"]) > 0.01:
                flags.append("BOOZE_IN_0%")

            cooc_str = ""
            if pair_counts:
                counts = [pair_cooccurrence(pair_counts, b, ing) for b in base]
                n_sup = sum(1 for c in counts if c > 0)
                if n_sup > 0:
                    corpus_supported += 1
                cooc_str = f"cooc={n_sup}/{len(base)} (min={min(counts)})"

            flag_str = f"  [!] {','.join(flags)}" if flags else ""
            print(
                f"  #{rank} {ing:<26} {r['optimal_amount_ml']:>3d}ml | "
                f"PairMean={p_mean:.3f} PairMin={p_min:.3f} | ABV->{r['resulting_strength']*100:4.1f}% | "
                f"{cooc_str}{flag_str}"
            )

    mean_pm = float(np.mean(pair_mean_list)) if pair_mean_list else 0.0
    sup_pct = (100.0 * corpus_supported / total_recs) if (pair_counts and total_recs) else None
    print("\nDiverse Combinations Summary:")
    print(
        f"  Top-5 mean PairMean={mean_pm:.3f} | Low-compat/clashes: {clashes}/{total_recs} | "
        f"Novelty leaks: {novelty_leaks}/{total_recs}"
        + (f" | Corpus-supported: {sup_pct:.1f}%" if sup_pct is not None else "")
    )

    status = "PASS" if (clashes == 0 and novelty_leaks <= 1) else ("WARN" if clashes <= 3 and novelty_leaks <= 3 else "FAIL")
    return {
        "status": status,
        "mean_pair_compat": round(mean_pm, 3),
        "clashes": clashes,
        "novelty_leaks": novelty_leaks,
        "corpus_supported_pct": round(sup_pct, 1) if sup_pct is not None else None,
        "summary": f"mean PairMean={mean_pm:.3f}, clashes={clashes}/{total_recs}, novelty={novelty_leaks}/{total_recs}",
    }


# ==============================================================================
# TEST 10: EMPIRICAL PLAUSIBILITY VS. REAL RECIPE CORPUS (drinks.csv)
# ==============================================================================

def run_empirical_plausibility_test(
    opt: ModuleType,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    all_corpus_drinks: dict[str, dict[str, int]],
    pair_counts: dict[tuple[str, str], int],
    pair_ratings: dict[tuple[str, str], list[float]],
    drink_counts: dict[str, int],
    rng: np.random.Generator,
    n_queries: int = 50,
) -> dict:
    print_banner(f"TEST 10: EMPIRICAL PLAUSIBILITY VS. REAL CORPUS ({len(all_corpus_drinks)} DRINKS)")
    if not all_corpus_drinks or not pair_counts:
        print("drinks.csv not found or empty — skipping empirical co-occurrence test.")
        return {"status": "WARN", "summary": "Skipped (drinks.csv unavailable)"}

    drink_keys = list(all_corpus_drinks.keys())
    sampled_keys = rng.choice(drink_keys, size=min(n_queries, len(drink_keys)), replace=False)

    total_recs = 0
    any_support = 0
    full_support = 0
    zero_support = 0
    suspicious_anomalies = []
    matched_ratings = []

    for dk in sampled_keys:
        full_rec = all_corpus_drinks[str(dk)]
        items = list(full_rec.items())
        keep_n = 3 if len(items) >= 4 else 2
        idx_keep = rng.choice(len(items), size=min(keep_n, len(items)), replace=False)
        base = {items[i][0]: items[i][1] for i in idx_keep}

        pref = derive_drink_preference(full_rec, ing_df, rng=rng, flavor_noise=2, abv_noise=0.05)
        raw_top5 = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=5)
        top5 = [enrich_recommendation(r, base, ing_df, compat_df) for r in raw_top5]

        for rank, r in enumerate(top5, start=1):
            ing = r["ingredient"]
            total_recs += 1
            counts = [pair_cooccurrence(pair_counts, b, ing) for b in base]
            n_sup = sum(1 for c in counts if c > 0)
            if n_sup > 0:
                any_support += 1
                for b in base:
                    key = (b, ing) if b < ing else (ing, b)
                    if key in pair_ratings:
                        matched_ratings.extend(pair_ratings[key])
            else:
                zero_support += 1
            if n_sup == len(base):
                full_support += 1

            dc = drink_counts.get(ing, 999)
            p_mean = r["mean_pair_compat"]
            if n_sup == 0 and (dc <= 20 or p_mean < 0.52 or ing in NOVELTY_BRAND_SODA_SET):
                suspicious_anomalies.append({
                    "base": " + ".join(base.keys()),
                    "suggested": ing,
                    "rank": rank,
                    "ml": r["optimal_amount_ml"],
                    "pair_mean": p_mean,
                    "drink_count": dc,
                })

    any_pct = 100.0 * any_support / max(1, total_recs)
    full_pct = 100.0 * full_support / max(1, total_recs)
    zero_pct = 100.0 * zero_support / max(1, total_recs)
    anom_pct = 100.0 * len(suspicious_anomalies) / max(1, total_recs)
    mean_rat = float(np.mean(matched_ratings)) if matched_ratings else float("nan")

    print(f"Evaluated {total_recs} Top-5 recommendations across {len(sampled_keys)} diverse real-drink bases:")
    print(f"  Co-occurs with >=1 base ingredient in drinks.csv:  {any_support}/{total_recs} ({any_pct:.1f}%)")
    print(f"  Co-occurs with ALL base ingredients in drinks.csv: {full_support}/{total_recs} ({full_pct:.1f}%)")
    print(f"  Zero corpus co-occurrence (unseen pairings):       {zero_support}/{total_recs} ({zero_pct:.1f}%)")
    print(f"  Suspicious anomalies (0 cooc + rare/weak/novelty): {len(suspicious_anomalies)}/{total_recs} ({anom_pct:.1f}%)")
    if not np.isnan(mean_rat):
        print(f"  Mean real-drink rating of co-occurring pairs:      {mean_rat:.2f} / 5.00")

    if suspicious_anomalies:
        print("\nTop Suspicious Unseen Recommendations (inspect for potential weirdness):")
        for a in suspicious_anomalies[:8]:
            print(
                f"  - Base [{a['base'][:40]}] -> #{a['rank']} {a['suggested']} ({a['ml']}ml) "
                f"| PairMean={a['pair_mean']:.3f}, drink_count={a['drink_count']}"
            )
    else:
        print("\n[OK] Zero suspicious unseen anomalies found in Top-5 across all sampled diverse bases.")

    status = "PASS" if (any_pct >= 90.0 and anom_pct <= 2.0) else ("WARN" if any_pct >= 80.0 and anom_pct <= 5.0 else "FAIL")
    return {
        "status": status,
        "any_support_pct": round(any_pct, 1),
        "full_support_pct": round(full_pct, 1),
        "zero_support_pct": round(zero_pct, 1),
        "anomaly_pct": round(anom_pct, 1),
        "summary": f"AnyCooc={any_pct:.1f}%, FullCooc={full_pct:.1f}%, Suspicious={anom_pct:.1f}%",
    }


# ==============================================================================
# TEST 11: LONG-TAIL, OBSCURE NICHE & GARNISH HIJACKING AUDIT
# ==============================================================================

def run_longtail_and_garnish_audit(
    opt: ModuleType,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
    drinks: dict[str, dict[str, int]],
    drink_counts: dict[str, int],
    rng: np.random.Generator,
    n_queries: int = 60,
) -> dict:
    print_banner(f"TEST 11: LONG-TAIL NICHE, NOVELTY & GARNISH HIJACKING AUDIT ({n_queries} QUERIES)")

    ordinary_bases = []
    for rec in drinks.values():
        keys = list(rec.keys())
        if len(keys) >= 2:
            ordinary_bases.append({keys[0]: rec[keys[0]], keys[1]: rec[keys[1]]})

    niche_set = {name for name, cnt in drink_counts.items() if cnt <= 15}
    garnish_set = {
        name for name in ing_df.index
        if int(ing_df.loc[name, "liquid"]) == 0 and float(ing_df.loc[name, "median_amount_ml"]) <= 6.0
    }

    total_top5 = 0
    niche_top5 = Counter()
    novelty_top5 = Counter()
    garnish_top1 = Counter()
    garnish_top5 = Counter()

    for _ in range(n_queries):
        base = ordinary_bases[int(rng.integers(0, len(ordinary_bases)))]
        flav = {k: 0 for k in FLAVOR_COLS}
        n_active = int(rng.integers(2, 5))
        for dim in rng.choice(FLAVOR_COLS, size=n_active, replace=False):
            flav[str(dim)] = int(rng.integers(2, 8))
        pref = {"alcoholic_strength": round(float(rng.uniform(0.08, 0.28)), 3), **flav}

        top5 = opt.find_best_additions(base, pref, ing_df, compat_df, top_n=5)
        for idx, r in enumerate(top5):
            ing = str(r["ingredient"])
            total_top5 += 1
            if ing in niche_set:
                niche_top5[ing] += 1
            if ing in NOVELTY_BRAND_SODA_SET:
                novelty_top5[ing] += 1
            if ing in garnish_set:
                garnish_top5[ing] += 1
                if idx == 0:
                    garnish_top1[ing] += 1

    niche_cnt = sum(niche_top5.values())
    nov_cnt = sum(novelty_top5.values())
    garn1_cnt = sum(garnish_top1.values())
    garn5_cnt = sum(garnish_top5.values())

    niche_pct = 100.0 * niche_cnt / max(1, total_top5)
    nov_pct = 100.0 * nov_cnt / max(1, total_top5)
    garn1_pct = 100.0 * garn1_cnt / max(1, n_queries)
    garn5_pct = 100.0 * garn5_cnt / max(1, total_top5)

    print(f"Catalog stats: {len(niche_set)} ultra-niche items (drink_count<=15), {len(garnish_set)} micro-garnishes (non-liquid <=6ml)")
    print(f"  Ultra-niche intrusion in Top-5:    {niche_cnt}/{total_top5} ({niche_pct:.1f}%)")
    print(f"  Novelty/energy/brand soda in Top-5:{nov_cnt}/{total_top5} ({nov_pct:.1f}%)")
    print(f"  Micro-garnish hijacking #1 slot:   {garn1_cnt}/{n_queries} ({garn1_pct:.1f}%) | in Top-5: {garn5_cnt}/{total_top5} ({garn5_pct:.1f}%)")

    if niche_top5:
        print("  Most frequent ultra-niche items in Top-5:", ", ".join(f"{k}({v})" for k, v in niche_top5.most_common(6)))
    if novelty_top5:
        print("  Novelty items appearing in Top-5:        ", ", ".join(f"{k}({v})" for k, v in novelty_top5.most_common(6)))
    if garnish_top1:
        print("  Micro-garnishes winning #1 slot:         ", ", ".join(f"{k}({v})" for k, v in garnish_top1.most_common(6)))

    status = "PASS"
    if nov_pct > 4.0 or niche_pct > 10.0 or garn1_pct > 25.0:
        status = "FAIL"
    elif nov_pct > 1.5 or niche_pct > 5.0 or garn1_pct > 15.0:
        status = "WARN"

    return {
        "status": status,
        "niche_pct": round(niche_pct, 1),
        "novelty_pct": round(nov_pct, 1),
        "garnish_top1_pct": round(garn1_pct, 1),
        "summary": f"Niche={niche_pct:.1f}%, Novelty={nov_pct:.1f}%, Garnish#1={garn1_pct:.1f}%",
    }


# ==============================================================================
# TEST 12: MULTI-STEP GREEDY COCKTAIL BUILDER (1 -> 4 INGREDIENTS)
# ==============================================================================

def _detect_role_stacking(recipe: dict[str, int], ing_df: pd.DataFrame) -> list[str]:
    flags = []
    names = set(recipe.keys())
    for role_name, members in ROLE_GROUPS.items():
        overlap = sorted(names & members)
        if len(overlap) >= 2:
            flags.append(f"dup_{role_name}({'+'.join(overlap)})")
    non_liq = [k for k in names if int(ing_df.loc[k, "liquid"]) == 0]
    if len(non_liq) >= 2:
        flags.append(f"multi_garnish({'+'.join(sorted(non_liq))})")
    return flags


def run_multistep_builder_test(
    opt: ModuleType,
    ing_df: pd.DataFrame,
    compat_df: pd.DataFrame,
) -> dict:
    print_banner("TEST 12: MULTI-STEP GREEDY COCKTAIL BUILDER (1 -> 4 INGREDIENTS)")
    la_fn = getattr(opt, "find_best_additions_lookahead", None)

    seeds = [
        ("Gin Crisp Herbal",       {"Gin": 50},              make_pref(0.15, sweetness=3, sourness=5, herbalness=5, fizziness=4)),
        ("Tequila Tart Fruity",    {"Tequila": 50},          make_pref(0.18, sweetness=4, sourness=6, fruitiness=4)),
        ("Whiskey Bold Bitter",    {"Whiskey": 50},          make_pref(0.28, sweetness=3, bitterness=5, herbalness=3)),
        ("Rum Tropical",           {"Rum": 50},              make_pref(0.14, sweetness=6, sourness=3, fruitiness=7)),
        ("Vodka Spicy Refresh",    {"Vodka": 50},            make_pref(0.12, sweetness=3, sourness=4, spiciness=5, fizziness=6)),
        ("Campari Aperitivo",      {"Campari": 30},          make_pref(0.18, sweetness=4, bitterness=6, herbalness=4)),
        ("Aperol Light Spritz",    {"Aperol": 45},           make_pref(0.10, sweetness=4, bitterness=4, fizziness=7)),
        ("Coffee Dessert",         {"Coffee Liqueur": 30},   make_pref(0.18, sweetness=6, bitterness=3)),
        ("Chartreuse Herbal",      {"Green Chartreuse": 25}, make_pref(0.22, sweetness=4, sourness=5, herbalness=6)),
        ("Amaretto Sour-Style",    {"Amaretto": 45},         make_pref(0.16, sweetness=5, sourness=5)),
        ("Mocktail Citrus Fizz",   {"Lime Juice": 25},       make_pref(0.00, sweetness=4, sourness=5, herbalness=4, fizziness=6)),
        ("Ginger Spicy Highball",  {"Ginger Beer": 100},     make_pref(0.11, sweetness=3, sourness=4, spiciness=5, fizziness=6)),
    ]

    clean_builds = 0
    flagged_builds = 0
    total_builds = 0
    all_flags: list[tuple[str, list[str]]] = []

    for label, raw_seed, pref in seeds:
        recipe, _ = resolve_recipe(raw_seed, ing_df.index, min_ingredients=1)
        if recipe is None:
            continue
        total_builds += 1
        steps_added = []

        for step in range(3):
            if step == 0 and callable(la_fn):
                recs = la_fn(recipe, pref, ing_df, compat_df, top_n=1)
            else:
                recs = opt.find_best_additions(recipe, pref, ing_df, compat_df, top_n=1)
            if not recs:
                break
            best = recs[0]
            opt_ml = int(round(float(best["optimal_amount_ml"])))
            recipe[str(best["ingredient"])] = opt_ml
            steps_added.append(f"{best['ingredient']}({opt_ml}ml)")

        ev = evaluate_drink_blackbox(opt, recipe, pref, ing_df, compat_df)
        target_vec = np.array([pref[k] for k in FLAVOR_COLS], dtype=float)
        mae_flavor = float(np.mean(np.abs(ev["flavors"] - target_vec)))
        abv_err = abs(ev["strength"] - pref["alcoholic_strength"])

        flags = _detect_role_stacking(recipe, ing_df)
        if ev["min_compatibility"] < 0.35:
            flags.append(f"clash(C_min={ev['min_compatibility']:.2f})")
        if ev["volume_ml"] < 70 or ev["volume_ml"] > 340:
            flags.append(f"vol({ev['volume_ml']}ml)")
        if abv_err > 0.08:
            flags.append(f"abv_drift({ev['strength']*100:.1f}% vs {pref['alcoholic_strength']*100:.0f}%)")
        if pref["alcoholic_strength"] == 0.0 and ev["strength"] > 0.005:
            flags.append(f"mocktail_booze({ev['strength']*100:.1f}%)")
        nov_hits = sorted(set(recipe.keys()) & NOVELTY_BRAND_SODA_SET)
        if nov_hits:
            flags.append(f"novelty({'+'.join(nov_hits)})")

        if not flags:
            clean_builds += 1
        else:
            flagged_builds += 1
            all_flags.append((label, flags))

        seed_k = list(raw_seed.keys())[0]
        rec_str = f"{seed_k}({raw_seed[seed_k]}ml) -> " + " -> ".join(steps_added)
        st_tag = "[OK]" if not flags else f"[!] {', '.join(flags)}"
        print(f"\n  {label:<22} | {rec_str}")
        print(
            f"    Vol={ev['volume_ml']:>3d}ml | ABV={ev['strength']*100:4.1f}% (tgt {pref['alcoholic_strength']*100:2.0f}%) | "
            f"FlavorMAE={mae_flavor:.2f} | C_mean={ev['compatibility']:.3f} C_min={ev['min_compatibility']:.3f} | {st_tag}"
        )

    print(f"\nMulti-Step Builder Summary: {clean_builds}/{total_builds} clean 4-ingredient builds ({flagged_builds} flagged).")
    status = "PASS" if flagged_builds <= 2 else ("WARN" if flagged_builds <= 5 else "FAIL")
    return {
        "status": status,
        "clean_builds": clean_builds,
        "total_builds": total_builds,
        "flagged_details": all_flags,
        "summary": f"{clean_builds}/{total_builds} clean 4-ing builds ({flagged_builds} with warnings)",
    }


# ==============================================================================
# FINAL EXECUTIVE SCORECARD
# ==============================================================================

def print_final_scorecard(results: dict[str, dict], elapsed_s: float) -> None:
    print_banner("ALL-AROUND BLACK-BOX OPTIMISER HEALTH SCORECARD")
    hdr = f"{'Test':<38} {'Verdict':<8}  {'Key Metrics'}"
    print(hdr)
    print("-" * len(hdr))

    counts: Counter = Counter()
    for name, info in results.items():
        st = info.get("status", "WARN")
        counts[st] += 1
        print(f"{name:<38} {st:<8}  {info.get('summary', '')}")

    print("-" * len(hdr))
    print(
        f"Overall: {counts['PASS']} PASS | {counts['WARN']} WARN | {counts['FAIL']} FAIL "
        f"  (completed in {elapsed_s:.1f}s)"
    )


# ==============================================================================
# MAIN
# ==============================================================================

def main() -> None:
    t0 = time.perf_counter()
    parser = argparse.ArgumentParser(
        description="Pure black-box all-around quantitative & culinary sensemaking test suite (Test 2)."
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
    parser.add_argument("--max-csv-drinks", type=int, default=80, help="Wide corpus LOO sample size.")
    parser.add_argument("--stress-trials", type=int, default=RANDOM_STRESS_TRIALS, help="Stress queries per pass.")
    parser.add_argument("--quick", action="store_true", help="Faster run (smaller corpus & stress samples).")
    parser.add_argument("--no-uniform-stress", action="store_true", help="Skip uniform dense stress pass.")
    parser.add_argument("--out-txt", type=str, default="blackbox_test2_results.txt", help="Output .txt filename written into subfolder.")
    parser.add_argument("--save-report", type=str, default=None, help="Optional JSON scorecard filename (saved in subfolder if relative).")
    parser.add_argument("--save-loo-csv", type=str, default=None, help="Optional exact curated LOO CSV filename (saved in subfolder if relative).")
    args = parser.parse_args()

    folder_arg = args.folder_flag or args.folder_pos
    if not folder_arg:
        parser.error("Please specify which version subfolder to test using --folder <subfolder> (or positional <subfolder>).")

    if args.quick:
        args.max_csv_drinks = min(args.max_csv_drinks, 35)
        args.stress_trials = min(args.stress_trials, 20)

    general_dir = Path(__file__).resolve().parent
    subfolder = resolve_subfolder(general_dir, folder_arg)

    out_path = Path(args.out_txt)
    out_txt_path = subfolder / out_path.with_name(
        f"{out_path.stem}_{subfolder.name}{out_path.suffix}"
    )

    tee = TeeOutput(out_txt_path, sys.stdout)
    orig_stdout = sys.stdout
    sys.stdout = tee
    try:
        opt, opt_path = load_optimiser_module(subfolder, args.optimiser)
        ing_df, compat_df, drink_counts, ing_path, compat_path = load_catalog_csvs(
            subfolder, args.ingredients, args.compat
        )
        drinks_path = resolve_drinks_csv(general_dir, subfolder, args.drinks_csv)
        rng = np.random.default_rng(RANDOM_SEED)

        has_eval = callable(getattr(opt, "evaluate_drink", None))
        has_la = callable(getattr(opt, "find_best_additions_lookahead", None))

        print(f"Run Timestamp:    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Mode:             Pure Black-Box (external CSVs + public recommender output only)")
        print(f"Target Subfolder: {subfolder}")
        print(f"Optimiser File:   {opt_path.name} (optional APIs: evaluate_drink={has_eval}, lookahead={has_la})")
        print(f"Ingredients CSV:  {ing_path.name}")
        print(f"Compat Matrix:    {compat_path.name}")
        print(f"Drinks Corpus:    {drinks_path if drinks_path else 'Not found (skipping corpus tests)'}")
        print(f"Output TXT File:  {out_txt_path}")

        scorecard: dict[str, dict] = {}

        # Core Test 1
        scorecard["1. Data & Matrix Audit"] = run_data_audit(ing_df, compat_df)

        # Resolve popular drinks
        resolved_popular: dict[str, dict[str, int]] = {}
        for d_name, recipe in POPULAR_DRINKS.items():
            res, _ = resolve_recipe(recipe, ing_df.index)
            if res is not None:
                resolved_popular[d_name] = res

        # Parse drinks.csv once for Test 2c, Test 9, and Test 10
        all_corpus_drinks, _, pair_counts, pair_ratings = load_drinks_corpus(drinks_path, ing_df)

        # Core Test 2a, 2b, 2c
        loo_exact_df, scorecard["2a. LOO Curated (Exact)"] = run_loo_test(
            opt, resolved_popular, ing_df, compat_df,
            label="CURATED POPULAR DRINKS (EXACT PROFILE PREFERENCES)", verbose=True
        )
        _, scorecard["2b. LOO Curated (Noisy)"] = run_loo_test(
            opt, resolved_popular, ing_df, compat_df,
            label=f"CURATED POPULAR DRINKS (NOISY: ±{NOISE_FLAVOR} FLAVOR, ±{NOISE_ABV*100:.0f}% ABV)",
            rng=rng, flavor_noise=NOISE_FLAVOR, abv_noise=NOISE_ABV,
            trials_per_holdout=NOISE_TRIALS, verbose=False,
        )
        if all_corpus_drinks:
            chosen_keys = rng.choice(
                list(all_corpus_drinks.keys()),
                size=min(args.max_csv_drinks, len(all_corpus_drinks)),
                replace=False,
            )
            wide_sample = {str(k): all_corpus_drinks[str(k)] for k in chosen_keys}
            _, scorecard["2c. LOO Wide Corpus"] = run_loo_test(
                opt, wide_sample, ing_df, compat_df,
                label=f"WIDE CORPUS SAMPLE FROM {drinks_path.name} ({len(wide_sample)} DRINKS)",
                verbose=False,
            )

        # Core Tests 3, 4, 5&6, 7
        scorecard["3. Single-Spirit Seed Completion"] = run_seed_completion_test(
            opt, resolved_popular, ing_df, compat_df
        )
        scorecard["4. Preference Sensitivity Sweep"] = run_preference_sensitivity_test(
            opt, ing_df, compat_df
        )
        sparse_res, dense_res = run_stress_diagnostics(
            opt, resolved_popular, ing_df, compat_df, rng=rng,
            n_trials=args.stress_trials, include_uniform=not args.no_uniform_stress,
        )
        scorecard["5/6a. Stress (Sparse Realistic)"] = sparse_res
        if dense_res is not None:
            scorecard["5/6b. Stress (Uniform Dense)"] = dense_res
        scorecard["7. Score Consistency Audit"] = run_score_consistency_audit(
            opt, resolved_popular, ing_df, compat_df
        )

        # All-Around Sensemaking & Weirdness Tests 8-12
        scorecard["8. Culinary Weirdness Guard"] = run_weirdness_guard_test(
            opt, ing_df, compat_df
        )
        scorecard["9. Diverse & Off-Beat Mixes"] = run_diverse_combinations_test(
            opt, ing_df, compat_df, pair_counts
        )
        scorecard["10. Corpus Co-Occurrence Sanity"] = run_empirical_plausibility_test(
            opt, ing_df, compat_df, all_corpus_drinks, pair_counts, pair_ratings, drink_counts,
            rng=rng, n_queries=30 if args.quick else 50,
        )
        scorecard["11. Long-Tail & Garnish Audit"] = run_longtail_and_garnish_audit(
            opt, ing_df, compat_df, resolved_popular, drink_counts,
            rng=rng, n_queries=30 if args.quick else 60,
        )
        scorecard["12. Multi-Step 1->4 Builder"] = run_multistep_builder_test(
            opt, ing_df, compat_df
        )

        elapsed = time.perf_counter() - t0
        print_final_scorecard(scorecard, elapsed)
        print(f"\nSaved full blackbox_test2 report to: {out_txt_path}")

        if args.save_loo_csv and not loo_exact_df.empty:
            loo_path = Path(args.save_loo_csv)
            if not loo_path.is_absolute():
                loo_path = subfolder / loo_path
            loo_exact_df.to_csv(loo_path, index=False)
            print(f"Saved exact LOO breakdown to: {loo_path}")

        if args.save_report:
            rep_path = Path(args.save_report)
            if not rep_path.is_absolute():
                rep_path = subfolder / rep_path
            with open(rep_path, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "subfolder": str(subfolder),
                        "optimiser": opt_path.name,
                        "elapsed_s": round(elapsed, 2),
                        "scorecard": scorecard,
                    },
                    fh,
                    indent=2,
                )
            print(f"Saved JSON scorecard report to: {rep_path}")
    finally:
        sys.stdout = orig_stdout
        tee.close()


if __name__ == "__main__":
    main()