package com.drinkdj.controller;

import com.drinkdj.dto.request.CreateDrinkRequest;
import com.drinkdj.dto.request.CreateDrinkVersionRequest;
import com.drinkdj.dto.request.DrinkSearchCriteria;
import com.drinkdj.dto.response.CountResponse;
import com.drinkdj.dto.response.DrinkReferenceResponse;
import com.drinkdj.dto.response.DrinkResponse;
import com.drinkdj.dto.response.DrinkSummaryResponse;
import com.drinkdj.dto.response.DrinkVersionResponse;
import com.drinkdj.dto.response.DrinkVersionSummaryResponse;
import com.drinkdj.dto.response.PageResponse;
import com.drinkdj.dto.response.SuggestedDrinkResponse;
import com.drinkdj.service.DrinkService;
import com.drinkdj.service.DrinkVersionService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotEmpty;
import java.net.URI;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springdoc.core.annotations.ParameterObject;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/drinks")
@RequiredArgsConstructor
public class DrinkController {

    private final DrinkService drinkService;
    private final DrinkVersionService drinkVersionService;

    @GetMapping
    public PageResponse<DrinkSummaryResponse> search(
        @Valid @ParameterObject DrinkSearchCriteria criteria,
        @RequestParam(defaultValue = "0") @Min(0) int page,
        @RequestParam(defaultValue = "20") @Min(1) @Max(100) int size
    ) {
        return drinkService.search(criteria, page, size);
    }

    @GetMapping("/count")
    public CountResponse count(@Valid @ParameterObject DrinkSearchCriteria criteria) {
        return drinkService.count(criteria);
    }

    @GetMapping("/popular")
    public List<DrinkSummaryResponse> popular(@RequestParam(defaultValue = "10") @Min(1) @Max(50) int limit) {
        return drinkService.popular(limit);
    }

    @GetMapping("/suggested")
    public List<SuggestedDrinkResponse> suggested(
        @AuthenticationPrincipal Jwt jwt, @RequestParam(defaultValue = "10") @Min(1) @Max(50) int limit
    ) {
        return drinkService.suggested(jwt.getSubject(), limit);
    }

    @GetMapping("/match")
    public List<DrinkReferenceResponse> match(@RequestParam @NotEmpty List<String> ingredients) {
        return drinkService.match(ingredients);
    }

    @GetMapping("/{drinkId}")
    public DrinkResponse get(@PathVariable Integer drinkId, @AuthenticationPrincipal Jwt jwt) {
        return drinkService.get(drinkId, jwt == null ? null : jwt.getSubject());
    }

    @GetMapping("/{drinkId}/versions")
    public List<DrinkVersionSummaryResponse> history(@PathVariable Integer drinkId) {
        return drinkService.history(drinkId);
    }

    @PostMapping
    public ResponseEntity<DrinkResponse> create(
        @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody CreateDrinkRequest request
    ) {
        DrinkResponse created = drinkService.create(jwt.getSubject(), request);
        return ResponseEntity.created(URI.create("/api/drinks/" + created.drinkId())).body(created);
    }

    @PostMapping("/{drinkId}/versions")
    public ResponseEntity<DrinkVersionResponse> createVersion(
        @PathVariable Integer drinkId,
        @AuthenticationPrincipal Jwt jwt,
        @Valid @RequestBody CreateDrinkVersionRequest request
    ) {
        DrinkVersionResponse created = drinkVersionService.create(drinkId, jwt.getSubject(), request);
        return ResponseEntity.created(URI.create("/api/drink-versions/" + created.drinkVersionId())).body(created);
    }
}
