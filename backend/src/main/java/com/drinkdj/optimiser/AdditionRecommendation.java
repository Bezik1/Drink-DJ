package com.drinkdj.optimiser;

/*
Ranked candidate ingredient addition s* with optimal integer pour q* and diagnostic metrics.
When |currentIngredients| <= 1 and s* is evaluated in the 2-step lookahead beam,
{step2BestIngredient}, {step2Score}, and {lookaheadScore} are populated;
otherwise they are {null}.
*/
public record AdditionRecommendation(
    String ingredient,
    int optimalAmountMl,
    int qMinMl,
    int qMaxMl,
    double score,
    double compatibility,
    double marginalCompatibility,
    double minCompatibility,
    double effectiveCompatibility,
    double compatUtility,
    double oversizeFactor,
    double resultingStrength,
    String step2BestIngredient,
    Double step2Score,
    Double lookaheadScore
) {
    public static AdditionRecommendation singleStep(
        String ingredient,
        int optimalAmountMl,
        int qMinMl,
        int qMaxMl,
        double score,
        double compatibility,
        double marginalCompatibility,
        double minCompatibility,
        double effectiveCompatibility,
        double compatUtility,
        double oversizeFactor,
        double resultingStrength
    ) {
        return new AdditionRecommendation(
        ingredient,
        optimalAmountMl,
        qMinMl,
        qMaxMl,
        score,
        compatibility,
        marginalCompatibility,
        minCompatibility,
        effectiveCompatibility,
        compatUtility,
        oversizeFactor,
        resultingStrength,
        null,
        null,
        null
        );
    }

    public AdditionRecommendation withLookahead(
        int selectedStep1AmountMl,
        double step1Score,
        double step1Compatibility,
        double step1CompatUtility,
        double step1OversizeFactor,
        double step1ResultingStrength,
        String step2BestIngredient,
        double step2Score,
        double lookaheadScore
    ) {
        return new AdditionRecommendation(
        this.ingredient,
        selectedStep1AmountMl,
        this.qMinMl,
        this.qMaxMl,
        step1Score,
        step1Compatibility,
        this.marginalCompatibility,
        this.minCompatibility,
        this.effectiveCompatibility,
        step1CompatUtility,
        step1OversizeFactor,
        step1ResultingStrength,
        step2BestIngredient,
        step2Score,
        lookaheadScore
        );
    }
}
