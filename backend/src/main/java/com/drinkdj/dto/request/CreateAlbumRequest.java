package com.drinkdj.dto.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.List;

public record CreateAlbumRequest(
    @NotBlank @Size(max = 100) String name,
    @Size(max = 255) String icon,
    @Size(max = 255) String photo,
    List<@NotNull Integer> drinkIds
) {
    public CreateAlbumRequest {
        icon = icon == null || icon.isBlank() ? null : icon;
        photo = photo == null || photo.isBlank() ? null : photo;
    }
}
