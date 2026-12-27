package com.drinkdj.dto.request;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.List;

public record CreateDrinkVersionRequest(
    @NotNull Integer baseDrinkVersionId,
    @NotBlank @Size(max = 100) String name,
    @NotBlank @Size(max = 100) String branch,
    @Size(max = 1000) String message,
    @NotEmpty List<@Valid @NotNull IngredientAmountRequest> ingredients,
    @NotNull @Valid FlavourPreferencesRequest wantedFlavour
) implements DrinkVersionContent {}
