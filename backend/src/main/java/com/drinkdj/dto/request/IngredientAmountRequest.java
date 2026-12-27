package com.drinkdj.dto.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;

public record IngredientAmountRequest(@NotBlank String ingredientName, @NotNull @Positive Integer amount) {}
