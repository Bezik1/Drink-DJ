package com.drinkdj.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import com.drinkdj.entity.Ingredient;
import com.drinkdj.repository.projection.IngredientPairRow;

public interface IngredientRepository extends JpaRepository<Ingredient, String> {

    @Query(nativeQuery = true, value = """
            SELECT first_ingredient_name  AS "firstIngredientName",
                   second_ingredient_name AS "secondIngredientName",
                   compatibility          AS "compatibility"
            FROM ingredient_pair
            """)
    List<IngredientPairRow> findAllPairs();
}