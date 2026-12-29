package com.drinkdj.dto.response;

import com.drinkdj.entity.enums.AlbumKind;
import com.drinkdj.entity.enums.PublicStatus;

public record AlbumResponse(
    Integer albumId, String name, String icon, String photo, AlbumKind kind,
    PublicStatus publicStatus, Long numberOfDrinks
) {}
