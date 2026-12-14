package com.drinkdj.optimiser;

import java.util.List;

/*
Model constants and hyperparameters for the Cocktail Formulation Optimiser
*/
public final class OptimiserConstants {

    private OptimiserConstants() {}

    public static final int FLAVOR_COUNT = 8;

    public static final List<String> FLAVOR_COLS = List.of(
        "sweetness",
        "sourness",
        "spiciness",
        "bitterness",
        "fruitiness",
        "herbalness",
        "smokiness",
        "fizziness"
    );

    // Candidate search bounds & mocktail filter
    public static final double ALPHA = 3.0;
    public static final int MIN_AMOUNT_ML = 1;
    public static final double MIN_RATIO = 0.25;
    public static final double MOCKTAIL_ABV_EPS = 1e-9;

    // 2-step lookahead beam search (active when |currentIngredients| <= 1)
    public static final int LOOKAHEAD_BEAM_WIDTH = 35;
    public static final int LOOKAHEAD_COMPAT_BEAM = 15;
    public static final double LOOKAHEAD_WEIGHT = 0.60;

    // Preference alignment (Section 3.3)
    public static final double ABV_SCALE = 0.30;
    public static final double ABV_WEIGHT = 2.35;
    public static final double FLAVOR_SCALE = 5.0;
    public static final double FLAVOR_SALIENCE = 1.05;
    public static final double FLAVOR_SALIENCE_POWER = 1.90;

    // Flavor blending (Section 2.1)
    public static final double FLAVOR_MEDIAN_EXP = 0.35;
    public static final double FLAVOR_MEDIAN_FLOOR_ML = 8.0;
    public static final double FLAVOR_RATIO_EXP = 0.75;

    /**
     * Palate boost coefficients:
     * [sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness].
     */
    public static final double[] PALATE_BOOST = {
            0.00, // sweetness
            0.25, // sourness
            1.05, // spiciness
            0.14, // bitterness
            0.00, // fruitiness
            0.10, // herbalness
            0.32, // smokiness
            0.00  // fizziness
    };

    // Context-aware pour realism (Section 3.1)
    public static final double INNER_BETA = 0.015;
    public static final double INNER_BETA_SPLIT = 0.004;
    public static final double UNDERSIZE_BETA = 0.050;
    public static final double OVERSIZE_BETA = 0.300;
    public static final double OVERSIZE_POWER = 2.2;
    public static final double CEILING_ONSET = 0.82;
    public static final double CEILING_BETA = 0.90;

    public static final double SPIRIT_ABV_THRESHOLD = 0.30;
    public static final double SPIRIT_MIN_MEDIAN_ML = 30.0;
    public static final double SPLIT_BASE_EXPONENT = -0.55;
    public static final double SPLIT_BASE_MED_EXPONENT = -0.35;

    public static final double MIXER_MAX_INTENSITY = 6.0;
    public static final double MIXER_MIN_MEDIAN_ML = 30.0;
    public static final int MIXER_HIGHBALL_MAX_INGS = 4;
    public static final double MIXER_HIGHBALL_TAPER_STEP = 0.50;
    public static final double MIXER_SPIRIT_MULT = 2.25;
    public static final double MIXER_HIGHBALL_CAP_ML = 145.0;
    public static final double MIXER_QMAX_FRAC = 0.85;
    public static final double INNER_BETA_MIXER = 0.004;
    public static final double UNDERSIZE_BETA_MIXER = 0.045;
    public static final double OVERSIZE_BETA_MIXER = 0.115;

    // Compatibility & clash veto (Section 3.2)
    public static final double COMPAT_VOL_EXP = 0.50;
    public static final double COMPAT_TAU = 0.45;
    public static final double COMPAT_MIN_TAU = 0.32;
    public static final double COMPAT_HARD_VETO_TAU = 0.30;
    public static final double COMPAT_MIN_MIX = 0.35;
    public static final double COMPAT_GATE_POWER = 2.0;
    public static final double COMPAT_MIN_POWER = 2.0;
    public static final double COMPAT_SOFT_TAPER_POWER = 1.60;

    public static final double COMPAT_POS_TAU = 0.50;
    public static final double COMPAT_POS_POWER = 1.40;
    public static final double COMPAT_POS_WEIGHT = 212.0;
    public static final double COMPAT_HUB_DISCOUNT = 0.18;

    public static final double COMPAT_RARE_TAU = 0.55;
    public static final double COMPAT_RARE_LIFT_MIN = 0.11;
    public static final double COMPAT_RARE_WEIGHT = 450.0;
    public static final double COMPAT_RARE_CAP = 4.5;

    public static final double COMPAT_NEG_MAX = 42.0;
    public static final double COMPAT_NEG_SCALE = 0.065;
    public static final double COMPAT_PAIR_MAX = 45.0;
    public static final double COMPAT_PAIR_SCALE = 0.07;

    public static final double SINGLE_ING_COMPAT = 0.50;
}
