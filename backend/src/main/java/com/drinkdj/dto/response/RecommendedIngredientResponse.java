package com.drinkdj.dto.response;

public record RecommendedIngredientResponse(
    String ingredientName, int recommendedAmount, double recommendationScore
) {}
