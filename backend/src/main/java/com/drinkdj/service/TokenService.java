package com.drinkdj.service;

import com.drinkdj.dto.response.AuthResponse;
import com.drinkdj.entity.User;
import com.drinkdj.security.JwtProperties;
import com.drinkdj.security.TokenOwnerValidator;
import java.time.Instant;
import lombok.RequiredArgsConstructor;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class TokenService {

    private final JwtEncoder jwtEncoder;
    private final JwtProperties properties;

    public AuthResponse issue(User user) {
        Instant now = Instant.now();
        JwtClaimsSet claims = JwtClaimsSet.builder()
                .issuer(JwtProperties.ISSUER)
                .subject(user.getEmail())
                .claim(TokenOwnerValidator.PASSWORD_FINGERPRINT, TokenOwnerValidator.passwordFingerprintOf(user))
                .issuedAt(now)
                .expiresAt(now.plus(properties.lifetime()))
                .build();
        JwsHeader header = JwsHeader.with(MacAlgorithm.HS256).build();
        String token = jwtEncoder.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
        return new AuthResponse(token, "Bearer", properties.lifetime().toSeconds());
    }
}
