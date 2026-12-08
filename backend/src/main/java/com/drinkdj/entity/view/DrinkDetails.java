package com.drinkdj.entity.view;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;

import java.math.BigDecimal;
import org.hibernate.annotations.Immutable;

@Entity
@Immutable
@Table(name = "drink_details")
@Getter
public class DrinkDetails {

    @Id
    @Column(name = "drink_id")
    private Integer drinkId;

    @Column(name = "base_spirit")
    private String baseSpirit;

    @Column(name = "popularity")
    private Long popularity;

    @Column(name = "average_rating")
    private BigDecimal averageRating;

    protected DrinkDetails() {
    }
}
