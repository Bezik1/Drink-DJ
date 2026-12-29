package com.drinkdj.dto.response;

import java.time.LocalDateTime;

public record PasskeyResponse(String credentialIdentifier, LocalDateTime dateOfCreation) {}
