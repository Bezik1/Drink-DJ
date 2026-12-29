package com.drinkdj.dto.response;

import java.time.LocalDateTime;

public record UserResponse(
    String email, String username, String profileImage, LocalDateTime dateOfAccountCreation
) {}
