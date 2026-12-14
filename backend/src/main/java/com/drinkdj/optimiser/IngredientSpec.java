package com.drinkdj.optimiser;

import java.util.Arrays;
import java.util.Objects;

import static com.drinkdj.optimiser.OptimiserConstants.FLAVOR_COUNT;

/*
Immutable catalog representation of a single ingredient's intrinsic attributes
and empirical pouring percentiles.
*/
public record IngredientSpec(
        String name,
        double alcoholicStrength,
        double[] flavors,
        double intensity,
        boolean liquid,
        double medianAmountMl,
        double q25Ml,
        double q75Ml
) {
    public IngredientSpec {
        Objects.requireNonNull(name, "Ingredient name must not be null");
        String trimmed = name.strip();
        if (trimmed.isEmpty()) {
            throw new IllegalArgumentException("Ingredient name must not be blank");
        }
        name = trimmed;
        Objects.requireNonNull(flavors, "Flavors array must not be null");
        if (flavors.length != FLAVOR_COUNT) {
            throw new IllegalArgumentException(
                    "Expected " + FLAVOR_COUNT + " flavor values, got " + flavors.length);
        }
        flavors = Arrays.copyOf(flavors, FLAVOR_COUNT);
    }

    public static IngredientSpec of(
            String name,
            double alcoholicStrength,
            int[] intFlavors,
            int intensity,
            boolean liquid,
            double medianAmountMl,
            double q25Ml,
            double q75Ml
    ) {
        Objects.requireNonNull(intFlavors, "intFlavors must not be null");
        if (intFlavors.length != FLAVOR_COUNT) {
            throw new IllegalArgumentException(
                    "Expected " + FLAVOR_COUNT + " flavor values, got " + intFlavors.length);
        }
        double[] f = new double[FLAVOR_COUNT];
        for (int i = 0; i < FLAVOR_COUNT; i++) {
            f[i] = intFlavors[i];
        }
        return new IngredientSpec(name, alcoholicStrength, f, intensity, liquid, medianAmountMl, q25Ml, q75Ml);
    }

    @Override
    public double[] flavors() {
        return Arrays.copyOf(flavors, flavors.length);
    }
}
