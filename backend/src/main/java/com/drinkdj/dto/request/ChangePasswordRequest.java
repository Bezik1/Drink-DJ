package com.drinkdj.dto.request;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.nio.charset.StandardCharsets;

public record ChangePasswordRequest(
    @NotBlank String currentPassword,
    @NotBlank @Size(min = 8, max = 72) String newPassword,
    @NotBlank String newPasswordRepeated
) {
    @Schema(hidden = true)
    @AssertTrue(message = "the new password must be given twice the same")
    public boolean isRepeatedCorrectly() {
        return newPassword != null && newPassword.equals(newPasswordRepeated);
    }

    @Schema(hidden = true)
    @AssertTrue(message = "the password can have at most 72 bytes")
    public boolean isPasswordWithinLimit() {
        return newPassword == null || newPassword.getBytes(StandardCharsets.UTF_8).length <= 72;
    }
}
