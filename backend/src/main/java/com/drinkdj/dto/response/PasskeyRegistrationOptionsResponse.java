package com.drinkdj.dto.response;

import java.util.List;

public record PasskeyRegistrationOptionsResponse(
    String relyingPartyId, String challenge, String userId, String username,
    List<String> existingCredentialIdentifiers
) {}
