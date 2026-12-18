package com.drinkdj.optimiser;

import java.io.IOException;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class OptimiserRunner {

    public static void main(String[] args) throws IOException {
        Path baseDir = java.nio.file.Files.exists(Path.of("backend/src/test/resources/optimiser/ingredients.csv"))
                ? Path.of("backend/src/test/resources/optimiser")
                : Path.of("src/test/resources/optimiser");

        CatalogCache cache = CatalogCache.fromCsv(
                baseDir.resolve("ingredients.csv"),
                baseDir.resolve("compatibility_matrix.csv")
);
        // Edit Here
        PreferenceProfile preference = PreferenceProfile.of(
                0.15, // alcoholicStrength in [0, 1]
                3,    // sweetness (0..10)
                7,    // sourness
                1,    // spiciness
                2,    // bitterness
                2,    // fruitiness
                6,    // herbalness
                0,    // smokiness
                1     // fizziness
        );

        Map<String, Integer> currentDrink = new LinkedHashMap<>();
        currentDrink.put("Gin", 40);
        //currentDrink.put("Lime Juice", 25);

        int topN = 10;
        // ----------------------------------------------------

        DrinkEvaluation eval = DrinkEvaluator.evaluateDrink(currentDrink, preference, cache);
        System.out.printf("Current drink: %s (%d ml, ABV %.1f%%)%n",
                currentDrink, eval.volumeMl(), eval.strength() * 100.0);
        System.out.printf("Score: %.2f | Compat: %.3f (min %.3f, eff %.3f, util %.2f) | Realism: %.3f%n",
                eval.score(), eval.compatibility(), eval.minCompatibility(),
                eval.effectiveCompatibility(), eval.compatUtility(), eval.oversizeFactor());

        double[] flavors = eval.flavors();
        for (int k = 0; k < OptimiserConstants.FLAVOR_COUNT; k++) {
            System.out.printf("  %-10s: %.2f%n", OptimiserConstants.FLAVOR_COLS.get(k), flavors[k]);
        }

        List<AdditionRecommendation> recs =
                DrinkOptimiser.findBestAdditions(currentDrink, preference, cache, topN);

        System.out.printf("%nTop %d additions:%n", recs.size());
        System.out.printf("%-4s | %-28s | %-6s | %-8s | %-7s | %-6s | %s%n",
                "#", "Ingredient", "Pour", "Score", "LA", "Compat", "Step 2 Best");
        System.out.println("-----+------------------------------+--------+----------+---------+--------+------------------------");

        for (int i = 0; i < recs.size(); i++) {
            AdditionRecommendation r = recs.get(i);
            String la = r.lookaheadScore() == null ? "-" : String.format("%.2f", r.lookaheadScore());
            String s2 = r.step2BestIngredient() == null
                    ? "-"
                    : String.format("%s (%.2f)", r.step2BestIngredient(), r.step2Score());

            System.out.printf("%-4d | %-28s | %4dml | %8.2f | %7s | %6.3f | %s%n",
                    i + 1, r.ingredient(), r.optimalAmountMl(), r.score(), la, r.compatibility(), s2);
        }
    }
}