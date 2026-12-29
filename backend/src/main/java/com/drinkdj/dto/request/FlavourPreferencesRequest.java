package com.drinkdj.dto.request;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import java.math.BigDecimal;

public record FlavourPreferencesRequest(
    @NotNull @DecimalMin("0.0") @DecimalMax("1.0") @Digits(integer = 1, fraction = 3) BigDecimal strength,
    @NotNull @Min(0) @Max(10) Integer sweetness,
    @NotNull @Min(0) @Max(10) Integer sourness,
    @NotNull @Min(0) @Max(10) Integer spiciness,
    @NotNull @Min(0) @Max(10) Integer bitterness,
    @NotNull @Min(0) @Max(10) Integer fruitiness,
    @NotNull @Min(0) @Max(10) Integer herbalness,
    @NotNull @Min(0) @Max(10) Integer smokiness,
    @NotNull @Min(0) @Max(10) Integer fizziness
) {}
