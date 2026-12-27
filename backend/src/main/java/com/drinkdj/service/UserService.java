package com.drinkdj.service;

import com.drinkdj.dto.request.ChangePasswordRequest;
import com.drinkdj.dto.request.UpdateProfileRequest;
import com.drinkdj.dto.response.AuthResponse;
import com.drinkdj.dto.response.UserResponse;
import com.drinkdj.entity.User;
import com.drinkdj.exception.ApiException;
import com.drinkdj.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class UserService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final TokenService tokenService;

    @Transactional(readOnly = true)
    public UserResponse get(String email) {
        return toResponse(requireUser(email));
    }

    @Transactional
    public UserResponse update(String email, UpdateProfileRequest request) {
        User user = requireUser(email);
        if (request.username() != null) {
            String username = request.username().trim();
            if (!username.equalsIgnoreCase(user.getUsername())
                    && userRepository.existsByUsernameIgnoreCase(username)) {
                throw ApiException.conflict("This username is already taken.");
            }
            user.changeUsername(username);
        }
        if (request.profileImage() != null) {
            user.changeProfileImage(request.profileImage().isBlank() ? null : request.profileImage());
        }
        return toResponse(user);
    }

    @Transactional
    public AuthResponse changePassword(String email, ChangePasswordRequest request) {
        User user = requireUser(email);
        if (!passwordEncoder.matches(request.currentPassword(), user.getPassword())) {
            throw ApiException.invalidRequest("The current password is incorrect.");
        }
        user.changePassword(passwordEncoder.encode(request.newPassword()));
        return tokenService.issue(user);
    }

    @Transactional
    public void delete(String email) {
        userRepository.delete(requireUser(email));
    }

    private User requireUser(String email) {
        return userRepository.findById(email).orElseThrow(() -> ApiException.notFound("User", email));
    }

    private static UserResponse toResponse(User user) {
        return new UserResponse(user.getEmail(), user.getUsername(), user.getProfileImage(),
                user.getDayOfAccountCreation());
    }
}
