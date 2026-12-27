package com.drinkdj.dto.response;

import com.drinkdj.entity.embeddable.CalculatedFlavourProfile;
import java.math.BigDecimal;

public record CalculatedValuesResponse(
    BigDecimal strength, Boolean mocktail, CalculatedFlavourProfile flavours,
    BigDecimal compatibilityScore, BigDecimal score
) {}
