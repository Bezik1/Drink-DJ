package com.drinkdj.optimiser;

import java.util.Arrays;

/*
Result of evaluating a complete drink formulation D against preference profile P.
*/
public record DrinkEvaluation(
        double score,
        double compatibility,
        double minCompatibility,
        double effectiveCompatibility,
        double compatUtility,
        double oversizeFactor,
        double strength,
        int volumeMl,
        double[] flavors
) {
    public DrinkEvaluation {
        flavors = flavors == null ? new double[OptimiserConstants.FLAVOR_COUNT] : Arrays.copyOf(flavors, flavors.length);
    }

    @Override
    public double[] flavors() {
        return Arrays.copyOf(flavors, flavors.length);
    }
}
