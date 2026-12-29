package com.drinkdj.dto.request;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.List;

public record CreateDrinkRequest(
    @NotBlank @Size(max = 100) String name,
    @Size(max = 1000) String description,
    @Size(max = 255) String photo,
    @Size(max = 100) String branch,
    @Size(max = 1000) String message,
    @NotEmpty List<@Valid @NotNull IngredientAmountRequest> ingredients,
    @NotNull @Valid FlavourPreferencesRequest wantedFlavour
) implements DrinkVersionContent {
    public CreateDrinkRequest {
        branch = branch == null || branch.isBlank() ? "main" : branch;
        photo = photo == null || photo.isBlank() ? null : photo;
    }
}
