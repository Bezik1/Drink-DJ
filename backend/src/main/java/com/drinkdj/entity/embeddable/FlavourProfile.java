package com.drinkdj.entity.embeddable;

import jakarta.persistence.Embeddable;

@Embeddable
public record FlavourProfile(
    Integer sweetness,
    Integer sourness,
    Integer spiciness,
    Integer bitterness,
    Integer fruitiness,
    Integer herbalness,
    Integer smokiness,
    Integer fizziness
) {}
