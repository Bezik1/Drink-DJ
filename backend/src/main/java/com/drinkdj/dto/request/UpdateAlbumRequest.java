package com.drinkdj.dto.request;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

public record UpdateAlbumRequest(
    @Size(max = 100) @Pattern(regexp = ".*\\S.*", message = "must not be blank")
    @Schema(example = "Weekend") String name,
    @Size(max = 255) String icon,
    @Size(max = 255) String photo
) {}
