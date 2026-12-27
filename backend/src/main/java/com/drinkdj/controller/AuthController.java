package com.drinkdj.controller;

import com.drinkdj.dto.request.LoginRequest;
import com.drinkdj.dto.request.PasskeyLoginRequest;
import com.drinkdj.dto.request.RegisterRequest;
import com.drinkdj.dto.response.AuthResponse;
import com.drinkdj.dto.response.PasskeyLoginOptionsResponse;
import com.drinkdj.service.AuthService;
import com.drinkdj.service.PasskeyService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;
    private final PasskeyService passkeyService;

    @PostMapping("/register")
    @ResponseStatus(HttpStatus.CREATED)
    public AuthResponse register(@Valid @RequestBody RegisterRequest request) {
        return authService.register(request);
    }

    @PostMapping("/login")
    public AuthResponse login(@Valid @RequestBody LoginRequest request) {
        return authService.login(request);
    }

    @PostMapping("/passkey/options")
    public PasskeyLoginOptionsResponse passkeyOptions() {
        return passkeyService.loginOptions();
    }

    @PostMapping("/passkey/login")
    public AuthResponse loginWithPasskey(@Valid @RequestBody PasskeyLoginRequest request) {
        return passkeyService.login(request);
    }
}
