package com.drinkdj.service;

import com.drinkdj.dto.request.LoginRequest;
import com.drinkdj.dto.request.RegisterRequest;
import com.drinkdj.dto.response.AuthResponse;
import com.drinkdj.entity.User;
import com.drinkdj.exception.ApiException;
import com.drinkdj.repository.UserRepository;
import java.util.Locale;
import java.util.Optional;
import lombok.RequiredArgsConstructor;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class AuthService {

    private static final String HASH_FOR_UNKNOWN_USER = "$2a$12$" + ".".repeat(53);

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final TokenService tokenService;

    @Transactional
    public AuthResponse register(RegisterRequest request) {
        String email = normalizeEmail(request.email());
        String username = request.username().trim();
        if (userRepository.existsById(email)) {
            throw ApiException.conflict("An account with this email already exists.");
        }
        if (userRepository.existsByUsernameIgnoreCase(username)) {
            throw ApiException.conflict("This username is already taken.");
        }
        User user = userRepository.saveAndFlush(
                new User(username, email, passwordEncoder.encode(request.password())));
        userRepository.createUserDefaults(email);
        return tokenService.issue(user);
    }

    @Transactional(readOnly = true)
    public AuthResponse login(LoginRequest request) {
        String login = request.login().trim();
        Optional<User> user = userRepository.findById(normalizeEmail(login))
                .or(() -> userRepository.findByUsername(login));
        String hash = user.map(User::getPassword).orElse(HASH_FOR_UNKNOWN_USER);
        boolean correct = passwordEncoder.matches(request.password(), hash);
        return user.filter(found -> correct).map(tokenService::issue).orElseThrow(ApiException::invalidLogin);
    }

    private static String normalizeEmail(String email) {
        return email.trim().toLowerCase(Locale.ROOT);
    }
}
