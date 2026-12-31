package com.drinkdj.service;

import com.drinkdj.exception.ApiException;
import com.drinkdj.optimiser.AdditionRecommendation;
import com.drinkdj.optimiser.CatalogCache;
import com.drinkdj.optimiser.DrinkEvaluation;
import com.drinkdj.optimiser.DrinkEvaluator;
import com.drinkdj.optimiser.DrinkOptimiser;
import com.drinkdj.optimiser.PreferenceProfile;
import java.util.List;
import java.util.Map;
import java.util.Set;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class OptimiserService {

    private final IngredientCatalogue ingredientCatalogue;

    public List<AdditionRecommendation> recommend(
            Map<String, Integer> currentIngredients,
            PreferenceProfile preference,
            int topN
    ) {
        CatalogCache cache = ingredientCatalogue.get();
        requireKnownIngredients(currentIngredients.keySet(), cache);
        return DrinkOptimiser.findBestAdditions(currentIngredients, preference, cache, topN);
    }

    public DrinkEvaluation evaluate(
            Map<String, Integer> ingredients,
            PreferenceProfile preference
    ) {
        CatalogCache cache = ingredientCatalogue.get();
        requireKnownIngredients(ingredients.keySet(), cache);
        return DrinkEvaluator.evaluateDrink(ingredients, preference, cache);
    }

    private void requireKnownIngredients(Set<String> names, CatalogCache cache) {
        for (String name : names) {
            if (!cache.nameToIdx.containsKey(name)) {
                throw ApiException.notFound("Ingredient", name);
            }
        }
    }
}