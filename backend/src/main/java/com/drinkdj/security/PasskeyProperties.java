package com.drinkdj.security;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import java.util.List;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties(prefix = "app.passkey")
public record PasskeyProperties(
    @NotBlank String relyingPartyId,
    @NotEmpty List<@NotBlank String> origins
) {}
