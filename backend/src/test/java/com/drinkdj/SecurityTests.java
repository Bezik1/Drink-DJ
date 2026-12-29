package com.drinkdj;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.hasItem;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.request;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.drinkdj.entity.User;
import com.drinkdj.repository.UserRepository;
import com.jayway.jsonpath.JsonPath;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.PlainJWT;
import com.nimbusds.jwt.SignedJWT;
import java.net.URI;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import javax.crypto.SecretKey;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Import(TestDatabase.class)
class SecurityTests {

    private static final Set<String> OPEN_TO_GUESTS = Set.of(
            "POST /api/auth/register",
            "POST /api/auth/login",
            "POST /api/auth/passkey/options",
            "POST /api/auth/passkey/login",
            "GET /api/drinks",
            "GET /api/drinks/count",
            "GET /api/drinks/popular",
            "GET /api/drinks/match",
            "GET /api/drinks/{drinkId}",
            "GET /api/drinks/{drinkId}/versions",
            "GET /api/drink-versions/{drinkVersionId}",
            "GET /api/drink-versions/{drinkVersionId}/reviews",
            "GET /api/ingredients",
            "GET /api/public-albums",
            "GET /api/public-albums/{albumId}/drinks");

    @Autowired
    private MockMvc mvc;
    @Autowired
    private SecretKey secret;
    @Autowired
    private UserRepository userRepository;
    @Autowired
    private RequestMappingHandlerMapping requestMappingHandlerMapping;

    private String username;
    private String email;
    private String token;

    @BeforeEach
    void registerUser() throws Exception {
        username = "s" + UUID.randomUUID();
        email = username + "@example.com";
        token = register(username, email, "password123");
    }

    @Test
    void everyOtherEndpointNeedsLogin() throws Exception {
        Set<String> open = new TreeSet<>();
        int checked = 0;
        for (var mapping : requestMappingHandlerMapping.getHandlerMethods().entrySet()) {
            if (!mapping.getValue().getBeanType().getPackageName().startsWith("com.drinkdj")) {
                continue;
            }
            for (String pattern : mapping.getKey().getPatternValues()) {
                for (RequestMethod method : mapping.getKey().getMethodsCondition().getMethods()) {
                    checked++;
                    String path = pattern.replaceAll("\\{[^}]+}", "1");
                    int status = mvc.perform(request(HttpMethod.valueOf(method.name()), URI.create(path))
                            .contentType(MediaType.APPLICATION_JSON).content("{}")).andReturn().getResponse().getStatus();
                    if (status != 401 || OPEN_TO_GUESTS.contains(method + " " + pattern)) {
                        open.add(method + " " + pattern);
                    }
                }
            }
        }
        assertThat(checked).isGreaterThan(40);
        assertThat(open).isEqualTo(new TreeSet<>(OPEN_TO_GUESTS));
    }

    @Test
    void unusualPathsDoNotOpenProtectedEndpoints() throws Exception {
        for (String path : List.of("/api/drinks/suggested", "/api/drinks/%73uggested", "/api/drinks/suggested/",
                "/api/drinks/suggested;a=b", "/api/me/", "/api//me", "/api/drinks/../me", "/API/me", "/api/me.json")) {
            int status = mvc.perform(get(URI.create(path))).andReturn().getResponse().getStatus();
            assertThat(status).as(path).isIn(400, 401, 404);
        }
    }

    @Test
    void forgedTokensAreRejected() throws Exception {
        JWTClaimsSet valid = claimsOf(token);
        String[] parts = token.split("\\.");
        String otherSubject = new JWTClaimsSet.Builder(valid).subject("admin@example.com").build().toString();
        List<String> forged = new ArrayList<>(List.of(
                new PlainJWT(valid).serialize(),
                sign(valid, JWSAlgorithm.HS256, new byte[32]),
                sign(valid, JWSAlgorithm.HS512, new byte[64]),
                sign(new JWTClaimsSet.Builder(valid).expirationTime(Date.from(Instant.now().minusSeconds(120))).build()),
                sign(new JWTClaimsSet.Builder(valid).issuer("someone-else").build()),
                sign(new JWTClaimsSet.Builder(valid).subject("nobody@example.com").build()),
                sign(new JWTClaimsSet.Builder(valid).subject(null).build()),
                parts[0] + "." + com.nimbusds.jose.util.Base64URL.encode(otherSubject) + "." + parts[2],
                parts[0] + "." + parts[1] + ".",
                "not-a-token"));
        List<Integer> statuses = new ArrayList<>();
        for (String attempt : forged) {
            statuses.add(mvc.perform(as(attempt, get("/api/me"))).andReturn().getResponse().getStatus());
        }
        assertThat(statuses).containsOnly(401);
        mvc.perform(as(sign(valid), get("/api/me"))).andExpect(status().isOk());
        mvc.perform(get("/api/me").param("access_token", token)).andExpect(status().isUnauthorized());
    }

    @Test
    void changeOfPasswordLogsOutOtherDevices() throws Exception {
        String change = """
                {"currentPassword": "%s", "newPassword": "password456", "newPasswordRepeated": "password456"}""";
        send(as(token, put("/api/me/password")), change.formatted("wrong-password")).andExpect(status().isBadRequest());
        mvc.perform(as(token, get("/api/me"))).andExpect(status().isOk());

        String fresh = read(send(as(token, put("/api/me/password")), change.formatted("password123"))
                .andExpect(status().isOk()), "$.token");
        mvc.perform(as(token, get("/api/me"))).andExpect(status().isUnauthorized());
        mvc.perform(as(fresh, get("/api/me"))).andExpect(status().isOk());
        login(email, "password123").andExpect(status().isUnauthorized());
        login(email, "password456").andExpect(status().isOk());
    }

    @Test
    void tokenOfDeletedAccountDoesNotOpenANewOne() throws Exception {
        mvc.perform(as(token, delete("/api/me"))).andExpect(status().isNoContent());
        mvc.perform(as(token, get("/api/albums"))).andExpect(status().isUnauthorized());
        register(username, email, "password123");
        mvc.perform(as(token, get("/api/me"))).andExpect(status().isUnauthorized());
    }

    @Test
    void passwordIsStoredOnlyAsBcryptAndNeverReturned() throws Exception {
        User user = userRepository.findById(email).orElseThrow();
        assertThat(user.getPassword()).startsWith("$2a$12$").doesNotContain("password123");
        for (String path : List.of("/api/me", "/api/me/export")) {
            mvc.perform(as(token, get(path)))
                    .andExpect(status().isOk())
                    .andExpect(content().string(not(containsString(user.getPassword()))));
        }
    }

    @Test
    void wrongLoginDoesNotSayWhatWasWrong() throws Exception {
        String wrongPassword = login(email, "wrong-password").andExpect(status().isUnauthorized())
                .andReturn().getResponse().getContentAsString();
        String unknownUser = login("nobody@example.com", "wrong-password").andExpect(status().isUnauthorized())
                .andReturn().getResponse().getContentAsString();
        assertThat(wrongPassword).isEqualTo(unknownUser).contains("Incorrect login or password.");
    }

    @Test
    void usernameCannotLookLikeAnEmail() throws Exception {
        send(post("/api/auth/register"), credentials("victim@example.com", "x" + email, "password123"))
                .andExpect(status().isBadRequest());
        send(as(token, patch("/api/me")), "{\"username\": \"victim@example.com\"}").andExpect(status().isBadRequest());
    }

    @Test
    void strangerCannotTouchTheDataOfAUser() throws Exception {
        String stranger = register("t" + UUID.randomUUID(), "t" + UUID.randomUUID() + "@example.com", "password123");
        int albumId = read(send(as(token, post("/api/albums")), "{\"name\": \"Secret\", \"drinkIds\": [1]}")
                .andExpect(status().isCreated()), "$.albumId");
        int versionId = read(send(as(token, post("/api/drinks")), """
                {"name": "Mine", "ingredients": [{"ingredientName": "Gin", "amount": 40}], "wantedFlavour": %s}"""
                .formatted(FLAVOUR)).andExpect(status().isCreated()), "$.latestVersion.drinkVersionId");

        for (String who : List.of(stranger, token)) {
            int expected = who.equals(token) ? 200 : 404;
            mvc.perform(as(who, get("/api/albums/{id}/drinks", albumId))).andExpect(status().is(expected));
        }
        send(as(stranger, patch("/api/albums/{id}", albumId)), "{\"name\": \"Stolen\"}").andExpect(status().isNotFound());
        send(as(stranger, put("/api/albums/{id}/public-status", albumId)), "{\"publicStatus\": \"PUBLIC\"}")
                .andExpect(status().isNotFound());
        mvc.perform(as(stranger, put("/api/albums/{id}/drinks/2", albumId))).andExpect(status().isNotFound());
        mvc.perform(as(stranger, delete("/api/albums/{id}/drinks/1", albumId))).andExpect(status().isNotFound());
        mvc.perform(as(stranger, delete("/api/albums/{id}", albumId))).andExpect(status().isNotFound());
        send(as(stranger, put("/api/drink-versions/{id}/wanted-flavour", versionId)), FLAVOUR)
                .andExpect(status().isForbidden());
        mvc.perform(as(token, get("/api/albums/{id}/drinks", albumId))).andExpect(jsonPath("$", hasSize(1)));
    }

    @Test
    void privateAlbumIsHiddenAndPublicOneDoesNotShowTheEmail() throws Exception {
        int albumId = read(send(as(token, post("/api/albums")), "{\"name\": \"Party\", \"drinkIds\": [1]}"), "$.albumId");
        mvc.perform(get("/api/public-albums")).andExpect(jsonPath("$[*].albumId", not(hasItem(albumId))));
        mvc.perform(get("/api/public-albums/{id}/drinks", albumId)).andExpect(status().isNotFound());

        send(as(token, put("/api/albums/{id}/public-status", albumId)), "{\"publicStatus\": \"PUBLIC\"}")
                .andExpect(status().isOk());
        mvc.perform(get("/api/public-albums"))
                .andExpect(jsonPath("$[*].albumId", hasItem(albumId)))
                .andExpect(jsonPath("$[*].ownerUsername", hasItem(username)))
                .andExpect(content().string(not(containsString(email))));
        mvc.perform(get("/api/public-albums/{id}/drinks", albumId)).andExpect(jsonPath("$", hasSize(1)));
    }

    private static final String FLAVOUR = """
            {"strength": 0.150, "sweetness": 6, "sourness": 5, "spiciness": 0, "bitterness": 1,
             "fruitiness": 4, "herbalness": 3, "smokiness": 0, "fizziness": 5}""";

    private static JWTClaimsSet claimsOf(String token) throws Exception {
        return SignedJWT.parse(token).getJWTClaimsSet();
    }

    private String sign(JWTClaimsSet claims) throws Exception {
        return sign(claims, JWSAlgorithm.HS256, secret.getEncoded());
    }

    private static String sign(JWTClaimsSet claims, JWSAlgorithm algorithm, byte[] key) throws Exception {
        SignedJWT jwt = new SignedJWT(new JWSHeader(algorithm), claims);
        jwt.sign(new MACSigner(key));
        return jwt.serialize();
    }

    private String register(String username, String email, String password) throws Exception {
        return read(send(post("/api/auth/register"), credentials(username, email, password))
                .andExpect(status().isCreated()), "$.token");
    }

    private ResultActions login(String login, String password) throws Exception {
        return send(post("/api/auth/login"), "{\"login\": \"%s\", \"password\": \"%s\"}".formatted(login, password));
    }

    private static String credentials(String username, String email, String password) {
        return "{\"email\": \"%s\", \"username\": \"%s\", \"password\": \"%s\"}".formatted(email, username, password);
    }

    private static MockHttpServletRequestBuilder as(String token, MockHttpServletRequestBuilder request) {
        return request.header("Authorization", "Bearer " + token);
    }

    private ResultActions send(MockHttpServletRequestBuilder request, String json) throws Exception {
        return mvc.perform(request.contentType(MediaType.APPLICATION_JSON).content(json));
    }

    private static <T> T read(ResultActions result, String path) throws Exception {
        return JsonPath.read(result.andReturn().getResponse().getContentAsString(), path);
    }
}
