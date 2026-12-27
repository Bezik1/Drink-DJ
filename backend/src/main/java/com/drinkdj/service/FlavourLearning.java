package com.drinkdj.service;

import com.drinkdj.entity.enums.Perception;
import java.math.BigDecimal;

final class FlavourLearning {

    private static final BigDecimal STRENGTH_STEP = new BigDecimal("0.050");

    private FlavourLearning() {
    }

    static int learnLevel(int level, Perception perception) {
        return switch (perception) {
            case TOO_MUCH -> Math.max(0, level - 1);
            case TOO_LITTLE -> Math.min(10, level + 1);
            case JUST_RIGHT, NOT_RATED -> level;
        };
    }

    static BigDecimal learnStrength(BigDecimal strength, Perception perception) {
        BigDecimal learned = switch (perception) {
            case TOO_MUCH -> strength.subtract(STRENGTH_STEP);
            case TOO_LITTLE -> strength.add(STRENGTH_STEP);
            case JUST_RIGHT, NOT_RATED -> strength;
        };
        return learned.max(BigDecimal.ZERO).min(BigDecimal.ONE);
    }
}
