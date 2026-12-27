package com.drinkdj.service;

import com.drinkdj.dto.request.CreateReviewRequest;
import com.drinkdj.dto.response.ReviewResponse;
import com.drinkdj.entity.DrinkVersion;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.entity.Review;
import com.drinkdj.entity.User;
import com.drinkdj.entity.embeddable.CalculatedFlavourProfile;
import com.drinkdj.entity.embeddable.FlavourProfile;
import com.drinkdj.entity.view.DrinkVersionDetails;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.ReviewMapper;
import com.drinkdj.repository.DrinkVersionRepository;
import com.drinkdj.repository.FlavourPreferencesRepository;
import com.drinkdj.repository.ReviewRepository;
import com.drinkdj.repository.UserRepository;
import com.drinkdj.repository.view.DrinkVersionDetailsRepository;
import java.math.BigDecimal;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class ReviewService {

    private final ReviewRepository reviewRepository;
    private final DrinkVersionRepository drinkVersionRepository;
    private final DrinkVersionDetailsRepository drinkVersionDetailsRepository;
    private final UserRepository userRepository;
    private final FlavourPreferencesRepository flavourPreferencesRepository;
    private final ReviewMapper reviewMapper;

    @Transactional(readOnly = true)
    public List<ReviewResponse> listForVersion(Integer drinkVersionId) {
        requireVersion(drinkVersionId);
        return reviewRepository.findAllForDrinkVersion(drinkVersionId).stream()
                .map(reviewMapper::toResponse).toList();
    }

    @Transactional
    public ReviewResponse create(Integer drinkVersionId, String email, CreateReviewRequest request) {
        User user = userRepository.findById(email).orElseThrow(() -> ApiException.notFound("User", email));
        Review review = reviewRepository.save(new Review(user, requireVersion(drinkVersionId),
                request.numberOfStars(), request.notes(), request.sweetnessPerception(),
                request.sournessPerception(), request.bitternessPerception(), request.strengthPerception()));
        if (request.learnFromReview()) {
            learnFromReview(email, drinkVersionId, request);
        }
        return reviewMapper.toResponse(review);
    }

    private void learnFromReview(String email, Integer drinkVersionId, CreateReviewRequest request) {
        FlavourPreferences preferences = flavourPreferencesRepository.findByUserEmail(email)
                .orElseThrow(() -> ApiException.notFound("Flavour preferences of user", email));
        DrinkVersionDetails tasted = drinkVersionDetailsRepository.findById(drinkVersionId)
                .orElseThrow(() -> ApiException.notFound("Drink version", drinkVersionId));
        BigDecimal tastedStrength = tasted.getStrength() == null ? BigDecimal.ZERO : tasted.getStrength();
        CalculatedFlavourProfile t = tasted.getFlavours();
        FlavourProfile f = preferences.getFlavours();
        preferences.change(
                FlavourLearning.learnStrength(preferences.getStrength(), tastedStrength,
                        request.strengthPerception()),
                new FlavourProfile(
                        FlavourLearning.learnLevel(f.sweetness(), t.sweetness(), request.sweetnessPerception()),
                        FlavourLearning.learnLevel(f.sourness(), t.sourness(), request.sournessPerception()),
                        f.spiciness(),
                        FlavourLearning.learnLevel(f.bitterness(), t.bitterness(), request.bitternessPerception()),
                        f.fruitiness(), f.herbalness(), f.smokiness(), f.fizziness()));
    }

    private DrinkVersion requireVersion(Integer drinkVersionId) {
        return drinkVersionRepository.findById(drinkVersionId)
                .orElseThrow(() -> ApiException.notFound("Drink version", drinkVersionId));
    }
}
