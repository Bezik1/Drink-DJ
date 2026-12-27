package com.drinkdj.dto.response;

import com.drinkdj.entity.enums.Perception;
import java.time.LocalDateTime;

public record ReviewResponse(
    Integer reviewId, Integer drinkVersionId, String username, Integer numberOfStars,
    Perception sweetnessPerception, Perception sournessPerception, Perception bitternessPerception,
    Perception strengthPerception, String notes, LocalDateTime dateOfCreation
) {}
