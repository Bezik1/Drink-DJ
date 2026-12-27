package com.drinkdj.mapper;

import com.drinkdj.dto.request.FlavourPreferencesRequest;
import com.drinkdj.dto.response.CalculatedValuesResponse;
import com.drinkdj.dto.response.FlavourPreferencesResponse;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.entity.embeddable.FlavourProfile;
import com.drinkdj.entity.view.DrinkVersionDetails;
import com.drinkdj.optimiser.PreferenceProfile;
import java.math.BigDecimal;
import org.springframework.stereotype.Component;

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

    public CalculatedValuesResponse toCalculated(DrinkVersionDetails details) {
        return new CalculatedValuesResponse(details.getStrength(), details.getMocktail(), details.getFlavours(),
                details.getCompatibilityScore(), details.getScore());
    }

    public PreferenceProfile toOptimiser(BigDecimal strength, FlavourProfile flavours) {
        return new PreferenceProfile(strength.doubleValue(), toArray(flavours));
    }

    public double[] toArray(FlavourProfile f) {
        return new double[] {f.sweetness(), f.sourness(), f.spiciness(), f.bitterness(),
                f.fruitiness(), f.herbalness(), f.smokiness(), f.fizziness()};
    }
}
