package com.drinkdj.dto.response;

import java.math.BigDecimal;

public record DrinkResponse(
    Integer drinkId, String name, String description, String photo, String baseSpirit, Long popularity,
    BigDecimal averageRating, int numberOfVersions, DrinkVersionResponse latestVersion
) {}
