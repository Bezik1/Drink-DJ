package com.drinkdj;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.drinkdj.optimiser.AdditionRecommendation;
import com.drinkdj.optimiser.CatalogCache;
import com.drinkdj.optimiser.DrinkEvaluation;
import com.drinkdj.optimiser.DrinkEvaluator;
import com.drinkdj.optimiser.DrinkOptimiser;
import com.drinkdj.optimiser.PreferenceProfile;
import com.drinkdj.repository.IngredientRepository;
import com.drinkdj.repository.projection.IngredientPairRow;
import com.drinkdj.service.IngredientCatalogue;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.ActiveProfiles;

@SpringBootTest
@ActiveProfiles("test")
@Import(TestDatabase.class)
class IngredientCatalogueIntegrationTest {

    private static final double TOL = 1e-9;
    private static final List<String> TEST_ONLY_INGREDIENTS = List.of("White Rum", "Soda Water");

    @Autowired
    private IngredientCatalogue ingredientCatalogue;

    @Autowired
    private IngredientRepository ingredientRepository;

    @Test
    void loadsAndCachesCatalogueMatchingCsvSpecsAndPairs() throws IOException {
        Path ingCsv = Path.of("src/test/resources/optimiser/ingredients.csv");
        Path matCsv = Path.of("src/test/resources/optimiser/compatibility_matrix.csv");
        assertTrue(Files.exists(ingCsv), "Missing " + ingCsv);
        assertTrue(Files.exists(matCsv), "Missing " + matCsv);

        CatalogCache csvCache = CatalogCache.fromCsv(ingCsv, matCsv);
        CatalogCache dbCache = ingredientCatalogue.get();

        // Repeated calls return the same cached instance
        assertSame(dbCache, ingredientCatalogue.get());

        // 318 Version 35 catalogue ingredients + 2 test-only rows from tests.sql
        assertEquals(318, csvCache.names.size());
        assertEquals(csvCache.names.size() + TEST_ONLY_INGREDIENTS.size(), dbCache.names.size());
        for (String extra : TEST_ONLY_INGREDIENTS) {
            assertTrue(dbCache.nameToIdx.containsKey(extra), "Missing test fixture ingredient: " + extra);
        }

        // Every catalogue ingredient's properties and 8-axis flavour vector match the CSV
        // (catches any FlavourMapper.toArray ordering bug or decimal column rounding drift)
        for (String name : csvCache.names) {
            assertTrue(dbCache.nameToIdx.containsKey(name), "Missing catalogue ingredient in DB: " + name);
            int cIdx = csvCache.nameToIdx.get(name);
            int dIdx = dbCache.nameToIdx.get(name);

            assertEquals(csvCache.sigma[cIdx], dbCache.sigma[dIdx], TOL, name + " sigma");
            assertEquals(csvCache.intensity[cIdx], dbCache.intensity[dIdx], TOL, name + " intensity");
            assertEquals(csvCache.liquid[cIdx], dbCache.liquid[dIdx], TOL, name + " liquid");
            assertEquals(csvCache.medianMl[cIdx], dbCache.medianMl[dIdx], TOL, name + " medianMl");
            assertEquals(csvCache.q25Ml[cIdx], dbCache.q25Ml[dIdx], TOL, name + " q25Ml");
            assertEquals(csvCache.q75Ml[cIdx], dbCache.q75Ml[dIdx], TOL, name + " q75Ml");
            assertEquals(csvCache.isSpirit[cIdx], dbCache.isSpirit[dIdx], name + " isSpirit");
            assertEquals(csvCache.isMixer[cIdx], dbCache.isMixer[dIdx], name + " isMixer");
            assertEquals(csvCache.qMins[cIdx], dbCache.qMins[dIdx], name + " qMins");
            assertEquals(csvCache.qMaxs[cIdx], dbCache.qMaxs[dIdx], name + " qMaxs");

            for (int f = 0; f < csvCache.flavors[cIdx].length; f++) {
                assertEquals(csvCache.flavors[cIdx][f], dbCache.flavors[dIdx][f], TOL,
                        name + " flavors[" + f + "]");
            }
        }

        // Compatibility matrix is symmetric with 0.0 diagonal across all 320 rows
        int n = dbCache.names.size();
        for (int i = 0; i < n; i++) {
            assertEquals(0.0, dbCache.compatMatrix[i][i], 1e-12, "Non-zero diagonal at " + dbCache.names.get(i));
            for (int j = i + 1; j < n; j++) {
                assertEquals(dbCache.compatMatrix[i][j], dbCache.compatMatrix[j][i], 1e-12,
                        "Asymmetric pair: " + dbCache.names.get(i) + " / " + dbCache.names.get(j));
            }
        }

        // All 50,403 pairs among the 318 catalogue ingredients match the CSV
        for (int i = 0; i < csvCache.names.size(); i++) {
            String nameA = csvCache.names.get(i);
            int dA = dbCache.nameToIdx.get(nameA);
            for (int j = i + 1; j < csvCache.names.size(); j++) {
                String nameB = csvCache.names.get(j);
                int dB = dbCache.nameToIdx.get(nameB);
                assertEquals(csvCache.compatMatrix[i][j], dbCache.compatMatrix[dA][dB], TOL,
                        "Pair mismatch: " + nameA + " / " + nameB);
            }
        }
    }

    @Test
    void testOnlyIngredientsMatchStoredPairsAndDefaultUnstoredPairsToPointFiveZero() {
        CatalogCache dbCache = ingredientCatalogue.get();
        Map<String, Double> storedPairs = new HashMap<>();
        for (IngredientPairRow row : ingredientRepository.findAllPairs()) {
            storedPairs.put(
                    pairKey(row.getFirstIngredientName(), row.getSecondIngredientName()),
                    row.getCompatibility().doubleValue());
        }

        int unstoredChecked = 0;
        for (String extra : TEST_ONLY_INGREDIENTS) {
            int extraIdx = dbCache.nameToIdx.get(extra);
            for (int j = 0; j < dbCache.names.size(); j++) {
                if (j == extraIdx) {
                    continue;
                }
                String other = dbCache.names.get(j);
                Double stored = storedPairs.get(pairKey(extra, other));
                if (stored != null) {
                    assertEquals(stored, dbCache.compatMatrix[extraIdx][j], TOL,
                            "Stored pair mismatch: " + extra + " / " + other);
                } else {
                    assertEquals(0.50, dbCache.compatMatrix[extraIdx][j], 1e-12,
                            "Unstored pair did not default to 0.50: " + extra + " / " + other);
                    unstoredChecked++;
                }
            }
        }
        assertTrue(unstoredChecked > 0, "Expected at least one unstored pair to verify 0.50 fallback");
    }

    @Test
    void evaluatesAndRecommendsAgainstDbBackedCatalogue() {
        CatalogCache dbCache = ingredientCatalogue.get();
        PreferenceProfile pref = PreferenceProfile.of(0.15, 3, 7, 1, 2, 2, 6, 0, 1);

        // Intentionally checks finiteness/validity rather than CSV score equality because
        // White Rum and Soda Water shift rowMeans and globalMean slightly in the 320-row test DB.
        DrinkEvaluation ev = DrinkEvaluator.evaluateDrink(
                Map.of("White Rum", 45, "Lime Juice", 20), pref, dbCache);
        assertTrue(Double.isFinite(ev.score()));
        assertEquals(65, ev.volumeMl());

        List<AdditionRecommendation> recs = DrinkOptimiser.findBestAdditions(
                Map.of("Gin", 40, "Lime Juice", 25), pref, dbCache, 10);
        assertEquals(10, recs.size());
        assertFalse(recs.isEmpty());
        for (AdditionRecommendation rec : recs) {
            assertTrue(dbCache.nameToIdx.containsKey(rec.ingredient()));
            assertTrue(rec.optimalAmountMl() > 0);
            assertTrue(Double.isFinite(rec.score()));
        }
    }

    private static String pairKey(String a, String b) {
        return a.compareTo(b) < 0 ? a + "\0" + b : b + "\0" + a;
    }
}