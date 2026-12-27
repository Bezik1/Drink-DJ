package com.drinkdj.repository;

import java.math.BigDecimal;
import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.drinkdj.entity.DrinkVersion;
import com.drinkdj.repository.projection.IngredientSuggestionRow;

public interface DrinkVersionRepository extends JpaRepository<DrinkVersion, Integer> {

    @Query("""
            SELECT v from DrinkVersion v LEFT JOIN FETCH v.author
            WHERE v.drink.drinkId = :drinkId ORDER BY v.versionNumber
            """)
    List<DrinkVersion> findHistory(@Param("drinkId") Integer drinkId);

    List<DrinkVersion> findAllByAuthorEmailOrderByDrinkVersionId(String email);

    @Query(value = "SELECT utils.get_highest_version_number(:drinkId)", nativeQuery = true)
    Integer getHighestVersionNumber(@Param("drinkId") Integer drinkId);

    @Query(value = "SELECT utils.get_latest_drink_version_id(:drinkId)", nativeQuery = true)
    Integer getLatestDrinkVersionId(@Param("drinkId") Integer drinkId);

    @Query(value = "SELECT utils.count_drink_versions(:drinkId)", nativeQuery = true)
    Integer countDrinkVersions(@Param("drinkId") Integer drinkId);

    @Query(value = "SELECT utils.calculate_estimated_match(:drinkVersionId, CAST(:email AS varchar))", nativeQuery = true)
    BigDecimal calculateEstimatedMatch(
            @Param("drinkVersionId") Integer drinkVersionId,
            @Param("email") String email);

    @Query(nativeQuery = true, value = """
            SELECT suggestion.ingredient_name AS "ingredientName",
                   suggestion.score           AS "score"
            FROM utils.suggest_ingredients(:drinkVersionId, CAST(:email AS varchar), :amount) AS suggestion
            LIMIT :limit
            """)
    List<IngredientSuggestionRow> suggestIngredients(
            @Param("drinkVersionId") Integer drinkVersionId,
            @Param("email") String email,
            @Param("amount") int amount,
            @Param("limit") int limit);
}