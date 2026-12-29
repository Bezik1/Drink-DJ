package com.drinkdj.dto.request;

import jakarta.validation.constraints.NotBlank;

public record PasskeyRegistrationRequest(
    @NotBlank String clientDataJson,
    @NotBlank String attestationObject
) {}
