package com.drinkdj.controller;

import com.drinkdj.dto.request.PasskeyRegistrationRequest;
import com.drinkdj.dto.response.PasskeyRegistrationOptionsResponse;
import com.drinkdj.dto.response.PasskeyResponse;
import com.drinkdj.service.PasskeyService;
import jakarta.validation.Valid;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/me/passkeys")
@RequiredArgsConstructor
public class PasskeyController {

    private final PasskeyService passkeyService;

    @GetMapping
    public List<PasskeyResponse> list(@AuthenticationPrincipal Jwt jwt) {
        return passkeyService.list(jwt.getSubject());
    }

    @PostMapping("/options")
    public PasskeyRegistrationOptionsResponse options(@AuthenticationPrincipal Jwt jwt) {
        return passkeyService.registrationOptions(jwt.getSubject());
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public PasskeyResponse register(
        @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody PasskeyRegistrationRequest request
    ) {
        return passkeyService.register(jwt.getSubject(), request);
    }

    @DeleteMapping("/{credentialIdentifier}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@AuthenticationPrincipal Jwt jwt, @PathVariable String credentialIdentifier) {
        passkeyService.delete(jwt.getSubject(), credentialIdentifier);
    }
}
