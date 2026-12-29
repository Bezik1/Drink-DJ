package com.drinkdj.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.drinkdj.entity.Drink;
import com.drinkdj.repository.projection.DrinkReferenceRow;
import com.drinkdj.repository.projection.DrinkSearchRow;
import com.drinkdj.repository.projection.SuggestedDrinkRow;

public interface DrinkRepository extends JpaRepository<Drink, Integer> {

    String SEARCH_SOURCE = """
            FROM utils.search_drinks(
                given_text                 => CAST(:text AS varchar),
                given_base_spirits         => CAST(:baseSpirits AS varchar[]),
                given_is_mocktail          => CAST(:mocktail AS boolean),
                given_included_ingredients => CAST(:includedIngredients AS varchar[]),
                given_excluded_ingredients => CAST(:excludedIngredients AS varchar[]),
                given_sort                 => CAST(:sort AS varchar)
            ) WITH ORDINALITY AS found(drink_id, name, base_spirit, popularity, average_rating, position)
            """;

    @Query(nativeQuery = true, value = """
            SELECT found.drink_id       AS "drinkId",
                   found.name           AS "name",
                   found.base_spirit    AS "baseSpirit",
                   found.popularity     AS "popularity",
                   found.average_rating AS "averageRating"
            """ + SEARCH_SOURCE + """
            ORDER BY found.position
            LIMIT :limit OFFSET :offset
            """)
    List<DrinkSearchRow> search(
            @Param("text") String text,
            @Param("baseSpirits") String[] baseSpirits,
            @Param("mocktail") Boolean mocktail,
            @Param("includedIngredients") String[] includedIngredients,
            @Param("excludedIngredients") String[] excludedIngredients,
            @Param("sort") String sort,
            @Param("limit") int limit,
            @Param("offset") long offset);

    @Query(nativeQuery = true, value = "SELECT count(*) " + SEARCH_SOURCE)
    long countSearchResults(
            @Param("text") String text,
            @Param("baseSpirits") String[] baseSpirits,
            @Param("mocktail") Boolean mocktail,
            @Param("includedIngredients") String[] includedIngredients,
            @Param("excludedIngredients") String[] excludedIngredients,
            @Param("sort") String sort);

    @Query(nativeQuery = true, value = """
            SELECT found.drink_id AS "drinkId",
                   found.name     AS "name"
            FROM utils.match_drinks(CAST(:ingredientNames AS varchar[])) AS found
            """)
    List<DrinkReferenceRow> matchDrinks(@Param("ingredientNames") String[] ingredientNames);

    @Query(nativeQuery = true, value = """
            SELECT d.drink_id AS "drinkId",
                   d.name     AS "name",
                   utils.calculate_estimated_match(
                       utils.get_latest_drink_version_id(d.drink_id), CAST(:email AS varchar)
                   )          AS "estimatedMatch"
            FROM drink d
            ORDER BY 3 DESC NULLS LAST, d.drink_id
            LIMIT :limit
            """)
    List<SuggestedDrinkRow> findSuggestedFor(@Param("email") String email, @Param("limit") int limit);

    @Query(nativeQuery = true, value = """
            SELECT d.* FROM drink d
            JOIN public_album_entry entry ON entry.drink_id = d.drink_id
            WHERE entry.album_id = :albumId
            ORDER BY entry.date_of_adding
            """)
    List<Drink> findAllInPublicAlbum(@Param("albumId") Integer albumId);
}