package com.drinkdj.service;

import com.drinkdj.dto.request.FlavourPreferencesRequest;
import com.drinkdj.dto.response.FlavourPreferencesResponse;
import com.drinkdj.entity.FlavourPreferences;
import com.drinkdj.entity.IngredientLike;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.FlavourMapper;
import com.drinkdj.repository.FlavourPreferencesRepository;
import com.drinkdj.repository.IngredientLikeRepository;
import com.drinkdj.repository.IngredientRepository;
import com.drinkdj.repository.UserRepository;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class FlavourPreferencesService {

    private final FlavourPreferencesRepository flavourPreferencesRepository;
    private final IngredientLikeRepository ingredientLikeRepository;
    private final IngredientRepository ingredientRepository;
    private final UserRepository userRepository;
    private final FlavourMapper flavourMapper;

    @Transactional(readOnly = true)
    public FlavourPreferencesResponse get(String email) {
        return flavourMapper.toResponse(requirePreferences(email));
    }

    @Transactional
    public FlavourPreferencesResponse change(String email, FlavourPreferencesRequest request) {
        FlavourPreferences preferences = requirePreferences(email);
        preferences.change(request.strength(), flavourMapper.toProfile(request));
        return flavourMapper.toResponse(preferences);
    }

    @Transactional(readOnly = true)
    public List<String> likedIngredients(String email) {
        return ingredientLikeRepository.findLikedIngredientNames(email);
    }

    @Transactional
    public void like(String email, String ingredientName) {
        if (!ingredientRepository.existsById(ingredientName)) {
            throw ApiException.notFound("Ingredient", ingredientName);
        }
        if (!ingredientLikeRepository.existsByUserEmailAndIngredientName(email, ingredientName)) {
            ingredientLikeRepository.save(new IngredientLike(
                    userRepository.getReferenceById(email),
                    ingredientRepository.getReferenceById(ingredientName)));
        }
    }

    @Transactional
    public void unlike(String email, String ingredientName) {
        ingredientLikeRepository.deleteByUserEmailAndIngredientName(email, ingredientName);
    }

    private FlavourPreferences requirePreferences(String email) {
        return flavourPreferencesRepository.findByUserEmail(email)
                .orElseThrow(() -> ApiException.notFound("Flavour preferences of user", email));
    }
}
