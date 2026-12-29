package com.drinkdj.dto.response;

public record AuthResponse(String token, String tokenType, long expiresInSeconds) {}
