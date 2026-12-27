package com.drinkdj.controller;

import com.drinkdj.dto.response.DrinkReferenceResponse;
import com.drinkdj.dto.response.PublicAlbumResponse;
import com.drinkdj.service.AlbumService;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/public-albums")
@RequiredArgsConstructor
public class PublicAlbumController {

    private final AlbumService albumService;

    @GetMapping
    public List<PublicAlbumResponse> list(@RequestParam(required = false) String name) {
        return albumService.listPublic(name);
    }

    @GetMapping("/{albumId}/drinks")
    public List<DrinkReferenceResponse> drinks(@PathVariable Integer albumId) {
        return albumService.publicDrinks(albumId);
    }
}
