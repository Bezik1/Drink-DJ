package com.drinkdj.controller;

import com.drinkdj.dto.request.EvaluateDrinkRequest;
import com.drinkdj.dto.request.RecommendationRequest;
import com.drinkdj.dto.response.CalculatedValuesResponse;
import com.drinkdj.dto.response.IngredientResponse;
import com.drinkdj.dto.response.RecommendedIngredientResponse;
import com.drinkdj.service.IngredientService;
import jakarta.validation.Valid;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/ingredients")
@RequiredArgsConstructor
public class IngredientController {

    private final IngredientService ingredientService;

    @GetMapping
    public List<IngredientResponse> list() {
        return ingredientService.list();
    }

    @PostMapping("/recommendations")
    public List<RecommendedIngredientResponse> recommend(
        @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody RecommendationRequest request
    ) {
        return ingredientService.recommend(request, jwt.getSubject());
    }

    @PostMapping("/evaluate")
    public CalculatedValuesResponse evaluate(
        @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody EvaluateDrinkRequest request
    ) {
        return ingredientService.evaluate(request, jwt.getSubject());
    }
}
