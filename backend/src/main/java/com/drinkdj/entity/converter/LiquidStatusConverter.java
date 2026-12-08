package com.drinkdj.entity.converter;

import com.drinkdj.entity.enums.LiquidStatus;

import jakarta.persistence.Converter;

@Converter(autoApply = true)
public class LiquidStatusConverter extends LowercaseEnumConverter<LiquidStatus> {
    public LiquidStatusConverter() {
        super(LiquidStatus.class);
    }
}
