package com.drinkdj.dto.response;

import com.drinkdj.entity.embeddable.FlavourProfile;
import com.drinkdj.entity.enums.LiquidStatus;
import java.math.BigDecimal;

public record IngredientResponse(
    String name, BigDecimal strength, FlavourProfile flavours, Integer intensity,
    LiquidStatus liquidStatus, BigDecimal medianAmount
) {}
