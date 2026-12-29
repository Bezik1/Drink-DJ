package com.drinkdj.dto.response;

import java.math.BigDecimal;

public record FlavourPreferencesResponse(
    BigDecimal strength, Integer sweetness, Integer sourness, Integer spiciness, Integer bitterness,
    Integer fruitiness, Integer herbalness, Integer smokiness, Integer fizziness
) {}
