package com.drinkdj.service;

import com.drinkdj.entity.Ingredient;
import com.drinkdj.entity.enums.LiquidStatus;
import com.drinkdj.mapper.FlavourMapper;
import com.drinkdj.optimiser.CatalogCache;
import com.drinkdj.optimiser.CatalogCache.PairCompatibility;
import com.drinkdj.optimiser.IngredientSpec;
import com.drinkdj.repository.IngredientRepository;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Component;

@Component
@RequiredArgsConstructor
public class IngredientCatalogue {

    private final IngredientRepository ingredientRepository;
    private final FlavourMapper flavourMapper;
    private CatalogCache cache;

    public synchronized CatalogCache get() {
        if (cache == null) {
            cache = load();
        }
        return cache;
    }

    private CatalogCache load() {
        List<Ingredient> ingredients = ingredientRepository.findAll(Sort.by("name"));
        List<PairCompatibility> pairs = ingredientRepository.findAllPairs().stream()
                .map(pair -> new PairCompatibility(pair.getFirstIngredientName(),
                        pair.getSecondIngredientName(), pair.getCompatibility().doubleValue()))
                .toList();
        return CatalogCache.fromPairs(ingredients.stream().map(this::toSpec).toList(), pairs);
    }

    private IngredientSpec toSpec(Ingredient ingredient) {
        return new IngredientSpec(
                ingredient.getName(),
                ingredient.getStrength().doubleValue(),
                flavourMapper.toArray(ingredient.getFlavours()),
                ingredient.getIntensity(),
                ingredient.getLiquidStatus() == LiquidStatus.LIQUID,
                ingredient.getMedianAmount().doubleValue(),
                ingredient.getLowerQuartileAmount().doubleValue(),
                ingredient.getUpperQuartileAmount().doubleValue());
    }
}
