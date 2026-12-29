package com.drinkdj.dto.request;

import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.List;

public record DrinkSearchCriteria(
    @Size(max = 100) String text,
    List<String> baseSpirits,
    Boolean mocktail,
    List<String> includedIngredients,
    List<String> excludedIngredients,
    @Pattern(regexp = "popularity|average_rating") String sort
) {
    public DrinkSearchCriteria {
        text = text == null || text.isBlank() ? null : text.trim();
        sort = sort == null ? "popularity" : sort;
    }
}
