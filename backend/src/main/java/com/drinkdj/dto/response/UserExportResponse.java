package com.drinkdj.dto.response;

import java.time.LocalDateTime;
import java.util.List;

public record UserExportResponse(
    String username,
    LocalDateTime dateOfExport,
    FlavourPreferencesResponse flavourPreferences,
    List<ExportedDrinkVersion> drinkVersions,
    List<ReviewResponse> reviews
) {
    public record ExportedDrinkVersion(String drinkName, DrinkVersionResponse drinkVersion) {}
}
