package com.drinkdj.repository.projection;

import java.math.BigDecimal;

public interface IngredientSuggestionRow {
    String getIngredientName();

    BigDecimal getScore();
}
