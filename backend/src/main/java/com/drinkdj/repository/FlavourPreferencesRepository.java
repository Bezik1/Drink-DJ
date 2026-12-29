package com.drinkdj.repository;

import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;

import com.drinkdj.entity.FlavourPreferences;

public interface FlavourPreferencesRepository extends JpaRepository<FlavourPreferences, Integer> {

    Optional<FlavourPreferences> findByUserEmail(String email);
}
