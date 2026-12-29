package com.drinkdj.dto.request;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import java.util.List;

public record RecommendationRequest(
    @NotNull List<@Valid @NotNull IngredientAmountRequest> ingredients,
    @Valid FlavourPreferencesRequest preferences,
    @Min(1) @Max(500) Integer limit
) {
    public RecommendationRequest {
        limit = limit == null ? 10 : limit;
    }
}
