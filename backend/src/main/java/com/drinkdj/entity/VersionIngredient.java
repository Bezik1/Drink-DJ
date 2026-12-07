package com.drinkdj.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.Getter;

@Entity
@Table(name = "version_ingredient")
@Getter
public class VersionIngredient {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "version_ingredient_id")
    private Integer versionIngredientId;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "drink_version_id", nullable = false, updatable = false)
    private DrinkVersion drinkVersion;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "ingredient_name", nullable = false, updatable = false)
    private Ingredient ingredient;

    @Column(name = "amount", nullable = false, updatable = false)
    private Integer amount;

    protected VersionIngredient() {
    }

    VersionIngredient(DrinkVersion drinkVersion, Ingredient ingredient, int amount) {
        this.drinkVersion = drinkVersion;
        this.ingredient = ingredient;
        this.amount = amount;
    }
}
