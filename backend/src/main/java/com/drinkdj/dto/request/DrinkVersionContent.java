package com.drinkdj.dto.request;

import java.util.List;

public interface DrinkVersionContent {
    String name();
    String branch();
    String message();
    List<IngredientAmountRequest> ingredients();
    FlavourPreferencesRequest wantedFlavour();
}
