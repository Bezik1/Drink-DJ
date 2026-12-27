package com.drinkdj.dto.request;

import com.drinkdj.entity.enums.Perception;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

public record CreateReviewRequest(
    @NotNull @AssertTrue(message = "confirm that you tasted the drink") Boolean tasted,
    @NotNull @Min(1) @Max(5) Integer numberOfStars,
    Perception sweetnessPerception,
    Perception sournessPerception,
    Perception bitternessPerception,
    Perception strengthPerception,
    @Size(max = 1000) String notes,
    Boolean learnFromReview
) {
    public CreateReviewRequest {
        sweetnessPerception = orNotRated(sweetnessPerception);
        sournessPerception = orNotRated(sournessPerception);
        bitternessPerception = orNotRated(bitternessPerception);
        strengthPerception = orNotRated(strengthPerception);
        learnFromReview = Boolean.TRUE.equals(learnFromReview);
    }

    private static Perception orNotRated(Perception perception) {
        return perception == null ? Perception.NOT_RATED : perception;
    }
}
