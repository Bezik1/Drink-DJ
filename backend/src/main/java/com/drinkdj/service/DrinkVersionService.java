package com.drinkdj.service;

import com.drinkdj.dto.request.CreateDrinkVersionRequest;
import com.drinkdj.dto.request.DrinkVersionContent;
import com.drinkdj.dto.request.FlavourPreferencesRequest;
import com.drinkdj.dto.request.IngredientAmountRequest;
import com.drinkdj.dto.response.DrinkVersionResponse;
import com.drinkdj.dto.response.CalculatedValuesResponse;
import com.drinkdj.entity.Drink;
import com.drinkdj.entity.DrinkVersion;
import com.drinkdj.entity.Ingredient;
import com.drinkdj.entity.User;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.DrinkMapper;
import com.drinkdj.mapper.FlavourMapper;
import com.drinkdj.repository.DrinkRepository;
import com.drinkdj.repository.DrinkVersionRepository;
import com.drinkdj.repository.IngredientRepository;
import com.drinkdj.repository.UserRepository;
import com.drinkdj.repository.FlavourPreferencesRepository;
import java.math.BigDecimal;
import java.util.List;
import java.util.LinkedHashMap;
import java.util.Map;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class DrinkVersionService {

    private final DrinkVersionRepository drinkVersionRepository;
    private final FlavourPreferencesRepository flavourPreferencesRepository;
    private final OptimiserService optimiserService;
    private final DrinkRepository drinkRepository;
    private final IngredientRepository ingredientRepository;
    private final UserRepository userRepository;
    private final DrinkMapper drinkMapper;
    private final FlavourMapper flavourMapper;

    @Transactional(readOnly = true)
    public DrinkVersionResponse get(Integer drinkVersionId, String email) {
        return toResponse(requireVersion(drinkVersionId), email);
    }

    @Transactional
    public DrinkVersionResponse create(Integer drinkId, String email, CreateDrinkVersionRequest request) {
        User author = userRepository.findById(email).orElseThrow(() -> ApiException.notFound("User", email));
        Drink drink = drinkRepository.findById(drinkId)
                .orElseThrow(() -> ApiException.notFound("Drink", drinkId));
        DrinkVersion base = requireVersion(request.baseDrinkVersionId());
        int versionNumber = drinkVersionRepository.getHighestVersionNumber(drinkId) + 1;
        return toResponse(saveNewVersion(drink, base, author, versionNumber, request), email);
    }

    @Transactional
    public DrinkVersionResponse changeWantedFlavour(
        Integer drinkVersionId, String email, FlavourPreferencesRequest request
    ) {
        DrinkVersion version = requireVersion(drinkVersionId);
        if (version.getAuthor() == null || !version.getAuthor().getEmail().equals(email)) {
            throw ApiException.forbidden("Only the author of a drink version can change its wanted flavour.");
        }
        version.getWantedFlavour().change(request.strength(), flavourMapper.toProfile(request));
        drinkVersionRepository.flush();
        return toResponse(version, email);
    }

    @Transactional
    public DrinkVersion saveNewVersion(
        Drink drink, DrinkVersion base, User author, int versionNumber, DrinkVersionContent content
    ) {
        rejectRepeatedIngredients(content.ingredients());
        DrinkVersion version = new DrinkVersion(drink, base, author, versionNumber,
                content.name().trim(), content.branch().trim(), content.message());
        for (IngredientAmountRequest item : content.ingredients()) {
            Ingredient ingredient = ingredientRepository.findById(item.ingredientName())
                    .orElseThrow(() -> ApiException.notFound("Ingredient", item.ingredientName()));
            version.addIngredient(ingredient, item.amount());
        }
        version.defineWantedFlavour(content.wantedFlavour().strength(),
                flavourMapper.toProfile(content.wantedFlavour()));
        return drinkVersionRepository.saveAndFlush(version);
    }

    private DrinkVersionResponse toResponse(DrinkVersion version, String email) {
        Map<String, Integer> amounts = new LinkedHashMap<>();
        version.getIngredients()
                .forEach(item -> amounts.put(item.getIngredient().getName(), item.getAmount()));

        FlavourPreferences wanted = version.getWantedFlavour();
        CalculatedValuesResponse calculated = flavourMapper.toCalculated(
                optimiserService.evaluate(amounts,
                        flavourMapper.toOptimiser(wanted.getStrength(), wanted.getFlavours())));

        BigDecimal estimatedMatch = email == null ? null : flavourPreferencesRepository.findByUserEmail(email)
                .map(prefs -> flavourMapper.toScore(optimiserService.evaluate(
                        amounts, flavourMapper.toOptimiser(prefs.getStrength(), prefs.getFlavours()))))
                .orElse(null);

        return drinkMapper.toVersionResponse(version, calculated, estimatedMatch);
    }

    private DrinkVersion requireVersion(Integer drinkVersionId) {
        return drinkVersionRepository.findById(drinkVersionId)
                .orElseThrow(() -> ApiException.notFound("Drink version", drinkVersionId));
    }

    private static void rejectRepeatedIngredients(List<IngredientAmountRequest> ingredients) {
        long distinct = ingredients.stream().map(IngredientAmountRequest::ingredientName).distinct().count();
        if (distinct != ingredients.size()) {
            throw ApiException.invalidRequest("Every ingredient can be added to a drink version only once.");
        }
    }
}
