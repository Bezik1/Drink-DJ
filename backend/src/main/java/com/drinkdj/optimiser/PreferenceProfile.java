package com.drinkdj.optimiser;

import java.util.Arrays;
import java.util.Objects;

import static com.drinkdj.optimiser.OptimiserConstants.FLAVOR_COLS;
import static com.drinkdj.optimiser.OptimiserConstants.FLAVOR_COUNT;

/*
Target alcoholic strength and 8-dimensional flavor profile P = (sigma_P, tau_P).
*/
public record PreferenceProfile(
    double alcoholicStrength,
    double[] flavors
) {
    public PreferenceProfile {
        Objects.requireNonNull(flavors, "Preference flavors must not be null");
        if (flavors.length != FLAVOR_COUNT) {
            throw new IllegalArgumentException(
                "Expected " + FLAVOR_COUNT + " preference flavor values, got " + flavors.length);
        }
        if (Double.isNaN(alcoholicStrength) || alcoholicStrength < 0.0 || alcoholicStrength > 1.0) {
            throw new IllegalArgumentException(
                "Preference alcoholic_strength must be in [0, 1], got " + alcoholicStrength);
        }
        double[] copy = Arrays.copyOf(flavors, FLAVOR_COUNT);
        for (int k = 0; k < FLAVOR_COUNT; k++) {
            double v = copy[k];
            if (Double.isNaN(v) || v < 0.0 || v > 10.0) {
                throw new IllegalArgumentException(
                    "Preference '" + FLAVOR_COLS.get(k) + "' must be in [0, 10], got " + v);
            }
        }
        flavors = copy;
    }

    public static PreferenceProfile of(
        double alcoholicStrength,
        double sweetness,
        double sourness,
        double spiciness,
        double bitterness,
        double fruitiness,
        double herbalness,
        double smokiness,
        double fizziness
    ) {
        return new PreferenceProfile(
            alcoholicStrength,
            new double[]{sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness}
        );
    }

    @Override
    public double[] flavors() {
        return Arrays.copyOf(flavors, flavors.length);
    }
}
