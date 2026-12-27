package com.drinkdj.dto.response;

import java.time.LocalDateTime;

public record DrinkVersionSummaryResponse(
    Integer drinkVersionId, Integer baseDrinkVersionId, Integer versionNumber, String name,
    String branch, String message, String authorUsername, LocalDateTime dateOfCreation
) {}
