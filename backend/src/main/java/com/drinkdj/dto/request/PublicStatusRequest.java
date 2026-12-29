package com.drinkdj.dto.request;

import com.drinkdj.entity.enums.PublicStatus;
import jakarta.validation.constraints.NotNull;

public record PublicStatusRequest(@NotNull PublicStatus publicStatus) {}
