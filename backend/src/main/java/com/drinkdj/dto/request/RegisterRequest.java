package com.drinkdj.dto.request;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.nio.charset.StandardCharsets;

public record RegisterRequest(
    @NotBlank @Size(max = 100)
    @Email(regexp = "[^@\\s]+@[^@\\s]+\\.[^@\\s]+")
    @Schema(example = "tester@example.com") String email,
    @NotBlank @Size(max = 100)
    @Pattern(regexp = "[^@]*", message = "must not contain @")
    @Schema(example = "tester") String username,
    @NotBlank @Size(min = 8, max = 72) String password
) {
    @Schema(hidden = true)
    @AssertTrue(message = "the password can have at most 72 bytes")
    public boolean isPasswordWithinLimit() {
        return password == null || password.getBytes(StandardCharsets.UTF_8).length <= 72;
    }
}
