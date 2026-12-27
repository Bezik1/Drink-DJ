package com.drinkdj.service;

import com.drinkdj.entity.enums.Perception;
import java.math.BigDecimal;

final class FlavourLearning {

    private static final BigDecimal STRENGTH_STEP = new BigDecimal("0.050");

    private FlavourLearning() {
    }

    static int learnLevel(int wanted, BigDecimal tasted, Perception perception) {
        return learn(BigDecimal.valueOf(wanted), tasted, perception, BigDecimal.ONE, BigDecimal.TEN).intValueExact();
    }

    static BigDecimal learnStrength(BigDecimal wanted, BigDecimal tasted, Perception perception) {
        return learn(wanted, tasted, perception, STRENGTH_STEP, BigDecimal.ONE);
    }

    private static BigDecimal learn(
        BigDecimal wanted, BigDecimal tasted, Perception perception, BigDecimal step, BigDecimal max
    ) {
        return switch (perception) {
            case TOO_MUCH -> wanted.compareTo(tasted) < 0 ? wanted : wanted.subtract(step).max(BigDecimal.ZERO);
            case TOO_LITTLE -> wanted.compareTo(tasted) > 0 ? wanted : wanted.add(step).min(max);
            case JUST_RIGHT, NOT_RATED -> wanted;
        };
    }
}
