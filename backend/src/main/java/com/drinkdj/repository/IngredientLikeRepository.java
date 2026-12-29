package com.drinkdj.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.drinkdj.entity.IngredientLike;

public interface IngredientLikeRepository extends JpaRepository<IngredientLike, Integer> {

    @Query(value="""
        SELECT l.ingredient.name 
        FROM IngredientLike l
        WHERE l.user.email = :email
        ORDER BY l.ingredient.name
        """)
    List<String> findLikedIngredientNames(@Param("email") String email);

    boolean existsByUserEmailAndIngredientName(String email, String ingredientName);

    long deleteByUserEmailAndIngredientName(String email, String ingredientName);
}
