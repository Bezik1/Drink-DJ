package com.drinkdj;

import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.everyItem;
import static org.hamcrest.Matchers.greaterThan;
import static org.hamcrest.Matchers.hasItem;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.is;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.List;
import java.util.Map;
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

import com.drinkdj.optimiser.AdditionRecommendation;
import com.drinkdj.optimiser.CatalogCache;
import com.drinkdj.optimiser.DrinkEvaluation;
import com.drinkdj.optimiser.DrinkEvaluator;
import com.drinkdj.optimiser.DrinkOptimiser;
import com.drinkdj.optimiser.PreferenceProfile;
import com.drinkdj.service.IngredientCatalogue;
import com.jayway.jsonpath.JsonPath;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Import(TestDatabase.class)
class ApiTests {

    private static final String FLAVOUR = """
            {"strength": 0.150, "sweetness": 6, "sourness": 5, "spiciness": 0, "bitterness": 1,
             "fruitiness": 4, "herbalness": 3, "smokiness": 0, "fizziness": 5}""";
    private static final String INGREDIENTS = """
            [{"ingredientName": "Gin", "amount": 40}, {"ingredientName": "Lime Juice", "amount": 20}]""";

    @Autowired
    private MockMvc mvc;

    @Autowired
    private IngredientCatalogue ingredientCatalogue;

    private String username;
    private String email;
    private String token;

    @BeforeEach
    void registerUser() throws Exception {
        username = "u" + UUID.randomUUID();
        email = username + "@example.com";
        token = read(send(post("/api/auth/register"), credentials("password123"))
                .andExpect(status().isCreated()), "$.token");
    }

    @Test
    void userCanLogInWithEmailOrUsername() throws Exception {
        for (String login : new String[] {email, username, email.toUpperCase()}) {
            send(post("/api/auth/login"), "{\"login\": \"%s\", \"password\": \"password123\"}".formatted(login))
                    .andExpect(status().isOk());
        }
        send(post("/api/auth/login"), "{\"login\": \"%s\", \"password\": \"wrong\"}".formatted(email))
                .andExpect(status().isUnauthorized());
        send(post("/api/auth/register"), credentials("password123")).andExpect(status().isConflict());
        String account = "{\"email\": \"%s\", \"username\": \"%s\", \"password\": \"password123\"}";
        send(post("/api/auth/register"), account.formatted("other-" + email, username.toUpperCase()))
                .andExpect(status().isConflict());
        send(post("/api/auth/register"), account.formatted("a@b", "other-" + username))
                .andExpect(jsonPath("$.errors.email").exists());
        send(post("/api/auth/register"), credentials("ą".repeat(40))).andExpect(status().isBadRequest());
    }

    @Test
    void newUserHasDefaultsAndCanDeleteTheAccount() throws Exception {
        mvc.perform(asUser(get("/api/me"))).andExpect(jsonPath("$.username", is(username)));
        mvc.perform(asUser(get("/api/me/flavour-preferences"))).andExpect(jsonPath("$.strength", is(0.15)));
        mvc.perform(asUser(get("/api/albums")))
                .andExpect(jsonPath("$[*].kind", contains("FAVOURITES", "TO_CHECK_OUT", "YOUR_DRINKS")));
        send(asUser(put("/api/me/flavour-preferences")), FLAVOUR).andExpect(jsonPath("$.sweetness", is(6)));
        mvc.perform(asUser(put("/api/me/liked-ingredients/{name}", "Lime Juice")))
                .andExpect(status().isNoContent());
        mvc.perform(asUser(get("/api/me/liked-ingredients"))).andExpect(jsonPath("$", contains("Lime Juice")));
        mvc.perform(asUser(delete("/api/me/liked-ingredients/{name}", "Lime Juice")))
                .andExpect(status().isNoContent());
        send(asUser(patch("/api/me")), "{\"username\": \"new-%s\"}".formatted(username))
                .andExpect(jsonPath("$.username", is("new-" + username)));
        token = read(send(asUser(put("/api/me/password")), """
                {"currentPassword": "password123", "newPassword": "password456",
                 "newPasswordRepeated": "password456"}""").andExpect(status().isOk()), "$.token");

        int versionId = createDrink();
        mvc.perform(asUser(delete("/api/me"))).andExpect(status().isNoContent());
        mvc.perform(get("/api/drink-versions/{id}", versionId))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.authorUsername").doesNotExist());
    }

    @Test
    void guestCanSearchButNotCreate() throws Exception {
        mvc.perform(get("/api/drinks").param("includedIngredients", "White Rum", "Mint").param("size", "5"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.items[*].name", hasItem("Mojito")));
        mvc.perform(get("/api/drinks").param("text", "%")).andExpect(jsonPath("$.totalItems", is(0)));
        mvc.perform(get("/api/drinks").param("text", "a\0b")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/drinks/count").param("mocktail", "false")).andExpect(jsonPath("$.count", greaterThan(0)));
        mvc.perform(get("/api/drinks/popular")).andExpect(status().isOk());
        mvc.perform(get("/api/drinks/match").param("ingredients", "Gin", "Tonic Water", "Lime Juice"))
                .andExpect(status().isOk());
        mvc.perform(get("/api/ingredients")).andExpect(jsonPath("$[0].medianAmount").isNumber());
        mvc.perform(get("/api/public-albums")).andExpect(status().isOk());
        mvc.perform(get("/api/drinks").param("size", "500")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/drinks").param("sort", "wrong")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/drinks/999999")).andExpect(status().isNotFound());
        mvc.perform(get("/api/drinks/suggested")).andExpect(status().isUnauthorized());
        send(post("/api/drinks"), "{}").andExpect(status().isUnauthorized());
    }

    @Test
    void userCanCreateDrinkVersionsAndSeeSuggestions() throws Exception {
        int versionId = createDrink();
        int drinkId = read(mvc.perform(asUser(get("/api/drink-versions/{id}", versionId)))
                .andExpect(jsonPath("$.versionNumber", is(1)))
                .andExpect(jsonPath("$.ingredients", hasSize(2)))
                .andExpect(jsonPath("$.calculated.mocktail", is(false)))
                .andExpect(jsonPath("$.estimatedMatch").isNumber()), "$.drinkId");

        String newVersion = """
                {"baseDrinkVersionId": %d, "name": "Second", "branch": "%s", "message": "Longer",
                 "ingredients": [{"ingredientName": "Gin", "amount": 40}], "wantedFlavour": %s}""";
        send(asUser(post("/api/drinks/{id}/versions", drinkId)), newVersion.formatted(versionId, "main", FLAVOUR))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.versionNumber", is(2)));
        send(asUser(post("/api/drinks/{id}/versions", drinkId)), newVersion.formatted(versionId, "main", FLAVOUR))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.sqlState", is("P0001")));
        mvc.perform(get("/api/drinks/{id}/versions", drinkId)).andExpect(jsonPath("$", hasSize(2)));
        mvc.perform(asUser(get("/api/drinks/{id}", drinkId)))
                .andExpect(jsonPath("$.numberOfVersions", is(2)))
                .andExpect(jsonPath("$.baseSpirit", is("Gin")));

        send(asUser(put("/api/drink-versions/{id}/wanted-flavour", versionId)), FLAVOUR).andExpect(status().isOk());
        send(asUser(put("/api/drink-versions/1/wanted-flavour")), FLAVOUR).andExpect(status().isForbidden());
        mvc.perform(asUser(get("/api/drinks/suggested"))).andExpect(status().isOk());
    }

    @Test
    void recommendedIngredientsHaveAmountsAndScores() throws Exception {
        mvc.perform(asUser(get("/api/drink-versions/{id}/recommended-ingredients", createDrink()).param("limit", "5")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$", hasSize(5)))
                .andExpect(jsonPath("$[*].recommendedAmount", everyItem(greaterThan(0))));

        String body = "{\"ingredients\": %s, \"limit\": 3}";
        send(asUser(post("/api/ingredients/recommendations")), body.formatted("[]"))
                .andExpect(jsonPath("$", hasSize(3)));
        send(asUser(post("/api/ingredients/recommendations")), body.formatted(INGREDIENTS))
                .andExpect(jsonPath("$", hasSize(3)));
        send(asUser(post("/api/ingredients/recommendations")),
                body.formatted("[{\"ingredientName\": \"Nothing\", \"amount\": 10}]"))
                .andExpect(status().isNotFound());
        send(asUser(post("/api/ingredients/recommendations")),
                body.formatted("[{\"ingredientName\": \"Gin\", \"amount\": 20.9}]"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void reviewCanTeachTheFlavourPreferences() throws Exception {
        int versionId = createDrink();
        send(asUser(post("/api/drink-versions/{id}/reviews", versionId)), """
                {"tasted": true, "numberOfStars": 4, "sweetnessPerception": "TOO_MUCH", "learnFromReview": true}""")
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.sournessPerception", is("NOT_RATED")))
                .andExpect(jsonPath("$.dateOfCreation").isNotEmpty());
        mvc.perform(asUser(get("/api/me/flavour-preferences"))).andExpect(jsonPath("$.sweetness", is(4)));
        mvc.perform(get("/api/drink-versions/{id}/reviews", versionId)).andExpect(jsonPath("$", hasSize(1)));
        send(asUser(post("/api/drink-versions/{id}/reviews", versionId)), "{\"tasted\": false, \"numberOfStars\": 9}")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.errors.numberOfStars").exists());
    }

    @Test
    void userCanExportTheirData() throws Exception {
        int versionId = createDrink();
        send(asUser(post("/api/drink-versions/{id}/reviews", versionId)), "{\"tasted\": true, \"numberOfStars\": 5}")
                .andExpect(status().isCreated());
        mvc.perform(asUser(get("/api/me/export")))
                .andExpect(status().isOk())
                .andExpect(header().string("Content-Disposition", containsString("drink-dj-export.json")))
                .andExpect(jsonPath("$.username", is(username)))
                .andExpect(jsonPath("$.flavourPreferences.strength", is(0.15)))
                .andExpect(jsonPath("$.drinkVersions", hasSize(1)))
                .andExpect(jsonPath("$.drinkVersions[0].drinkName", is("Gimlet")))
                .andExpect(jsonPath("$.drinkVersions[0].drinkVersion.ingredients", hasSize(2)))
                .andExpect(jsonPath("$.reviews[0].numberOfStars", is(5)));
        mvc.perform(get("/api/me/export")).andExpect(status().isUnauthorized());
    }

    @Test
    void userCanManageAlbums() throws Exception {
        createDrink();
        int albumId = read(send(asUser(post("/api/albums")), "{\"name\": \"Summer\", \"drinkIds\": [1]}")
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.numberOfDrinks", is(1)))
                .andExpect(jsonPath("$.icon").isNotEmpty())
                .andExpect(jsonPath("$.publicStatus", is("PRIVATE"))), "$.albumId");
        mvc.perform(asUser(put("/api/albums/{id}/drinks/2", albumId))).andExpect(status().isNoContent());
        mvc.perform(asUser(get("/api/albums/{id}/drinks", albumId))).andExpect(jsonPath("$", hasSize(2)));
        mvc.perform(asUser(delete("/api/albums/{id}/drinks/2", albumId))).andExpect(status().isNoContent());
        send(asUser(patch("/api/albums/{id}", albumId)), "{\"name\": \"Winter\", \"photo\": \"snow.png\"}")
                .andExpect(jsonPath("$.name", is("Winter")))
                .andExpect(jsonPath("$.photo", is("snow.png")));
        send(asUser(post("/api/albums")), "{\"name\": \"No icon\", \"icon\": \"\"}")
                .andExpect(jsonPath("$.icon", is("default_album_icon")));

        mvc.perform(get("/api/public-albums/{id}/drinks", albumId)).andExpect(status().isNotFound());
        send(asUser(put("/api/albums/{id}/public-status", albumId)), "{\"publicStatus\": \"PUBLIC\"}")
                .andExpect(status().isOk());
        mvc.perform(get("/api/public-albums/{id}/drinks", albumId)).andExpect(jsonPath("$", hasSize(1)));
        mvc.perform(get("/api/public-albums").param("name", "winter"))
                .andExpect(jsonPath("$[*].ownerUsername", hasItem(username)));

        int yourDrinksId = read(mvc.perform(asUser(get("/api/albums").param("name", "Your")))
                .andExpect(jsonPath("$[0].numberOfDrinks", is(1))), "$[0].albumId");
        mvc.perform(asUser(delete("/api/albums/{id}", yourDrinksId))).andExpect(status().isBadRequest());
        mvc.perform(asUser(delete("/api/albums/{id}", albumId))).andExpect(status().isNoContent());
        mvc.perform(asUser(get("/api/albums/1/drinks"))).andExpect(status().isNotFound());
    }

    @Test
    void drinkVersionCalculatedValuesAndEstimatedMatchMatchOptimiser() throws Exception {
        // Set user prefs to FLAVOUR so we don't depend on unknown default axis values
        send(asUser(put("/api/me/flavour-preferences")), FLAVOUR).andExpect(status().isOk());
        PreferenceProfile pref = PreferenceProfile.of(0.15, 6, 5, 0, 1, 4, 3, 0, 5);
        CatalogCache cache = ingredientCatalogue.get();

        // Alcoholic drink: Gimlet (Gin 40 ml, Lime Juice 20 ml)
        int versionId = createDrink();
        DrinkEvaluation expected = DrinkEvaluator.evaluateDrink(
                Map.of("Gin", 40, "Lime Juice", 20), pref, cache);
        double[] expFlavors = expected.flavors();

        ResultActions res = mvc.perform(asUser(get("/api/drink-versions/{id}", versionId)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.calculated.mocktail", is(false)));

        // Verify field names in CalculatedValuesResponse.java if any differ
        assertEquals(round(expected.strength(), 3), readDouble(res, "$.calculated.strength"), 1e-9);
        assertEquals(round(expected.compatibility(), 2), readDouble(res, "$.calculated.compatibilityScore"), 1e-9);
        assertEquals(round(expected.score(), 2), readDouble(res, "$.calculated.score"), 1e-9);
        assertEquals(round(expected.score(), 2), readDouble(res, "$.estimatedMatch"), 1e-9);

        assertEquals(round(expFlavors[0], 2), readDouble(res, "$.calculated.flavours.sweetness"), 1e-9);
        assertEquals(round(expFlavors[1], 2), readDouble(res, "$.calculated.flavours.sourness"), 1e-9);
        assertEquals(round(expFlavors[2], 2), readDouble(res, "$.calculated.flavours.spiciness"), 1e-9);
        assertEquals(round(expFlavors[3], 2), readDouble(res, "$.calculated.flavours.bitterness"), 1e-9);
        assertEquals(round(expFlavors[4], 2), readDouble(res, "$.calculated.flavours.fruitiness"), 1e-9);
        assertEquals(round(expFlavors[5], 2), readDouble(res, "$.calculated.flavours.herbalness"), 1e-9);
        assertEquals(round(expFlavors[6], 2), readDouble(res, "$.calculated.flavours.smokiness"), 1e-9);
        assertEquals(round(expFlavors[7], 2), readDouble(res, "$.calculated.flavours.fizziness"), 1e-9);

// Zero-ABV mocktail
        String mocktailBody = """
                {"name": "Limeade Base",
                "ingredients": [{"ingredientName": "Lime Juice", "amount": 20},
                                {"ingredientName": "Simple Syrup", "amount": 15}],
                "wantedFlavour": %s}""".formatted(FLAVOUR);
        int mocktailVersionId = read(send(asUser(post("/api/drinks")), mocktailBody)
                .andExpect(status().isCreated()), "$.latestVersion.drinkVersionId");

        mvc.perform(asUser(get("/api/drink-versions/{id}", mocktailVersionId)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.calculated.mocktail", is(true)))
                .andExpect(jsonPath("$.calculated.strength", is(0.0)));
    }

    @Test
    void recommendationsMatchOptimiserAndRespectMocktailFilter() throws Exception {
        send(asUser(put("/api/me/flavour-preferences")), FLAVOUR).andExpect(status().isOk());
        PreferenceProfile pref = PreferenceProfile.of(0.15, 6, 5, 0, 1, 4, 3, 0, 5);
        CatalogCache cache = ingredientCatalogue.get();

        List<AdditionRecommendation> expected = DrinkOptimiser.findBestAdditions(
                Map.of("Gin", 40, "Lime Juice", 20), pref, cache, 3);

        ResultActions res = send(asUser(post("/api/ingredients/recommendations")),
                "{\"ingredients\": %s, \"limit\": 3}".formatted(INGREDIENTS))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$", hasSize(3)));

        for (int i = 0; i < expected.size(); i++) {
            AdditionRecommendation exp = expected.get(i);
            assertEquals(exp.ingredient(), read(res, "$[%d].ingredientName".formatted(i)));
            assertEquals(exp.optimalAmountMl(), (int) read(res, "$[%d].recommendedAmount".formatted(i)));
            assertEquals(round(exp.score(), 2), readDouble(res, "$[%d].recommendationScore".formatted(i)), 1e-9);
        }

        // Zero-ABV preference must exclude all alcoholic ingredients
        String zeroAbv = """
                {"strength": 0.000, "sweetness": 5, "sourness": 6, "spiciness": 1, "bitterness": 1,
                "fruitiness": 6, "herbalness": 4, "smokiness": 0, "fizziness": 5}""";
        send(asUser(put("/api/me/flavour-preferences")), zeroAbv).andExpect(status().isOk());

        ResultActions mocktailRecs = send(asUser(post("/api/ingredients/recommendations")),
                "{\"ingredients\": [{\"ingredientName\": \"Lime Juice\", \"amount\": 20}], \"limit\": 10}")
                .andExpect(status().isOk())
                .andExpect(jsonPath("$", hasSize(10)));

        List<String> names = read(mocktailRecs, "$[*].ingredientName");
        for (String name : names) {
            int idx = cache.nameToIdx.get(name);
            assertEquals(0.0, cache.sigma[idx], 1e-12, "Alcoholic ingredient leaked in mocktail mode: " + name);
        }
    }

    @Test
    void evaluateEndpointMatchesOptimiserAndValidatesRequest() throws Exception {
        send(asUser(put("/api/me/flavour-preferences")), FLAVOUR).andExpect(status().isOk());
        PreferenceProfile savedPref = PreferenceProfile.of(0.15, 6, 5, 0, 1, 4, 3, 0, 5);
        CatalogCache cache = ingredientCatalogue.get();

        // Uses saved user preferences when omitted
        DrinkEvaluation expectedSaved = DrinkEvaluator.evaluateDrink(
                Map.of("Gin", 40, "Lime Juice", 20), savedPref, cache);
        ResultActions savedRes = send(asUser(post("/api/ingredients/evaluate")),
                "{\"ingredients\": %s}".formatted(INGREDIENTS))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.mocktail", is(false)));

        assertEquals(round(expectedSaved.strength(), 3), readDouble(savedRes, "$.strength"), 1e-9);
        assertEquals(round(expectedSaved.compatibility(), 2), readDouble(savedRes, "$.compatibilityScore"), 1e-9);
        assertEquals(round(expectedSaved.score(), 2), readDouble(savedRes, "$.score"), 1e-9);

        // Uses explicit preferences override when provided
        String overrideJson = """
                {"strength": 0.000, "sweetness": 8, "sourness": 6, "spiciness": 0, "bitterness": 0,
                "fruitiness": 5, "herbalness": 2, "smokiness": 0, "fizziness": 4}""";
        PreferenceProfile overridePref = PreferenceProfile.of(0.0, 8, 6, 0, 0, 5, 2, 0, 4);
        DrinkEvaluation expectedOverride = DrinkEvaluator.evaluateDrink(
                Map.of("Lime Juice", 20, "Simple Syrup", 15), overridePref, cache);

        ResultActions overrideRes = send(asUser(post("/api/ingredients/evaluate")), """
                {"ingredients": [{"ingredientName": "Lime Juice", "amount": 20},
                                 {"ingredientName": "Simple Syrup", "amount": 15}],
                 "preferences": %s}""".formatted(overrideJson))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.mocktail", is(true)))
                .andExpect(jsonPath("$.strength", is(0.0)));

        assertEquals(round(expectedOverride.compatibility(), 2), readDouble(overrideRes, "$.compatibilityScore"), 1e-9);
        assertEquals(round(expectedOverride.score(), 2), readDouble(overrideRes, "$.score"), 1e-9);

        // Duplicate ingredient -> 400
        send(asUser(post("/api/ingredients/evaluate")), """
                {"ingredients": [{"ingredientName": "Gin", "amount": 20},
                                 {"ingredientName": "Gin", "amount": 10}]}""")
                .andExpect(status().isBadRequest());

        // Unknown ingredient -> 404
        send(asUser(post("/api/ingredients/evaluate")), """
                {"ingredients": [{"ingredientName": "Not An Ingredient", "amount": 20}]}""")
                .andExpect(status().isNotFound());

        // Unauthenticated -> 401
        send(post("/api/ingredients/evaluate"), "{\"ingredients\": %s}".formatted(INGREDIENTS))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void suggestedDrinksAreOrderedByVersion35Score() throws Exception {
        send(asUser(put("/api/me/flavour-preferences")), FLAVOUR).andExpect(status().isOk());

        ResultActions res = mvc.perform(asUser(get("/api/drinks/suggested")))
                .andExpect(status().isOk());

        // Verify field names in SuggestedDrinkResponse.java if they differ
        List<Number> scores = read(res, "$[*].estimatedMatch");
        assertFalse(scores.isEmpty());
        for (int i = 0; i < scores.size() - 1; i++) {
            assertTrue(scores.get(i).doubleValue() >= scores.get(i + 1).doubleValue(),
                    "Suggested drinks out of order at index " + i);
        }
    }

    @Test
    void reviewLearningReadsVersion35Profile() throws Exception {
        String baseline = """
                {"strength": 0.300, "sweetness": 6, "sourness": 8, "spiciness": 0, "bitterness": 1,
                "fruitiness": 4, "herbalness": 3, "smokiness": 0, "fizziness": 5}""";
        send(asUser(put("/api/me/flavour-preferences")), baseline).andExpect(status().isOk());

        int versionId = createDrink();
        PreferenceProfile userProfile = PreferenceProfile.of(0.300, 6, 8, 0, 1, 4, 3, 0, 5);
        DrinkEvaluation eval = DrinkEvaluator.evaluateDrink(
                Map.of("Gin", 40, "Lime Juice", 20), userProfile, ingredientCatalogue.get());
        BigDecimal tastedStrength = BigDecimal.valueOf(eval.strength()).setScale(3, RoundingMode.HALF_UP);
        BigDecimal tastedSourness = BigDecimal.valueOf(eval.flavors()[1]).setScale(2, RoundingMode.HALF_UP);

        // Ensure baseline sits at or above Gimlet's v35 tasted values so TOO_MUCH steps down
        assertTrue(new BigDecimal("0.300").compareTo(tastedStrength) >= 0);
        assertTrue(BigDecimal.valueOf(8).compareTo(tastedSourness) >= 0);

        send(asUser(post("/api/drink-versions/{id}/reviews", versionId)), """
                {"tasted": true, "numberOfStars": 4,
                "strengthPerception": "TOO_MUCH",
                "sournessPerception": "TOO_MUCH",
                "learnFromReview": true}""")
                .andExpect(status().isCreated());

        ResultActions prefs = mvc.perform(asUser(get("/api/me/flavour-preferences")))
                .andExpect(status().isOk());
        assertEquals(0.25, readDouble(prefs, "$.strength"), 1e-9);
        assertEquals(7, (int) read(prefs, "$.sourness"));
    }

    private int createDrink() throws Exception {
        return read(send(asUser(post("/api/drinks")), """
                {"name": "Gimlet", "ingredients": %s, "wantedFlavour": %s}""".formatted(INGREDIENTS, FLAVOUR))
                .andExpect(status().isCreated()), "$.latestVersion.drinkVersionId");
    }

    private String credentials(String password) {
        return "{\"email\": \"%s\", \"username\": \"%s\", \"password\": \"%s\"}".formatted(email, username, password);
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

    private static double readDouble(ResultActions result, String path) throws Exception {
        Number value = read(result, path);
        return value.doubleValue();
    }

    private static double round(double value, int scale) {
        return BigDecimal.valueOf(value).setScale(scale, RoundingMode.HALF_UP).doubleValue();
    }
}
