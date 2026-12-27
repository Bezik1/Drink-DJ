package com.drinkdj;

import com.webauthn4j.converter.util.ObjectConverter;
import com.webauthn4j.data.attestation.authenticator.EC2COSEKey;
import com.webauthn4j.data.attestation.statement.COSEAlgorithmIdentifier;
import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.Signature;
import java.security.interfaces.ECPublicKey;
import java.security.spec.ECGenParameterSpec;
import java.util.Base64;
import java.util.Map;

class SoftwarePasskey {

    static final int CONFIRMED_BY_FACE_ID = 0x1D;
    static final int NOT_CONFIRMED = 0x19;
    private static final int HAS_CREDENTIAL = 0x40;

    private final byte[] credentialId = new byte[20];
    private final KeyPair keys;
    private final String origin;

    SoftwarePasskey(String origin) throws Exception {
        this.origin = origin;
        new SecureRandom().nextBytes(credentialId);
        KeyPairGenerator generator = KeyPairGenerator.getInstance("EC");
        generator.initialize(new ECGenParameterSpec("secp256r1"));
        keys = generator.generateKeyPair();
    }

    String credentialIdentifier() {
        return encode(credentialId);
    }

    String register(String challenge) throws Exception {
        byte[] publicKey = new ObjectConverter().getCborConverter().writeValueAsBytes(
                EC2COSEKey.create((ECPublicKey) keys.getPublic(), COSEAlgorithmIdentifier.ES256));
        ByteArrayOutputStream data = new ByteArrayOutputStream();
        data.write(authenticatorData(CONFIRMED_BY_FACE_ID | HAS_CREDENTIAL));
        data.write(new byte[16]);
        data.write(ByteBuffer.allocate(2).putShort((short) credentialId.length).array());
        data.write(credentialId);
        data.write(publicKey);
        byte[] attestationObject = new ObjectConverter().getCborConverter().writeValueAsBytes(
                Map.of("fmt", "none", "attStmt", Map.of(), "authData", data.toByteArray()));
        return """
                {"clientDataJson": "%s", "attestationObject": "%s"}"""
                .formatted(encode(clientData("webauthn.create", challenge)), encode(attestationObject));
    }

    String logIn(String challenge, String userId, int flags) throws Exception {
        byte[] clientData = clientData("webauthn.get", challenge);
        byte[] authenticatorData = authenticatorData(flags);
        Signature signature = Signature.getInstance("SHA256withECDSA");
        signature.initSign(keys.getPrivate());
        signature.update(authenticatorData);
        signature.update(sha256(clientData));
        return """
                {"credentialIdentifier": "%s", "clientDataJson": "%s", "authenticatorData": "%s",
                 "signature": "%s", "userId": "%s"}"""
                .formatted(credentialIdentifier(), encode(clientData), encode(authenticatorData),
                        encode(signature.sign()), userId);
    }

    private byte[] clientData(String type, String challenge) {
        return "{\"type\":\"%s\",\"challenge\":\"%s\",\"origin\":\"%s\"}".formatted(type, challenge, origin)
                .getBytes(StandardCharsets.UTF_8);
    }

    private static byte[] authenticatorData(int flags) throws Exception {
        return ByteBuffer.allocate(37)
                .put(sha256("localhost".getBytes(StandardCharsets.UTF_8))).put((byte) flags).putInt(0).array();
    }

    private static byte[] sha256(byte[] value) throws Exception {
        return MessageDigest.getInstance("SHA-256").digest(value);
    }

    private static String encode(byte[] value) {
        return Base64.getUrlEncoder().withoutPadding().encodeToString(value);
    }
}
