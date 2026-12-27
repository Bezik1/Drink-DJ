package com.drinkdj.controller;

import com.drinkdj.dto.request.CreateAlbumRequest;
import com.drinkdj.dto.request.PublicStatusRequest;
import com.drinkdj.dto.request.UpdateAlbumRequest;
import com.drinkdj.dto.response.AlbumResponse;
import com.drinkdj.dto.response.DrinkReferenceResponse;
import com.drinkdj.service.AlbumService;
import jakarta.validation.Valid;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/albums")
@RequiredArgsConstructor
public class AlbumController {

    private final AlbumService albumService;

    @GetMapping
    public List<AlbumResponse> list(@AuthenticationPrincipal Jwt jwt, @RequestParam(required = false) String name) {
        return albumService.list(jwt.getSubject(), name);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public AlbumResponse create(@AuthenticationPrincipal Jwt jwt, @Valid @RequestBody CreateAlbumRequest request) {
        return albumService.create(jwt.getSubject(), request);
    }

    @PatchMapping("/{albumId}")
    public AlbumResponse update(
        @AuthenticationPrincipal Jwt jwt, @PathVariable Integer albumId,
        @Valid @RequestBody UpdateAlbumRequest request
    ) {
        return albumService.update(jwt.getSubject(), albumId, request);
    }

    @PutMapping("/{albumId}/public-status")
    public AlbumResponse changePublicStatus(
        @AuthenticationPrincipal Jwt jwt, @PathVariable Integer albumId,
        @Valid @RequestBody PublicStatusRequest request
    ) {
        return albumService.changePublicStatus(jwt.getSubject(), albumId, request.publicStatus());
    }

    @DeleteMapping("/{albumId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@AuthenticationPrincipal Jwt jwt, @PathVariable Integer albumId) {
        albumService.delete(jwt.getSubject(), albumId);
    }

    @GetMapping("/{albumId}/drinks")
    public List<DrinkReferenceResponse> drinks(@AuthenticationPrincipal Jwt jwt, @PathVariable Integer albumId) {
        return albumService.drinks(jwt.getSubject(), albumId);
    }

    @PutMapping("/{albumId}/drinks/{drinkId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void addDrink(
        @AuthenticationPrincipal Jwt jwt, @PathVariable Integer albumId, @PathVariable Integer drinkId
    ) {
        albumService.addDrink(jwt.getSubject(), albumId, drinkId);
    }

    @DeleteMapping("/{albumId}/drinks/{drinkId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void removeDrink(
        @AuthenticationPrincipal Jwt jwt, @PathVariable Integer albumId, @PathVariable Integer drinkId
    ) {
        albumService.removeDrink(jwt.getSubject(), albumId, drinkId);
    }
}
