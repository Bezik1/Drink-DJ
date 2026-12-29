package com.drinkdj.controller;

import com.drinkdj.dto.request.ChangePasswordRequest;
import com.drinkdj.dto.request.FlavourPreferencesRequest;
import com.drinkdj.dto.request.UpdateProfileRequest;
import com.drinkdj.dto.response.AuthResponse;
import com.drinkdj.dto.response.FlavourPreferencesResponse;
import com.drinkdj.dto.response.UserExportResponse;
import com.drinkdj.dto.response.UserResponse;
import com.drinkdj.service.ExportService;
import com.drinkdj.service.FlavourPreferencesService;
import com.drinkdj.service.UserService;
import jakarta.validation.Valid;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/me")
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;
    private final FlavourPreferencesService flavourPreferencesService;
    private final ExportService exportService;

    @GetMapping
    public UserResponse get(@AuthenticationPrincipal Jwt jwt) {
        return userService.get(jwt.getSubject());
    }

    @PatchMapping
    public UserResponse update(@AuthenticationPrincipal Jwt jwt, @Valid @RequestBody UpdateProfileRequest request) {
        return userService.update(jwt.getSubject(), request);
    }

    @PutMapping("/password")
    public AuthResponse changePassword(
        @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody ChangePasswordRequest request
    ) {
        return userService.changePassword(jwt.getSubject(), request);
    }

    @DeleteMapping
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@AuthenticationPrincipal Jwt jwt) {
        userService.delete(jwt.getSubject());
    }

    @GetMapping("/export")
    public ResponseEntity<UserExportResponse> export(@AuthenticationPrincipal Jwt jwt) {
        ContentDisposition file = ContentDisposition.attachment().filename("drink-dj-export.json").build();
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, file.toString())
                .body(exportService.export(jwt.getSubject()));
    }

    @GetMapping("/flavour-preferences")
    public FlavourPreferencesResponse flavourPreferences(@AuthenticationPrincipal Jwt jwt) {
        return flavourPreferencesService.get(jwt.getSubject());
    }

    @PutMapping("/flavour-preferences")
    public FlavourPreferencesResponse changeFlavourPreferences(
        @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody FlavourPreferencesRequest request
    ) {
        return flavourPreferencesService.change(jwt.getSubject(), request);
    }

    @GetMapping("/liked-ingredients")
    public List<String> likedIngredients(@AuthenticationPrincipal Jwt jwt) {
        return flavourPreferencesService.likedIngredients(jwt.getSubject());
    }

    @PutMapping("/liked-ingredients/{ingredientName}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void like(@AuthenticationPrincipal Jwt jwt, @PathVariable String ingredientName) {
        flavourPreferencesService.like(jwt.getSubject(), ingredientName);
    }

    @DeleteMapping("/liked-ingredients/{ingredientName}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void unlike(@AuthenticationPrincipal Jwt jwt, @PathVariable String ingredientName) {
        flavourPreferencesService.unlike(jwt.getSubject(), ingredientName);
    }
}
