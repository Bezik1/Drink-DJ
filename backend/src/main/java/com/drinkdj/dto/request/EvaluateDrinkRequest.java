package com.drinkdj.dto.request;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import java.util.List;

public record EvaluateDrinkRequest(
    @NotNull List<@Valid @NotNull IngredientAmountRequest> ingredients,
    @Valid FlavourPreferencesRequest preferences
) {}
