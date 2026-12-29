package com.drinkdj.security;

import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Objects;
import org.springframework.stereotype.Component;

@Component
public class PasskeyChallenges {

    private static final int BYTES = 32;
    private static final int CAPACITY = 10_000;
    private static final Duration LIFETIME = Duration.ofMinutes(5);

    private final SecureRandom random = new SecureRandom();
    private final Map<String, Issued> issued = new LinkedHashMap<>() {
        @Override
        protected boolean removeEldestEntry(Map.Entry<String, Issued> eldest) {
            return size() > CAPACITY;
        }
    };

    private record Issued(String email, Instant expiresAt) {}

    public String issueForRegistration(String email) {
        return issue(email);
    }

    public String issueForLogin() {
        return issue(null);
    }

    private synchronized String issue(String email) {
        byte[] bytes = new byte[BYTES];
        random.nextBytes(bytes);
        String challenge = Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
        issued.put(challenge, new Issued(email, Instant.now().plus(LIFETIME)));
        return challenge;
    }

    public synchronized boolean consume(String challenge, String email) {
        Issued found = issued.remove(challenge);
        return found != null
                && Objects.equals(found.email(), email)
                && Instant.now().isBefore(found.expiresAt());
    }
}
