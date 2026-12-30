package com.drinkdj.service;

import com.drinkdj.dto.request.CreateDrinkRequest;
import com.drinkdj.dto.request.DrinkSearchCriteria;
import com.drinkdj.dto.response.CountResponse;
import com.drinkdj.dto.response.DrinkReferenceResponse;
import com.drinkdj.dto.response.DrinkResponse;
import com.drinkdj.dto.response.DrinkSummaryResponse;
import com.drinkdj.dto.response.DrinkVersionResponse;
import com.drinkdj.dto.response.DrinkVersionSummaryResponse;
import com.drinkdj.dto.response.PageResponse;
import com.drinkdj.dto.response.SuggestedDrinkResponse;
import com.drinkdj.entity.Drink;
import com.drinkdj.entity.User;
import com.drinkdj.entity.view.DrinkDetails;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.DrinkMapper;
import com.drinkdj.repository.DrinkRepository;
import com.drinkdj.repository.DrinkVersionRepository;
import com.drinkdj.repository.UserRepository;
import com.drinkdj.repository.view.DrinkDetailsRepository;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.mapper.FlavourMapper;
import com.drinkdj.optimiser.PreferenceProfile;
import com.drinkdj.repository.FlavourPreferencesRepository;
import java.math.BigDecimal;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Objects;

@Service
@RequiredArgsConstructor
public class DrinkService {

    private final DrinkRepository drinkRepository;
    private final DrinkDetailsRepository drinkDetailsRepository;
    private final DrinkVersionRepository drinkVersionRepository;
    private final UserRepository userRepository;
    private final DrinkVersionService drinkVersionService;
    private final DrinkMapper drinkMapper;
    private final FlavourPreferencesRepository flavourPreferencesRepository;
    private final OptimiserService optimiserService;
    private final FlavourMapper flavourMapper;

    @Transactional(readOnly = true)
    public PageResponse<DrinkSummaryResponse> search(DrinkSearchCriteria criteria, int page, int size) {
        List<DrinkSummaryResponse> items = drinkRepository.search(
                        escapeWildcards(criteria.text()), toArray(criteria.baseSpirits()), criteria.mocktail(),
                        toArray(criteria.includedIngredients()), toArray(criteria.excludedIngredients()),
                        criteria.sort(), size, (long) page * size)
                .stream().map(drinkMapper::toSummary).toList();
        return PageResponse.of(items, page, size, count(criteria).count());
    }

    @Transactional(readOnly = true)
    public CountResponse count(DrinkSearchCriteria criteria) {
        return new CountResponse(drinkRepository.countSearchResults(
                escapeWildcards(criteria.text()), toArray(criteria.baseSpirits()), criteria.mocktail(),
                toArray(criteria.includedIngredients()), toArray(criteria.excludedIngredients()),
                criteria.sort()));
    }

    @Transactional(readOnly = true)
    public List<DrinkSummaryResponse> popular(int limit) {
        return drinkRepository.search(null, null, null, null, null, "popularity", limit, 0).stream()
                .map(drinkMapper::toSummary).toList();
    }

    @Transactional(readOnly = true)
    public List<SuggestedDrinkResponse> suggested(String email, int limit) {
        if (limit <= 0) {
            return List.of();
        }
        FlavourPreferences preferences = flavourPreferencesRepository.findByUserEmail(email)
                .orElseThrow(() -> ApiException.notFound("Flavour preferences of user", email));
        PreferenceProfile userProfile = flavourMapper.toOptimiser(
                preferences.getStrength(), preferences.getFlavours());

        List<Integer> latestIds = drinkVersionRepository.findAllLatestVersionIds().stream()
                .filter(Objects::nonNull)
                .toList();
        if (latestIds.isEmpty()) {
            return List.of();
        }

        return drinkVersionRepository.findAllWithIngredientsByIds(latestIds).stream()
                .map(version -> {
                    Map<String, Integer> amounts = new LinkedHashMap<>();
                    version.getIngredients()
                            .forEach(item -> amounts.put(item.getIngredient().getName(), item.getAmount()));
                    BigDecimal estimatedMatch = flavourMapper.toScore(
                            optimiserService.evaluate(amounts, userProfile));
                    return new SuggestedDrinkResponse(
                            version.getDrink().getDrinkId(),
                            version.getDrink().getName(),
                            estimatedMatch);
                })
                .sorted(Comparator.comparing(SuggestedDrinkResponse::estimatedMatch,
                                Comparator.nullsLast(Comparator.reverseOrder()))
                        .thenComparing(SuggestedDrinkResponse::drinkId))
                .limit(limit)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<DrinkReferenceResponse> match(List<String> ingredientNames) {
        return drinkRepository.matchDrinks(ingredientNames.toArray(String[]::new)).stream()
                .map(drinkMapper::toReference).toList();
    }

    @Transactional(readOnly = true)
    public DrinkResponse get(Integer drinkId, String email) {
        Drink drink = requireDrink(drinkId);
        DrinkDetails details = drinkDetailsRepository.findById(drinkId)
                .orElseThrow(() -> ApiException.notFound("Drink", drinkId));
        DrinkVersionResponse latestVersion = drinkVersionService.get(
                drinkVersionRepository.getLatestDrinkVersionId(drinkId), email);
        return drinkMapper.toResponse(drink, details,
                drinkVersionRepository.countDrinkVersions(drinkId), latestVersion);
    }

    @Transactional(readOnly = true)
    public List<DrinkVersionSummaryResponse> history(Integer drinkId) {
        requireDrink(drinkId);
        return drinkVersionRepository.findHistory(drinkId).stream().map(drinkMapper::toVersionSummary).toList();
    }

    @Transactional
    public DrinkResponse create(String email, CreateDrinkRequest request) {
        User author = userRepository.findById(email).orElseThrow(() -> ApiException.notFound("User", email));
        Drink drink = drinkRepository.save(
                new Drink(request.name().trim(), request.description(), request.photo()));
        drinkVersionService.saveNewVersion(drink, null, author, 1, request);
        return get(drink.getDrinkId(), email);
    }

    private Drink requireDrink(Integer drinkId) {
        return drinkRepository.findById(drinkId).orElseThrow(() -> ApiException.notFound("Drink", drinkId));
    }

    private static String escapeWildcards(String text) {
        return text == null ? null : text.replaceAll("([\\\\%_])", "\\\\$1");
    }

    private static String[] toArray(List<String> values) {
        return values == null || values.isEmpty() ? null : values.toArray(String[]::new);
    }
}
