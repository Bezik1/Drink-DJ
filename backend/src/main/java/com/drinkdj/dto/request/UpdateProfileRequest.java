package com.drinkdj.dto.request;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

public record UpdateProfileRequest(
    @Size(max = 100) @Pattern(regexp = ".*\\S.*", message = "must not be blank")
    @Pattern(regexp = "[^@]*", message = "must not contain @")
    @Schema(example = "tester") String username,
    @Size(max = 255) String profileImage
) {}
