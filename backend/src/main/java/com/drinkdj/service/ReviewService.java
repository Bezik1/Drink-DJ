package com.drinkdj.service;

import com.drinkdj.dto.request.CreateReviewRequest;
import com.drinkdj.dto.response.ReviewResponse;
import com.drinkdj.entity.DrinkVersion;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.entity.Review;
import com.drinkdj.entity.User;
import com.drinkdj.entity.embeddable.CalculatedFlavourProfile;
import com.drinkdj.entity.embeddable.FlavourProfile;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.ReviewMapper;
import com.drinkdj.repository.DrinkVersionRepository;
import com.drinkdj.repository.FlavourPreferencesRepository;
import com.drinkdj.repository.ReviewRepository;
import com.drinkdj.repository.UserRepository;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import com.drinkdj.dto.response.CalculatedValuesResponse;
import com.drinkdj.mapper.FlavourMapper;
import com.drinkdj.optimiser.PreferenceProfile;
import java.util.LinkedHashMap;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class ReviewService {

    private final ReviewRepository reviewRepository;
    private final DrinkVersionRepository drinkVersionRepository;
    private final OptimiserService optimiserService;
    private final FlavourMapper flavourMapper;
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
        DrinkVersion version = requireVersion(drinkVersionId);
        Review review = reviewRepository.save(new Review(user, version,
                request.numberOfStars(), request.notes(), request.sweetnessPerception(),
                request.sournessPerception(), request.bitternessPerception(), request.strengthPerception()));
        if (request.learnFromReview()) {
            learnFromReview(email, version, request);
        }
        return reviewMapper.toResponse(review);
    }

    private void learnFromReview(String email, DrinkVersion version, CreateReviewRequest request) {
        FlavourPreferences preferences = flavourPreferencesRepository.findByUserEmail(email)
                .orElseThrow(() -> ApiException.notFound("Flavour preferences of user", email));
        Map<String, Integer> amounts = new LinkedHashMap<>();
        version.getIngredients()
                .forEach(item -> amounts.put(item.getIngredient().getName(), item.getAmount()));
        PreferenceProfile userProfile = flavourMapper.toOptimiser(
                preferences.getStrength(), preferences.getFlavours());
        CalculatedValuesResponse tasted = flavourMapper.toCalculated(
                optimiserService.evaluate(amounts, userProfile));
        CalculatedFlavourProfile t = tasted.flavours();
        FlavourProfile f = preferences.getFlavours();
        preferences.change(
                FlavourLearning.learnStrength(preferences.getStrength(), tasted.strength(),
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
