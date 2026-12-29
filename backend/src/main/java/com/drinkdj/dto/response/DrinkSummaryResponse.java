package com.drinkdj.dto.response;

import java.math.BigDecimal;

public record DrinkSummaryResponse(
    Integer drinkId, String name, String baseSpirit, Long popularity, BigDecimal averageRating
) {}
