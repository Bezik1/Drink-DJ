package com.drinkdj.mapper;

import com.drinkdj.dto.request.FlavourPreferencesRequest;
import com.drinkdj.dto.response.CalculatedValuesResponse;
import com.drinkdj.dto.response.FlavourPreferencesResponse;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.entity.embeddable.FlavourProfile;
import com.drinkdj.optimiser.PreferenceProfile;
import java.math.BigDecimal;
import org.springframework.stereotype.Component;
import com.drinkdj.entity.embeddable.CalculatedFlavourProfile;
import com.drinkdj.optimiser.DrinkEvaluation;
import java.math.RoundingMode;

@Component
public class FlavourMapper {

    public FlavourProfile toProfile(FlavourPreferencesRequest request) {
        return new FlavourProfile(request.sweetness(), request.sourness(), request.spiciness(),
                request.bitterness(), request.fruitiness(), request.herbalness(),
                request.smokiness(), request.fizziness());
    }

    public FlavourPreferencesResponse toResponse(FlavourPreferences preferences) {
        FlavourProfile f = preferences.getFlavours();
        return new FlavourPreferencesResponse(preferences.getStrength(), f.sweetness(), f.sourness(),
                f.spiciness(), f.bitterness(), f.fruitiness(), f.herbalness(), f.smokiness(), f.fizziness());
    }

    public CalculatedValuesResponse toCalculated(DrinkEvaluation evaluation) {
        double[] f = evaluation.flavors();
        CalculatedFlavourProfile flavours = new CalculatedFlavourProfile(
                round(f[0], 2),
                round(f[1], 2),
                round(f[2], 2),
                round(f[3], 2),
                round(f[4], 2),
                round(f[5], 2),
                round(f[6], 2),
                round(f[7], 2));
        BigDecimal strength = round(evaluation.strength(), 3);
        return new CalculatedValuesResponse(
                strength,
                evaluation.strength() == 0.0,
                flavours,
                round(evaluation.compatibility(), 2),
                round(evaluation.score(), 2));
    }

    public BigDecimal toScore(DrinkEvaluation evaluation) {
        return round(evaluation.score(), 2);
    }

    private BigDecimal round(double value, int scale) {
        return BigDecimal.valueOf(value).setScale(scale, RoundingMode.HALF_UP);
    }

    public PreferenceProfile toOptimiser(BigDecimal strength, FlavourProfile flavours) {
        return new PreferenceProfile(strength.doubleValue(), toArray(flavours));
    }

    public double[] toArray(FlavourProfile f) {
        return new double[] {f.sweetness(), f.sourness(), f.spiciness(), f.bitterness(),
                f.fruitiness(), f.herbalness(), f.smokiness(), f.fizziness()};
    }
}
