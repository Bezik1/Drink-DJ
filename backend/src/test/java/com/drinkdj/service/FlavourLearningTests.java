package com.drinkdj.service;

import static org.assertj.core.api.Assertions.assertThat;

import com.drinkdj.entity.enums.Perception;
import java.math.BigDecimal;
import org.junit.jupiter.api.Test;

class FlavourLearningTests {

    @Test
    void levelMovesByOneAndStaysBetweenZeroAndTen() {
        assertThat(learnLevel(5, "5.00", Perception.TOO_MUCH)).isEqualTo(4);
        assertThat(learnLevel(0, "0.00", Perception.TOO_MUCH)).isZero();
        assertThat(learnLevel(10, "10.00", Perception.TOO_LITTLE)).isEqualTo(10);
        assertThat(learnLevel(5, "5.00", Perception.NOT_RATED)).isEqualTo(5);
    }

    @Test
    void levelStaysWhenThePreferencesAlreadyExplainThePerception() {
        assertThat(learnLevel(2, "8.50", Perception.TOO_MUCH)).isEqualTo(2);
        assertThat(learnLevel(8, "1.20", Perception.TOO_LITTLE)).isEqualTo(8);
    }

    @Test
    void strengthStaysBetweenZeroAndOne() {
        assertThat(FlavourLearning.learnStrength(new BigDecimal("0.980"), new BigDecimal("0.980"), Perception.TOO_LITTLE))
                .isEqualByComparingTo("1");
        assertThat(FlavourLearning.learnStrength(new BigDecimal("0.020"), new BigDecimal("0.020"), Perception.TOO_MUCH))
                .isEqualByComparingTo("0");
    }

    private static int learnLevel(int wanted, String tasted, Perception perception) {
        return FlavourLearning.learnLevel(wanted, new BigDecimal(tasted), perception);
    }
}
