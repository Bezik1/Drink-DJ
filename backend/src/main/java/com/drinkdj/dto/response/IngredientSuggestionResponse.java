package com.drinkdj.dto.response;

import java.math.BigDecimal;

public record IngredientSuggestionResponse(String ingredientName, BigDecimal score) {}
