package com.drinkdj.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.drinkdj.entity.DrinkVersion;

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
    
    @Query(value = "SELECT utils.get_latest_drink_version_id(d.drink_id) FROM drink d", nativeQuery = true)
    List<Integer> findAllLatestVersionIds();

    @Query("""
            SELECT DISTINCT v FROM DrinkVersion v
            JOIN FETCH v.drink
            LEFT JOIN FETCH v.ingredients vi
            LEFT JOIN FETCH vi.ingredient
            WHERE v.drinkVersionId IN :ids
            """)
    List<DrinkVersion> findAllWithIngredientsByIds(@Param("ids") List<Integer> ids);
}