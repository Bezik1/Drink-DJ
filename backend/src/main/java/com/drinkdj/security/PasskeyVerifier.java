package com.drinkdj.security;

import com.webauthn4j.WebAuthnManager;
import com.webauthn4j.converter.exception.DataConversionException;
import com.webauthn4j.converter.util.ObjectConverter;
import com.webauthn4j.credential.CredentialRecord;
import com.webauthn4j.credential.CredentialRecordImpl;
import com.webauthn4j.data.AuthenticationData;
import com.webauthn4j.data.AuthenticationParameters;
import com.webauthn4j.data.AuthenticationRequest;
import com.webauthn4j.data.PublicKeyCredentialParameters;
import com.webauthn4j.data.PublicKeyCredentialType;
import com.webauthn4j.data.RegistrationData;
import com.webauthn4j.data.RegistrationParameters;
import com.webauthn4j.data.RegistrationRequest;
import com.webauthn4j.data.attestation.authenticator.AAGUID;
import com.webauthn4j.data.attestation.authenticator.AttestedCredentialData;
import com.webauthn4j.data.attestation.authenticator.COSEKey;
import com.webauthn4j.data.attestation.statement.COSEAlgorithmIdentifier;
import com.webauthn4j.data.attestation.statement.NoneAttestationStatement;
import com.webauthn4j.data.client.CollectedClientData;
import com.webauthn4j.data.client.Origin;
import com.webauthn4j.server.ServerProperty;
import com.webauthn4j.verifier.exception.VerificationException;
import java.util.Base64;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;
import org.springframework.stereotype.Component;

@Component
public class PasskeyVerifier {

    private static final List<PublicKeyCredentialParameters> ALGORITHMS = List.of(
            new PublicKeyCredentialParameters(PublicKeyCredentialType.PUBLIC_KEY, COSEAlgorithmIdentifier.ES256));

    private final PasskeyChallenges challenges;
    private final String relyingPartyId;
    private final Set<Origin> origins;
    private final ObjectConverter converter = new ObjectConverter();
    private final WebAuthnManager manager = WebAuthnManager.createNonStrictWebAuthnManager(converter);

    public PasskeyVerifier(PasskeyChallenges challenges, PasskeyProperties properties) {
        this.challenges = challenges;
        this.relyingPartyId = properties.relyingPartyId();
        this.origins = properties.origins().stream().map(Origin::new).collect(Collectors.toSet());
    }

    public record NewPasskey(String credentialIdentifier, String publicKey) {}

    public static class InvalidPasskeyException extends RuntimeException {

        InvalidPasskeyException(Throwable cause) {
            super("The passkey could not be verified.", cause);
        }
    }

    public NewPasskey verifyRegistration(String email, String clientDataJson, String attestationObject) {
        try {
            RegistrationData data = manager.parse(
                    new RegistrationRequest(decode(attestationObject), decode(clientDataJson)));
            manager.verify(data, new RegistrationParameters(
                    consumeChallenge(data.getCollectedClientData(), email), ALGORITHMS, true));
            AttestedCredentialData credential =
                    data.getAttestationObject().getAuthenticatorData().getAttestedCredentialData();
            return new NewPasskey(encode(credential.getCredentialId()),
                    encode(converter.getCborConverter().writeValueAsBytes(credential.getCOSEKey())));
        } catch (DataConversionException | VerificationException | IllegalArgumentException exception) {
            throw new InvalidPasskeyException(exception);
        }
    }

    public void verifyLogin(
        String credentialIdentifier, String publicKey,
        String clientDataJson, String authenticatorData, String signature
    ) {
        try {
            AuthenticationData data = manager.parse(new AuthenticationRequest(decode(credentialIdentifier),
                    decode(authenticatorData), decode(clientDataJson), decode(signature)));
            manager.verify(data, new AuthenticationParameters(
                    consumeChallenge(data.getCollectedClientData(), null),
                    storedCredential(credentialIdentifier, publicKey), null, true));
        } catch (DataConversionException | VerificationException | IllegalArgumentException exception) {
            throw new InvalidPasskeyException(exception);
        }
    }

    public static String normalize(String value) {
        try {
            return encode(decode(value));
        } catch (IllegalArgumentException exception) {
            throw new InvalidPasskeyException(exception);
        }
    }

    private ServerProperty consumeChallenge(CollectedClientData clientData, String email) {
        if (clientData == null || clientData.getChallenge() == null
                || !challenges.consume(encode(clientData.getChallenge().getValue()), email)) {
            throw new IllegalArgumentException("Unknown or expired challenge");
        }
        return new ServerProperty(origins, relyingPartyId, clientData.getChallenge());
    }

    private CredentialRecord storedCredential(String credentialIdentifier, String publicKey) {
        COSEKey key = converter.getCborConverter().readValue(decode(publicKey), COSEKey.class);
        return new CredentialRecordImpl(new NoneAttestationStatement(), null, null, null, 0,
                new AttestedCredentialData(AAGUID.ZERO, decode(credentialIdentifier), key),
                null, null, null, null);
    }

    private static byte[] decode(String value) {
        return Base64.getUrlDecoder().decode(value);
    }

    private static String encode(byte[] value) {
        return Base64.getUrlEncoder().withoutPadding().encodeToString(value);
    }
}
