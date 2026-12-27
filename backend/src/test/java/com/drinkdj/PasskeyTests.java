package com.drinkdj;

import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.is;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.jayway.jsonpath.JsonPath;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Import(TestDatabase.class)
class PasskeyTests {

    private static final String ORIGIN = "http://localhost:8080";

    @Autowired
    private MockMvc mvc;

    private String username;
    private String token;
    private String userId;
    private SoftwarePasskey passkey;

    @BeforeEach
    void registerUserWithPasskey() throws Exception {
        username = "p" + UUID.randomUUID();
        token = registerUser(username);
        passkey = new SoftwarePasskey(ORIGIN);
        ResultActions options = mvc.perform(asUser(post("/api/me/passkeys/options")))
                .andExpect(jsonPath("$.relyingPartyId", is("localhost")))
                .andExpect(jsonPath("$.username", is(username)))
                .andExpect(jsonPath("$.existingCredentialIdentifiers", hasSize(0)));
        userId = read(options, "$.userId");
        send(asUser(post("/api/me/passkeys")), passkey.register(read(options, "$.challenge")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.dateOfCreation").isNotEmpty());
    }

    @Test
    void userCanLogInWithPasskeyAndDeleteIt() throws Exception {
        String received = read(send(post("/api/auth/passkey/login"), login(loginChallenge()))
                .andExpect(status().isOk()), "$.token");
        mvc.perform(get("/api/me").header("Authorization", "Bearer " + received))
                .andExpect(jsonPath("$.username", is(username)));

        mvc.perform(asUser(get("/api/me/passkeys")))
                .andExpect(jsonPath("$[*].credentialIdentifier", contains(passkey.credentialIdentifier())));
        mvc.perform(asUser(delete("/api/me/passkeys/{id}", passkey.credentialIdentifier())))
                .andExpect(status().isNoContent());
        send(post("/api/auth/passkey/login"), login(loginChallenge())).andExpect(status().isUnauthorized());
    }

    @Test
    void challengeWorksOnlyOnceAndOnlyForItsPurpose() throws Exception {
        String challenge = loginChallenge();
        send(post("/api/auth/passkey/login"), login(challenge)).andExpect(status().isOk());
        send(post("/api/auth/passkey/login"), login(challenge)).andExpect(status().isUnauthorized());

        String forRegistration = read(mvc.perform(asUser(post("/api/me/passkeys/options"))), "$.challenge");
        send(post("/api/auth/passkey/login"), login(forRegistration)).andExpect(status().isUnauthorized());
        send(asUser(post("/api/me/passkeys")), new SoftwarePasskey(ORIGIN).register(loginChallenge()))
                .andExpect(status().isBadRequest());
    }

    @Test
    void wrongAnswersAreRejected() throws Exception {
        String signed = login(loginChallenge());
        String other = new SoftwarePasskey(ORIGIN).logIn(loginChallenge(), userId, SoftwarePasskey.CONFIRMED_BY_FACE_ID);
        String signature = "\"signature\": \"";
        String foreignSignature = other.substring(other.indexOf(signature), other.indexOf("\", \"userId\""));
        String ownSignature = signed.substring(signed.indexOf(signature), signed.indexOf("\", \"userId\""));
        for (String body : new String[] {
            other,
            signed.replace(ownSignature, foreignSignature),
            passkey.logIn(loginChallenge(), userId, SoftwarePasskey.NOT_CONFIRMED),
            passkey.logIn(loginChallenge(), "AAAA", SoftwarePasskey.CONFIRMED_BY_FACE_ID),
            signed.replace(ownSignature, signature + "not base64!")
        }) {
            send(post("/api/auth/passkey/login"), body).andExpect(status().isUnauthorized());
        }
        send(post("/api/auth/passkey/login"), "{}").andExpect(status().isBadRequest());

        String challenge = read(mvc.perform(asUser(post("/api/me/passkeys/options"))), "$.challenge");
        send(asUser(post("/api/me/passkeys")), new SoftwarePasskey("https://evil.example").register(challenge))
                .andExpect(status().isBadRequest());
    }

    @Test
    void passkeyBelongsToOneUser() throws Exception {
        String otherToken = registerUser("o" + UUID.randomUUID());
        mvc.perform(delete("/api/me/passkeys/{id}", passkey.credentialIdentifier())
                .header("Authorization", "Bearer " + otherToken)).andExpect(status().isNotFound());
        String challenge = read(mvc.perform(post("/api/me/passkeys/options")
                .header("Authorization", "Bearer " + otherToken)), "$.challenge");
        send(asUser(post("/api/me/passkeys")), new SoftwarePasskey(ORIGIN).register(challenge))
                .andExpect(status().isBadRequest());
        challenge = read(mvc.perform(post("/api/me/passkeys/options")
                .header("Authorization", "Bearer " + otherToken)), "$.challenge");
        send(post("/api/me/passkeys").header("Authorization", "Bearer " + otherToken), passkey.register(challenge))
                .andExpect(status().isConflict());
        mvc.perform(post("/api/me/passkeys/options")).andExpect(status().isUnauthorized());
    }

    private String login(String challenge) throws Exception {
        return passkey.logIn(challenge, userId, SoftwarePasskey.CONFIRMED_BY_FACE_ID);
    }

    private String loginChallenge() throws Exception {
        return read(mvc.perform(post("/api/auth/passkey/options")).andExpect(status().isOk()), "$.challenge");
    }

    private String registerUser(String name) throws Exception {
        return read(send(post("/api/auth/register"), """
                {"email": "%s@example.com", "username": "%s", "password": "password123"}""".formatted(name, name))
                .andExpect(status().isCreated()), "$.token");
    }

    private MockHttpServletRequestBuilder asUser(MockHttpServletRequestBuilder request) {
        return request.header("Authorization", "Bearer " + token);
    }

    private ResultActions send(MockHttpServletRequestBuilder request, String json) throws Exception {
        return mvc.perform(request.contentType(MediaType.APPLICATION_JSON).content(json));
    }

    private static <T> T read(ResultActions result, String path) throws Exception {
        return JsonPath.read(result.andReturn().getResponse().getContentAsString(), path);
    }
}
