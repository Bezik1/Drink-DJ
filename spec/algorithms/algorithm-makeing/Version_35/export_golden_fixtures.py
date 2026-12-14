"""
Run this helper inside your Version_35 folder (next to optimiser.py, ingredients.csv,
and compatibility_matrix.csv) to export golden reference outputs for JUnit 5 parity checks.
"""

import json
from pathlib import Path
import optimiser as opt


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    ing_df, compat_df = opt.load_data(base_dir)
    cache = opt.prepare_catalog(ing_df, compat_df)

    scenarios = [
        ("empty_standard", {}, opt.PREFERENCE),
        ("single_gin_lookahead", {"Gin": 45}, opt.PREFERENCE),
        ("gin_lime_default", {"Gin": 40, "Lime Juice": 25}, opt.PREFERENCE),
        ("split_base_highball", {"Gin": 30, "Rum": 25, "Tonic Water": 110, "Lime Juice": 15}, {
            "alcoholic_strength": 0.14,
            "sweetness": 3, "sourness": 3, "spiciness": 0, "bitterness": 4,
            "fruitiness": 2, "herbalness": 4, "smokiness": 0, "fizziness": 8,
        }),
        ("mocktail_zero_abv", {"Lime Juice": 20}, {
            "alcoholic_strength": 0.0,
            "sweetness": 5, "sourness": 6, "spiciness": 1, "bitterness": 1,
            "fruitiness": 6, "herbalness": 4, "smokiness": 0, "fizziness": 5,
        }),
    ]

    output = []
    for name, recipe, pref in scenarios:
        clean = opt.validate_inputs(recipe, pref, ing_df)
        ev = opt.evaluate_drink(clean, pref, ing_df, compat_df, _cache=cache)
        ev_serializable = {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in ev.items()}
        recs = opt.find_best_additions(clean, pref, ing_df, compat_df, top_n=15, _cache=cache)
        output.append({
            "scenario": name,
            "recipe": clean,
            "preference": pref,
            "evaluation": ev_serializable,
            "recommendations": recs,
        })

    out_path = base_dir / "golden_parity_v35.json"
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"Wrote {len(output)} golden scenarios to {out_path}")


if __name__ == "__main__":
    main()
