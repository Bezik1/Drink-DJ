package com.drinkdj.entity.view;

import com.drinkdj.entity.embeddable.CalculatedFlavourProfile;
import jakarta.persistence.Column;
import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;

import java.math.BigDecimal;
import org.hibernate.annotations.Immutable;

@Entity
@Immutable
@Table(name = "drink_version_details")
@Getter
public class DrinkVersionDetails {

    @Id
    @Column(name = "drink_version_id")
    private Integer drinkVersionId;

    @Column(name = "strength")
    private BigDecimal strength;

    @Column(name = "is_mocktail")
    private Boolean mocktail;

    @Embedded
    private CalculatedFlavourProfile flavours;

    @Column(name = "compatibility_score")
    private BigDecimal compatibilityScore;

    @Column(name = "score")
    private BigDecimal score;

    protected DrinkVersionDetails() {
    }
}
