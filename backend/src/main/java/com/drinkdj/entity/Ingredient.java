package com.drinkdj.entity;

import com.drinkdj.entity.embeddable.FlavourProfile;
import com.drinkdj.entity.enums.LiquidStatus;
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
@Table(name = "ingredient")
@Getter
public class Ingredient {

    @Id
    @Column(name = "name", length = 100)
    private String name;

    @Column(name = "strength", nullable = false, precision = 4, scale = 3)
    private BigDecimal strength;

    @Embedded
    private FlavourProfile flavours;

    @Column(name = "intensity", nullable = false)
    private Integer intensity;

    @Column(name = "liquid_status", nullable = false, columnDefinition = "liquid_status")
    private LiquidStatus liquidStatus;

    protected Ingredient() {
    }
}
