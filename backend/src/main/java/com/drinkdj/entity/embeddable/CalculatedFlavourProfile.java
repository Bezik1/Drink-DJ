package com.drinkdj.entity.embeddable;

import java.math.BigDecimal;

import jakarta.persistence.Embeddable;

@Embeddable 
public record CalculatedFlavourProfile(
    BigDecimal sweetness,
    BigDecimal sourness,
    BigDecimal spiciness,
    BigDecimal bitterness,
    BigDecimal fruitiness,
    BigDecimal herbalness,
    BigDecimal smokiness,
    BigDecimal fizziness
) {}
