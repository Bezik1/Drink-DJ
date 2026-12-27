package com.drinkdj.service;

import static org.assertj.core.api.Assertions.assertThat;

import com.drinkdj.entity.enums.Perception;
import java.math.BigDecimal;
import org.junit.jupiter.api.Test;

class FlavourLearningTests {

    @Test
    void levelMovesByOneAndStaysBetweenZeroAndTen() {
        assertThat(FlavourLearning.learnLevel(5, Perception.TOO_MUCH)).isEqualTo(4);
        assertThat(FlavourLearning.learnLevel(0, Perception.TOO_MUCH)).isZero();
        assertThat(FlavourLearning.learnLevel(10, Perception.TOO_LITTLE)).isEqualTo(10);
        assertThat(FlavourLearning.learnLevel(5, Perception.NOT_RATED)).isEqualTo(5);
    }

    @Test
    void strengthStaysBetweenZeroAndOne() {
        assertThat(FlavourLearning.learnStrength(new BigDecimal("0.980"), Perception.TOO_LITTLE))
                .isEqualByComparingTo("1");
        assertThat(FlavourLearning.learnStrength(new BigDecimal("0.020"), Perception.TOO_MUCH))
                .isEqualByComparingTo("0");
    }
}
