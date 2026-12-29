package com.drinkdj.service;

import com.drinkdj.dto.request.PasskeyLoginRequest;
import com.drinkdj.dto.request.PasskeyRegistrationRequest;
import com.drinkdj.dto.response.AuthResponse;
import com.drinkdj.dto.response.PasskeyLoginOptionsResponse;
import com.drinkdj.dto.response.PasskeyRegistrationOptionsResponse;
import com.drinkdj.dto.response.PasskeyResponse;
import com.drinkdj.entity.Passkey;
import com.drinkdj.entity.User;
import com.drinkdj.exception.ApiException;
import com.drinkdj.repository.PasskeyRepository;
import com.drinkdj.repository.UserRepository;
import com.drinkdj.security.PasskeyChallenges;
import com.drinkdj.security.PasskeyProperties;
import com.drinkdj.security.PasskeyVerifier;
import com.drinkdj.security.PasskeyVerifier.InvalidPasskeyException;
import com.drinkdj.security.PasskeyVerifier.NewPasskey;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Base64;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class PasskeyService {

    private final PasskeyRepository passkeyRepository;
    private final UserRepository userRepository;
    private final PasskeyChallenges challenges;
    private final PasskeyVerifier verifier;
    private final PasskeyProperties properties;
    private final TokenService tokenService;

    @Transactional(readOnly = true)
    public List<PasskeyResponse> list(String email) {
        return passkeyRepository.findAllByUserEmailOrderByDateOfCreation(email).stream()
                .map(PasskeyService::toResponse).toList();
    }

    @Transactional(readOnly = true)
    public PasskeyRegistrationOptionsResponse registrationOptions(String email) {
        User user = requireUser(email);
        return new PasskeyRegistrationOptionsResponse(properties.relyingPartyId(), challenges.issueForRegistration(email),
                anonymousIdOf(email), user.getUsername(),
                list(email).stream().map(PasskeyResponse::credentialIdentifier).toList());
    }

    @Transactional
    public PasskeyResponse register(String email, PasskeyRegistrationRequest request) {
        User user = requireUser(email);
        NewPasskey passkey;
        try {
            passkey = verifier.verifyRegistration(email, request.clientDataJson(), request.attestationObject());
        } catch (InvalidPasskeyException exception) {
            throw ApiException.invalidRequest(exception.getMessage());
        }
        if (passkeyRepository.existsById(passkey.credentialIdentifier())) {
            throw ApiException.conflict("This passkey is already registered.");
        }
        return toResponse(passkeyRepository.saveAndFlush(
                new Passkey(user, passkey.credentialIdentifier(), passkey.publicKey())));
    }

    @Transactional
    public void delete(String email, String credentialIdentifier) {
        if (passkeyRepository.deleteByCredentialIdentifierAndUserEmail(credentialIdentifier, email) == 0) {
            throw ApiException.notFound("Passkey", credentialIdentifier);
        }
    }

    public PasskeyLoginOptionsResponse loginOptions() {
        return new PasskeyLoginOptionsResponse(properties.relyingPartyId(), challenges.issueForLogin());
    }

    @Transactional(readOnly = true)
    public AuthResponse login(PasskeyLoginRequest request) {
        try {
            Passkey passkey = passkeyRepository.findById(PasskeyVerifier.normalize(request.credentialIdentifier()))
                    .orElseThrow(ApiException::invalidPasskey);
            String email = passkey.getUser().getEmail();
            if (request.userId() != null && !PasskeyVerifier.normalize(request.userId()).equals(anonymousIdOf(email))) {
                throw ApiException.invalidPasskey();
            }
            verifier.verifyLogin(passkey.getCredentialIdentifier(), passkey.getPublicKey(),
                    request.clientDataJson(), request.authenticatorData(), request.signature());
            return tokenService.issue(passkey.getUser());
        } catch (InvalidPasskeyException exception) {
            throw ApiException.invalidPasskey();
        }
    }

    private User requireUser(String email) {
        return userRepository.findById(email).orElseThrow(() -> ApiException.notFound("User", email));
    }

    private static PasskeyResponse toResponse(Passkey passkey) {
        return new PasskeyResponse(passkey.getCredentialIdentifier(), passkey.getDateOfCreation());
    }

    private static String anonymousIdOf(String email) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(email.getBytes(StandardCharsets.UTF_8));
            return Base64.getUrlEncoder().withoutPadding().encodeToString(hash);
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException(exception);
        }
    }
}
