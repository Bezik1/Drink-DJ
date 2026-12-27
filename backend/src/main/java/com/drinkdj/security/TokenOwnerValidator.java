package com.drinkdj.security;

import com.drinkdj.entity.User;
import com.drinkdj.repository.UserRepository;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Base64;
import java.util.Optional;
import lombok.RequiredArgsConstructor;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2ErrorCodes;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;

@Component
@RequiredArgsConstructor
public class TokenOwnerValidator implements OAuth2TokenValidator<Jwt> {

    public static final String PASSWORD_FINGERPRINT = "password_fingerprint";
    private static final OAuth2Error OUTDATED_TOKEN = new OAuth2Error(
            OAuth2ErrorCodes.INVALID_TOKEN, "The token is no longer valid, log in again.", null);

    private final UserRepository userRepository;

    @Override
    public OAuth2TokenValidatorResult validate(Jwt jwt) {
        boolean current = Optional.ofNullable(jwt.getSubject())
                .flatMap(userRepository::findById)
                .filter(user -> passwordFingerprintOf(user).equals(jwt.getClaimAsString(PASSWORD_FINGERPRINT)))
                .isPresent();
        return current ? OAuth2TokenValidatorResult.success() : OAuth2TokenValidatorResult.failure(OUTDATED_TOKEN);
    }

    public static String passwordFingerprintOf(User user) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256")
                    .digest(user.getPassword().getBytes(StandardCharsets.UTF_8));
            return Base64.getUrlEncoder().withoutPadding().encodeToString(hash);
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException(exception);
        }
    }
}
