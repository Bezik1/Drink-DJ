package com.drinkdj.repository.projection;

import java.math.BigDecimal;

public interface DrinkSearchRow {
    Integer getDrinkId();

    String getName();

    String getBaseSpirit();

    Long getPopularity();

    BigDecimal getAverageRating();
}
