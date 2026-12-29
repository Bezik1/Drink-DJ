package com.drinkdj.service;

import com.drinkdj.dto.response.UserExportResponse;
import com.drinkdj.dto.response.UserExportResponse.ExportedDrinkVersion;
import com.drinkdj.entity.User;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.ReviewMapper;
import com.drinkdj.repository.DrinkVersionRepository;
import com.drinkdj.repository.ReviewRepository;
import com.drinkdj.repository.UserRepository;
import java.time.LocalDateTime;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class ExportService {

    private final UserRepository userRepository;
    private final DrinkVersionRepository drinkVersionRepository;
    private final ReviewRepository reviewRepository;
    private final DrinkVersionService drinkVersionService;
    private final FlavourPreferencesService flavourPreferencesService;
    private final ReviewMapper reviewMapper;

    @Transactional(readOnly = true)
    public UserExportResponse export(String email) {
        User user = userRepository.findById(email).orElseThrow(() -> ApiException.notFound("User", email));
        return new UserExportResponse(
                user.getUsername(),
                LocalDateTime.now(),
                flavourPreferencesService.get(email),
                drinkVersionRepository.findAllByAuthorEmailOrderByDrinkVersionId(email).stream()
                        .map(version -> new ExportedDrinkVersion(version.getDrink().getName(),
                                drinkVersionService.get(version.getDrinkVersionId(), email)))
                        .toList(),
                reviewRepository.findAllByUserEmailOrderByReviewId(email).stream()
                        .map(reviewMapper::toResponse)
                        .toList());
    }
}
