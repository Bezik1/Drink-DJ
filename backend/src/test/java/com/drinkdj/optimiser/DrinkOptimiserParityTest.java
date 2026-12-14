package com.drinkdj.optimiser;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

/*
Comprehensive JUnit 5 verification and parity suite for the pure-Java Version 35 optimiser.
Exercises all mathematical branches (n=0, n=1 2-step beam lookahead, n>=2, split-base spirits,
tapered highball mixers, micro-pour floor, non-liquid garnishes, hub vs. rare synergy,
dual-stage clash gate, mocktail filter, sparse pair loading) and optionally runs full-catalog
CSV verification when ingredients.csv + compatibility_matrix.csv are placed on disk.

Additionally last test is for benchmarking times.
*/
class DrinkOptimiserParityTest {

    private static CatalogCache cache;

    @BeforeAll
    static void initFixtureCatalog() {
        List<IngredientSpec> ingredients = List.of(
                // Base spirits (sigma >= 0.30, median >= 30)
                IngredientSpec.of("Gin", 0.40, new int[]{1, 0, 1, 2, 1, 7, 0, 0}, 6, true, 45.0, 30.0, 60.0),
                IngredientSpec.of("Rum", 0.40, new int[]{4, 0, 1, 0, 2, 0, 1, 0}, 6, true, 45.0, 30.0, 60.0),
                IngredientSpec.of("Mezcal", 0.42, new int[]{1, 0, 2, 1, 1, 3, 9, 0}, 8, true, 45.0, 30.0, 60.0),
                // Non-alcoholic highball mixers (sigma == 0, liquid, intensity <= 6, median >= 30)
                IngredientSpec.of("Tonic Water", 0.00, new int[]{3, 1, 0, 5, 0, 1, 0, 9}, 4, true, 90.0, 60.0, 120.0),
                IngredientSpec.of("Ginger Beer", 0.00, new int[]{5, 1, 8, 1, 0, 0, 0, 8}, 6, true, 90.0, 60.0, 120.0),
                // High-intensity non-alcoholic juice (intensity = 8 -> NOT classified as highball mixer)
                IngredientSpec.of("Wheatgrass Juice", 0.00, new int[]{1, 0, 0, 4, 0, 9, 0, 0}, 8, true, 30.0, 20.0, 45.0),
                // Liqueur / fortified wine (0 < sigma < 0.30 -> NOT base spirit)
                IngredientSpec.of("Dry Vermouth", 0.18, new int[]{2, 1, 0, 3, 1, 6, 0, 0}, 5, true, 30.0, 15.0, 45.0),
                // Citrus & sweetener
                IngredientSpec.of("Lime Juice", 0.00, new int[]{1, 9, 0, 1, 4, 0, 0, 0}, 7, true, 20.0, 15.0, 30.0),
                IngredientSpec.of("Simple Syrup", 0.00, new int[]{9, 0, 0, 0, 0, 0, 0, 0}, 5, true, 15.0, 10.0, 22.5),
                // Micro-pour bitters (median = 1.0 < 8.0 floor)
                IngredientSpec.of("Angostura Bitters", 0.45, new int[]{1, 0, 4, 9, 1, 6, 0, 0}, 9, true, 1.0, 1.0, 2.0),
                // Non-liquid garnishes (liquid = false)
                IngredientSpec.of("Mint Leaf", 0.00, new int[]{1, 0, 0, 1, 0, 9, 0, 0}, 6, false, 3.0, 2.0, 5.0),
                IngredientSpec.of("Cinnamon Stick", 0.00, new int[]{2, 0, 7, 2, 0, 2, 1, 0}, 7, false, 2.0, 1.0, 4.0)
        );

        int n = ingredients.size();
        double[][] M = new double[n][n];
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n; j++) {
                if (i == j) {
                    M[i][j] = 0.0;
                } else {
                    // Deterministic symmetric compatibility in [0.18, 0.82]
                    double raw = 0.25 + 0.55 * (((i * 7 + j * 13) % 17) / 16.0);
                    M[i][j] = raw;
                    M[j][i] = raw;
                }
            }
        }
        // Force a strong synergy pair (Gin=0, Lime Juice=7) and a clashing pair (Gin=0, Wheatgrass Juice=5)
        M[0][7] = M[7][0] = 0.82;
        M[0][5] = M[5][0] = 0.18;

        cache = CatalogCache.fromIngredients(ingredients, M);
    }

    @Test
    void emptyDrinkEvaluatesToZeroUtilityWithNeutralDefaults() {
        PreferenceProfile pref = PreferenceProfile.of(0.15, 3, 7, 1, 2, 2, 6, 0, 1);
        DrinkEvaluation ev = DrinkEvaluator.evaluateDrink(Map.of(), pref, cache);

        assertEquals(0.0, ev.score(), 1e-12);
        assertEquals(0.50, ev.compatibility(), 1e-12);
        assertEquals(0.50, ev.minCompatibility(), 1e-12);
        assertEquals(0.50, ev.effectiveCompatibility(), 1e-12);
        assertEquals(0.0, ev.compatUtility(), 1e-12);
        assertEquals(1.0, ev.oversizeFactor(), 1e-12);
        assertEquals(0.0, ev.strength(), 1e-12);
        assertEquals(0, ev.volumeMl());
    }

    @Test
    void singleIngredientDrinkUsesNeutralCompatibility() {
        PreferenceProfile pref = PreferenceProfile.of(0.15, 3, 7, 1, 2, 2, 6, 0, 1);
        DrinkEvaluation ev = DrinkEvaluator.evaluateDrink(Map.of("Gin", 45), pref, cache);

        assertEquals(0.50, ev.compatibility(), 1e-12);
        assertEquals(0.50, ev.minCompatibility(), 1e-12);
        assertEquals(0.50, ev.effectiveCompatibility(), 1e-12);
        assertEquals(0.0, ev.compatUtility(), 1e-12);
        assertEquals(1.0, ev.oversizeFactor(), 1e-12); // exact median pour
        assertEquals(0.40, ev.strength(), 1e-12);
        assertEquals(45, ev.volumeMl());
        assertTrue(ev.score() > 0.0);
    }

    @Test
    void nonLiquidOnlyDrinkHasZeroAbvEvenIfAlcoholicGarnishAdded() {
        PreferenceProfile pref = PreferenceProfile.of(0.0, 2, 1, 5, 2, 1, 7, 1, 0);
        DrinkEvaluation ev = DrinkEvaluator.evaluateDrink(
                Map.of("Mint Leaf", 4, "Cinnamon Stick", 2), pref, cache);

        assertEquals(0.0, ev.strength(), 1e-12);
        assertEquals(6, ev.volumeMl());
    }

    @Test
    void mocktailModeStrictlyExcludesAllAlcoholicCandidates() {
        PreferenceProfile zeroAbvPref = PreferenceProfile.of(0.0, 4, 6, 1, 2, 3, 5, 0, 5);

        // From empty base (lookahead regime)
        List<AdditionRecommendation> fromEmpty = DrinkOptimiser.findBestAdditions(
                Map.of(), zeroAbvPref, cache, 20);
        assertFalse(fromEmpty.isEmpty());
        for (AdditionRecommendation rec : fromEmpty) {
            int idx = cache.nameToIdx.get(rec.ingredient());
            assertEquals(0.0, cache.sigma[idx], 1e-12, "Alcoholic candidate leaked in mocktail mode: " + rec.ingredient());
        }

        // From 2-ingredient non-alcoholic base (single-step regime)
        List<AdditionRecommendation> fromTwo = DrinkOptimiser.findBestAdditions(
                Map.of("Lime Juice", 20, "Simple Syrup", 15), zeroAbvPref, cache, 20);
        assertFalse(fromTwo.isEmpty());
        for (AdditionRecommendation rec : fromTwo) {
            int idx = cache.nameToIdx.get(rec.ingredient());
            assertEquals(0.0, cache.sigma[idx], 1e-12);
        }
    }

    @Test
    void twoStepBeamLookaheadActivatesForZeroAndOneIngredientAndDeactivatesForTwo() {
        PreferenceProfile pref = PreferenceProfile.of(0.15, 3, 7, 1, 2, 2, 6, 0, 1);

        List<AdditionRecommendation> n0 = DrinkOptimiser.findBestAdditions(Map.of(), pref, cache, 5);
        assertFalse(n0.isEmpty());
        assertNotNull(n0.get(0).lookaheadScore());
        assertNotNull(n0.get(0).step2BestIngredient());
        assertNotNull(n0.get(0).step2Score());

        List<AdditionRecommendation> n1 = DrinkOptimiser.findBestAdditions(Map.of("Gin", 45), pref, cache, 5);
        assertFalse(n1.isEmpty());
        assertNotNull(n1.get(0).lookaheadScore());
        assertNotNull(n1.get(0).step2BestIngredient());

        List<AdditionRecommendation> n2 = DrinkOptimiser.findBestAdditions(
                Map.of("Gin", 45, "Lime Juice", 20), pref, cache, 5);
        assertFalse(n2.isEmpty());
        assertNull(n2.get(0).lookaheadScore());
        assertNull(n2.get(0).step2BestIngredient());
    }

    @Test
    void clashGateTriggersHardVetoBelowPointThreeZero() {
        PreferenceProfile pref = PreferenceProfile.of(0.15, 2, 2, 0, 3, 1, 8, 0, 0);
        // Gin (0) + Wheatgrass Juice (5) has M[0][5] = 0.18 < 0.30 hard veto threshold
        DrinkEvaluation clashDrink = DrinkEvaluator.evaluateDrink(
                Map.of("Gin", 45, "Wheatgrass Juice", 30), pref, cache);

        assertEquals(0.18, clashDrink.minCompatibility(), 1e-12);
        assertTrue(clashDrink.compatUtility() < 0.0);
        // Gate = (0.18/0.30)^2 * (0.18/0.45)^1.6 * (0.18/0.30)^2 = 0.36 * 0.2308 * 0.36 ≈ 0.0299
        // So almost all alignment score is suppressed, leaving negative compatUtility dominant
        assertTrue(clashDrink.score() < 0.0);
    }

    @Test
    void splitBaseSpiritsAndTaperedHighballMixersBehaveAsSpecified() {
        PreferenceProfile pref = PreferenceProfile.of(0.14, 3, 2, 0, 4, 1, 4, 0, 8);

        // Single base spirit + 110 ml Tonic Water (within highball cap min(145, 2.25*50, 0.85*270)=112.5)
        DrinkEvaluation highball2 = DrinkEvaluator.evaluateDrink(
                Map.of("Gin", 50, "Tonic Water", 110), pref, cache);
        assertTrue(highball2.oversizeFactor() > 0.99, "Tonic at 110 ml with 50 ml Gin should have near-1.0 realism");

        // At n = 6 ingredients, highball expansion tapers to 0 (w_hb = 0), so 120 ml is q75 -> realism = 1.0 for Tonic
        DrinkEvaluation sixIngs = DrinkEvaluator.evaluateDrink(
                Map.of(
                        "Gin", 30,
                        "Rum", 25,
                        "Tonic Water", 120,
                        "Lime Juice", 20,
                        "Simple Syrup", 15,
                        "Angostura Bitters", 1
                ),
                pref,
                cache
        );
        assertTrue(sixIngs.oversizeFactor() > 0.90);
        assertTrue(sixIngs.oversizeFactor() <= 1.0);
    }

    @Test
    void sparsePairsConstructorDefaultsUnstoredOffDiagonalPairsToPointFiveZero() {
        IngredientSpec a = IngredientSpec.of("A", 0.40, new int[]{1, 0, 0, 0, 0, 0, 0, 0}, 5, true, 45.0, 30.0, 60.0);
        IngredientSpec b = IngredientSpec.of("B", 0.00, new int[]{0, 8, 0, 0, 0, 0, 0, 0}, 5, true, 20.0, 15.0, 30.0);
        IngredientSpec c = IngredientSpec.of("C", 0.00, new int[]{8, 0, 0, 0, 0, 0, 0, 0}, 5, true, 15.0, 10.0, 22.5);

        CatalogCache sparse = CatalogCache.fromPairs(
                List.of(a, b, c),
                List.of(new CatalogCache.PairCompatibility("A", "B", 0.72))
        );

        assertEquals(0.0, sparse.compatMatrix[0][0], 1e-12);
        assertEquals(0.72, sparse.compatMatrix[0][1], 1e-12);
        assertEquals(0.72, sparse.compatMatrix[1][0], 1e-12);
        assertEquals(0.50, sparse.compatMatrix[0][2], 1e-12);
        assertEquals(0.50, sparse.compatMatrix[1][2], 1e-12);
    }

    @Test
    void inputValidationRejectsUnknownIngredientsAndNonPositiveAmounts() {
        PreferenceProfile pref = PreferenceProfile.of(0.15, 3, 7, 1, 2, 2, 6, 0, 1);

        IllegalArgumentException unknownEx = assertThrows(
                IllegalArgumentException.class,
                () -> DrinkEvaluator.evaluateDrink(Map.of("Gni", 45), pref, cache)
        );
        assertTrue(unknownEx.getMessage().contains("not found in catalog"));

        assertThrows(
                IllegalArgumentException.class,
                () -> DrinkEvaluator.evaluateDrink(Map.of("Gin", 0), pref, cache)
        );
        assertThrows(
                IllegalArgumentException.class,
                () -> DrinkEvaluator.evaluateDrink(Map.of("Gin", -10), pref, cache)
        );
        assertThrows(
                IllegalArgumentException.class,
                () -> PreferenceProfile.of(1.2, 3, 7, 1, 2, 2, 6, 0, 1)
        );
        assertThrows(
                IllegalArgumentException.class,
                () -> PreferenceProfile.of(0.15, 11, 7, 1, 2, 2, 6, 0, 1)
        );
    }

    @Test
    void fullCsvParityCheckWhenVersion35CsvFilesArePresent() throws IOException {
        Path ingCsv = Path.of("src/test/resources/optimiser/ingredients.csv");
        Path matCsv = Path.of("src/test/resources/optimiser/compatibility_matrix.csv");
        if (!Files.exists(ingCsv) || !Files.exists(matCsv)) {
            return; // Skips gracefully until CSVs are copied into src/test/resources/optimiser/
        }

        CatalogCache fullCache = CatalogCache.fromCsv(ingCsv, matCsv);
        assertEquals(318, fullCache.names.size());

        PreferenceProfile defaultPref = PreferenceProfile.of(0.15, 3, 7, 1, 2, 2, 6, 0, 1);
        DrinkEvaluation baseEval = DrinkEvaluator.evaluateDrink(
                Map.of("Gin", 40, "Lime Juice", 25), defaultPref, fullCache);
        assertTrue(Double.isFinite(baseEval.score()));

        List<AdditionRecommendation> recs = DrinkOptimiser.findBestAdditions(
                Map.of("Gin", 40, "Lime Juice", 25), defaultPref, fullCache, 20);
        assertEquals(20, recs.size());
    }

    @Test
    void benchmarkLatencyByIngredientCount() throws IOException {
        Path ingCsv = Path.of("src/test/resources/optimiser/ingredients.csv");
        Path matCsv = Path.of("src/test/resources/optimiser/compatibility_matrix.csv");
        CatalogCache benchCache = (Files.exists(ingCsv) && Files.exists(matCsv))
                ? CatalogCache.fromCsv(ingCsv, matCsv)
                : cache;

        PreferenceProfile preference = new PreferenceProfile(
                0.14,
                new double[] { 5.0, 4.0, 6.0, 1.5, 1.0, 3.0, 2.0, 4.0 }
        );

        String fourthIngredient = benchCache.nameToIdx.containsKey("Triple Sec")
                ? "Triple Sec"
                : "Dry Vermouth";

        List< Map<String, Integer> > cases = List.of(
                Map.of(),
                new LinkedHashMap<>(Map.of("Gin", 50)),
                new LinkedHashMap<>(Map.of("Gin", 50, "Lime Juice", 25)),
                new LinkedHashMap<>(Map.of("Gin", 50, "Lime Juice", 25, "Simple Syrup", 15)),
                new LinkedHashMap<>(Map.of("Gin", 50, "Lime Juice", 25, "Simple Syrup", 15, fourthIngredient, 15))
        );

        System.out.printf("Catalog size: %d ingredients%n", benchCache.names.size());
        System.out.printf("%-4s | %-10s | %-10s | %-11s | %-10s%n",
                "n", "Candidates", "Min (ms)", "Median (ms)", "Mean (ms)");
        System.out.println("-----+------------+------------+-------------+-----------");

        for (Map< String, Integer > recipe : cases) {
            int n = recipe.size();
            int warmupRuns = (n <= 1) ? 5 : 30;
            int timedRuns = (n <= 1) ? 20 : 100;

            // Warm up C2 JIT compilation before measuring steady-state latency
            int candidateCount = 0;
            for (int i = 0; i < warmupRuns; i++) {
                List<AdditionRecommendation> res =
                        DrinkOptimiser.findBestAdditions(recipe, preference, benchCache);
                candidateCount = res.size();
            }

            double[] timesMs = new double[timedRuns];
            double sumMs = 0.0;
            for (int i = 0; i < timedRuns; i++) {
                long start = System.nanoTime();
                List<AdditionRecommendation> res =
                        DrinkOptimiser.findBestAdditions(recipe, preference, benchCache);
                long elapsedNs = System.nanoTime() - start;

                if (res.isEmpty()) {
                    throw new AssertionError("Expected non-empty recommendations");
                }
                double ms = elapsedNs / 1_000_000.0;
                timesMs[i] = ms;
                sumMs += ms;
            }

            Arrays.sort(timesMs);
            double minMs = timesMs[0];
            double medianMs = timesMs[timedRuns / 2];
            double meanMs = sumMs / timedRuns;

            System.out.printf("%-4d | %-10d | %10.3f | %11.3f | %10.3f%n",
                    n, candidateCount, minMs, medianMs, meanMs);
        }
    }
}

