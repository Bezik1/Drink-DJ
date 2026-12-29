package com.drinkdj.repository.projection;

import java.math.BigDecimal;

public interface IngredientPairRow {
    String getFirstIngredientName();

    String getSecondIngredientName();
    
    BigDecimal getCompatibility();
}
