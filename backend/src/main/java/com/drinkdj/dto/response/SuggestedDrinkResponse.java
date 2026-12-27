package com.drinkdj.dto.response;

import java.math.BigDecimal;

public record SuggestedDrinkResponse(Integer drinkId, String name, BigDecimal estimatedMatch) {}
