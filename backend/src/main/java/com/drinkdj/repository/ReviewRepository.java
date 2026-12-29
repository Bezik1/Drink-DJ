package com.drinkdj.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.drinkdj.entity.Review;

public interface ReviewRepository extends JpaRepository<Review, Integer> {

    @Query("""
            SELECT r from Review r JOIN FETCH r.user
            WHERE r.drinkVersion.drinkVersionId = :drinkVersionId ORDER BY r.dateOfCreation DESC
            """)
    List<Review> findAllForDrinkVersion(@Param("drinkVersionId") Integer drinkVersionId);

    List<Review> findAllByUserEmailOrderByReviewId(String email);
}