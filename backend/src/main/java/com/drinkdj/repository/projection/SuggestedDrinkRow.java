package com.drinkdj.repository.projection;

import java.math.BigDecimal;

public interface SuggestedDrinkRow {
    Integer getDrinkId();

    String getName();

    BigDecimal getEstimatedMatch();
}
