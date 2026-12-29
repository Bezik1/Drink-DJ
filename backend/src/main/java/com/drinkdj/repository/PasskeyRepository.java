package com.drinkdj.repository;

import com.drinkdj.entity.Passkey;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface PasskeyRepository extends JpaRepository<Passkey, String> {

    List<Passkey> findAllByUserEmailOrderByDateOfCreation(String email);

    long deleteByCredentialIdentifierAndUserEmail(String credentialIdentifier, String email);
}
