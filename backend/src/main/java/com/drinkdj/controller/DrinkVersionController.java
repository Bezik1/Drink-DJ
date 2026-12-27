package com.drinkdj.controller;

import com.drinkdj.dto.request.CreateReviewRequest;
import com.drinkdj.dto.request.FlavourPreferencesRequest;
import com.drinkdj.dto.response.DrinkVersionResponse;
import com.drinkdj.dto.response.IngredientSuggestionResponse;
import com.drinkdj.dto.response.RecommendedIngredientResponse;
import com.drinkdj.dto.response.ReviewResponse;
import com.drinkdj.service.DrinkVersionService;
import com.drinkdj.service.IngredientService;
import com.drinkdj.service.ReviewService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/drink-versions/{drinkVersionId}")
@RequiredArgsConstructor
public class DrinkVersionController {

    private final DrinkVersionService drinkVersionService;
    private final IngredientService ingredientService;
    private final ReviewService reviewService;

    @GetMapping
    public DrinkVersionResponse get(@PathVariable Integer drinkVersionId, @AuthenticationPrincipal Jwt jwt) {
        return drinkVersionService.get(drinkVersionId, jwt == null ? null : jwt.getSubject());
    }

    @PutMapping("/wanted-flavour")
    public DrinkVersionResponse changeWantedFlavour(
        @PathVariable Integer drinkVersionId,
        @AuthenticationPrincipal Jwt jwt,
        @Valid @RequestBody FlavourPreferencesRequest request
    ) {
        return drinkVersionService.changeWantedFlavour(drinkVersionId, jwt.getSubject(), request);
    }

    @GetMapping("/suggested-ingredients")
    public List<IngredientSuggestionResponse> suggestIngredients(
        @PathVariable Integer drinkVersionId,
        @AuthenticationPrincipal Jwt jwt,
        @RequestParam(defaultValue = "30") @Min(1) @Max(1000) int amount,
        @RequestParam(defaultValue = "10") @Min(1) @Max(500) int limit
    ) {
        return ingredientService.suggest(drinkVersionId, jwt.getSubject(), amount, limit);
    }

    @GetMapping("/recommended-ingredients")
    public List<RecommendedIngredientResponse> recommendIngredients(
        @PathVariable Integer drinkVersionId,
        @AuthenticationPrincipal Jwt jwt,
        @RequestParam(defaultValue = "10") @Min(1) @Max(500) int limit
    ) {
        return ingredientService.recommend(drinkVersionId, jwt.getSubject(), limit);
    }

    @GetMapping("/reviews")
    public List<ReviewResponse> reviews(@PathVariable Integer drinkVersionId) {
        return reviewService.listForVersion(drinkVersionId);
    }

    @PostMapping("/reviews")
    @ResponseStatus(HttpStatus.CREATED)
    public ReviewResponse createReview(
        @PathVariable Integer drinkVersionId,
        @AuthenticationPrincipal Jwt jwt,
        @Valid @RequestBody CreateReviewRequest request
    ) {
        return reviewService.create(drinkVersionId, jwt.getSubject(), request);
    }
}
