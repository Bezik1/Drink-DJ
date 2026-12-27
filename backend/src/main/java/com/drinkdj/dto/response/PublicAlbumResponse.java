package com.drinkdj.dto.response;

import com.drinkdj.entity.enums.AlbumKind;

public record PublicAlbumResponse(
    Integer albumId, String name, String icon, String photo, AlbumKind kind,
    Long numberOfDrinks, String ownerUsername
) {}
