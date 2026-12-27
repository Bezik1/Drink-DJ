package com.drinkdj.mapper;

import com.drinkdj.dto.response.DrinkReferenceResponse;
import com.drinkdj.dto.response.DrinkResponse;
import com.drinkdj.dto.response.DrinkSummaryResponse;
import com.drinkdj.dto.response.DrinkVersionResponse;
import com.drinkdj.dto.response.DrinkVersionSummaryResponse;
import com.drinkdj.dto.response.IngredientAmountResponse;
import com.drinkdj.dto.response.SuggestedDrinkResponse;
import com.drinkdj.entity.Drink;
import com.drinkdj.entity.DrinkVersion;
import com.drinkdj.entity.VersionIngredient;
import com.drinkdj.entity.view.DrinkDetails;
import com.drinkdj.entity.view.DrinkVersionDetails;
import com.drinkdj.repository.projection.DrinkReferenceRow;
import com.drinkdj.repository.projection.DrinkSearchRow;
import com.drinkdj.repository.projection.SuggestedDrinkRow;
import java.math.BigDecimal;
import java.util.Comparator;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

@Component
@RequiredArgsConstructor
public class DrinkMapper {

    private final FlavourMapper flavourMapper;

    public DrinkSummaryResponse toSummary(DrinkSearchRow row) {
        return new DrinkSummaryResponse(row.getDrinkId(), row.getName(), row.getBaseSpirit(),
                row.getPopularity(), row.getAverageRating());
    }

    public DrinkReferenceResponse toReference(DrinkReferenceRow row) {
        return new DrinkReferenceResponse(row.getDrinkId(), row.getName());
    }

    public DrinkReferenceResponse toReference(Drink drink) {
        return new DrinkReferenceResponse(drink.getDrinkId(), drink.getName());
    }

    public SuggestedDrinkResponse toSuggested(SuggestedDrinkRow row) {
        return new SuggestedDrinkResponse(row.getDrinkId(), row.getName(), row.getEstimatedMatch());
    }

    public DrinkResponse toResponse(
        Drink drink, DrinkDetails details, int numberOfVersions, DrinkVersionResponse latestVersion
    ) {
        return new DrinkResponse(drink.getDrinkId(), drink.getName(), drink.getDescription(), drink.getPhoto(),
                details.getBaseSpirit(), details.getPopularity(), details.getAverageRating(),
                numberOfVersions, latestVersion);
    }

    public DrinkVersionSummaryResponse toVersionSummary(DrinkVersion version) {
        return new DrinkVersionSummaryResponse(version.getDrinkVersionId(), baseIdOf(version),
                version.getVersionNumber(), version.getName(), version.getBranch(), version.getMessage(),
                authorOf(version), version.getDateOfCreation());
    }

    public DrinkVersionResponse toVersionResponse(
        DrinkVersion version, DrinkVersionDetails details, BigDecimal estimatedMatch
    ) {
        return new DrinkVersionResponse(version.getDrinkVersionId(), version.getDrink().getDrinkId(),
                baseIdOf(version), version.getVersionNumber(), version.getName(), version.getBranch(),
                version.getMessage(), authorOf(version), version.getDateOfCreation(),
                version.getIngredients().stream()
                        .sorted(Comparator.comparing(VersionIngredient::getAmount).reversed()
                                .thenComparing(item -> item.getIngredient().getName()))
                        .map(item -> new IngredientAmountResponse(item.getIngredient().getName(), item.getAmount()))
                        .toList(),
                flavourMapper.toResponse(version.getWantedFlavour()),
                flavourMapper.toCalculated(details), estimatedMatch);
    }

    private static Integer baseIdOf(DrinkVersion version) {
        return version.getBaseDrinkVersion() == null ? null : version.getBaseDrinkVersion().getDrinkVersionId();
    }

    private static String authorOf(DrinkVersion version) {
        return version.getAuthor() == null ? null : version.getAuthor().getUsername();
    }
}
