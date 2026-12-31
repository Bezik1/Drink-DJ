package com.drinkdj.service;

import com.drinkdj.dto.request.EvaluateDrinkRequest;
import com.drinkdj.dto.request.FlavourPreferencesRequest;
import com.drinkdj.dto.request.IngredientAmountRequest;
import com.drinkdj.dto.request.RecommendationRequest;
import com.drinkdj.dto.response.CalculatedValuesResponse;
import com.drinkdj.dto.response.IngredientResponse;
import com.drinkdj.dto.response.RecommendedIngredientResponse;
import com.drinkdj.entity.DrinkVersion;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.FlavourMapper;
import com.drinkdj.optimiser.PreferenceProfile;
import com.drinkdj.repository.DrinkVersionRepository;
import com.drinkdj.repository.FlavourPreferencesRepository;
import com.drinkdj.repository.IngredientRepository;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class IngredientService {

    private final IngredientRepository ingredientRepository;
    private final DrinkVersionRepository drinkVersionRepository;
    private final FlavourPreferencesRepository flavourPreferencesRepository;
    private final OptimiserService optimiserService;
    private final FlavourMapper flavourMapper;

    @Transactional(readOnly = true)
    public List<IngredientResponse> list() {
        return ingredientRepository.findAll(Sort.by("name")).stream()
                .map(i -> new IngredientResponse(i.getName(), i.getStrength(), i.getFlavours(),
                        i.getIntensity(), i.getLiquidStatus(), i.getMedianAmount()))
                .toList();
    }

    @Transactional(readOnly = true)
    public List<RecommendedIngredientResponse> recommend(Integer drinkVersionId, String email, int limit) {
        Map<String, Integer> amounts = new LinkedHashMap<>();
        requireVersion(drinkVersionId).getIngredients()
                .forEach(item -> amounts.put(item.getIngredient().getName(), item.getAmount()));
        return recommend(amounts, preferencesOf(email), limit);
    }

    @Transactional(readOnly = true)
    public List<RecommendedIngredientResponse> recommend(RecommendationRequest request, String email) {
        Map<String, Integer> amounts = toAmountsMap(request.ingredients());
        PreferenceProfile preferences = resolvePreferences(request.preferences(), email);
        return recommend(amounts, preferences, request.limit());
    }

    @Transactional(readOnly = true)
    public CalculatedValuesResponse evaluate(EvaluateDrinkRequest request, String email) {
        Map<String, Integer> amounts = toAmountsMap(request.ingredients());
        PreferenceProfile preferences = resolvePreferences(request.preferences(), email);
        return flavourMapper.toCalculated(optimiserService.evaluate(amounts, preferences));
    }

    private Map<String, Integer> toAmountsMap(List<IngredientAmountRequest> ingredients) {
        Map<String, Integer> amounts = new LinkedHashMap<>();
        for (IngredientAmountRequest item : ingredients) {
            if (amounts.put(item.ingredientName(), item.amount()) != null) {
                throw ApiException.invalidRequest("Every ingredient can be added to a drink version only once.");
            }
        }
        return amounts;
    }

    private PreferenceProfile resolvePreferences(FlavourPreferencesRequest override, String email) {
        return override == null
                ? preferencesOf(email)
                : flavourMapper.toOptimiser(override.strength(), flavourMapper.toProfile(override));
    }

    private List<RecommendedIngredientResponse> recommend(
    Map<String, Integer> amounts, PreferenceProfile preferences, int limit
    ) {
        return optimiserService.recommend(amounts, preferences, limit).stream()
                .map(found -> new RecommendedIngredientResponse(found.ingredient(), found.optimalAmountMl(),
                        Math.round(found.score() * 100) / 100.0))
                .toList();
    }

    private PreferenceProfile preferencesOf(String email) {
        FlavourPreferences preferences = flavourPreferencesRepository.findByUserEmail(email)
                .orElseThrow(() -> ApiException.notFound("Flavour preferences of user", email));
        return flavourMapper.toOptimiser(preferences.getStrength(), preferences.getFlavours());
    }

    private DrinkVersion requireVersion(Integer drinkVersionId) {
        return drinkVersionRepository.findById(drinkVersionId)
                .orElseThrow(() -> ApiException.notFound("Drink version", drinkVersionId));
    }
}
