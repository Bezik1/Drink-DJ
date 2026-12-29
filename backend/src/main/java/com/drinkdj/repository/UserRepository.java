package com.drinkdj.repository;

import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.drinkdj.entity.User;

public interface UserRepository extends JpaRepository<User, String> {
    Optional<User> findByUsername(String username);

    boolean existsByUsernameIgnoreCase(String username);

    @Modifying
    @Query(value = "CALL utils.prc_create_user_defaults(:email)", nativeQuery = true)
    void createUserDefaults(@Param("email") String email);
}
