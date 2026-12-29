package com.drinkdj.dto.request;

import jakarta.validation.constraints.NotBlank;

public record PasskeyLoginRequest(
    @NotBlank String credentialIdentifier,
    @NotBlank String clientDataJson,
    @NotBlank String authenticatorData,
    @NotBlank String signature,
    String userId
) {}
