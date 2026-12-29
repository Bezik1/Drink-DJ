package com.drinkdj.mapper;

import com.drinkdj.dto.response.ReviewResponse;
import com.drinkdj.entity.Review;
import org.springframework.stereotype.Component;

@Component
public class ReviewMapper {

    public ReviewResponse toResponse(Review review) {
        return new ReviewResponse(review.getReviewId(), review.getDrinkVersion().getDrinkVersionId(),
                review.getUser().getUsername(), review.getNumberOfStars(), review.getSweetnessPerception(),
                review.getSournessPerception(), review.getBitternessPerception(), review.getStrengthPerception(),
                review.getNotes(), review.getDateOfCreation());
    }
}
