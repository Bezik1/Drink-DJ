package com.drinkdj.dto.response;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

public record DrinkVersionResponse(
    Integer drinkVersionId, Integer drinkId, Integer baseDrinkVersionId, Integer versionNumber,
    String name, String branch, String message, String authorUsername, LocalDateTime dateOfCreation,
    List<IngredientAmountResponse> ingredients, FlavourPreferencesResponse wantedFlavour,
    CalculatedValuesResponse calculated, BigDecimal estimatedMatch
) {}
