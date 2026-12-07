package com.drinkdj.entity;

import com.drinkdj.entity.embeddable.FlavourProfile;
import jakarta.persistence.Column;
import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OneToOne;
import jakarta.persistence.Table;
import lombok.Getter;

import java.math.BigDecimal;

@Entity
@Table(name = "flavour_preferences")
@Getter
public class FlavourPreferences {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "flavour_preferences_id")
    private Integer flavourPreferencesId;

    @OneToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_email", updatable = false)
    private User user;

    @OneToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "drink_version_id", updatable = false)
    private DrinkVersion drinkVersion;

    @Column(name = "strength", nullable = false, precision = 4, scale = 3)
    private BigDecimal strength;

    @Embedded
    private FlavourProfile flavours;

    protected FlavourPreferences() {
    }

    static FlavourPreferences forDrinkVersion(DrinkVersion drinkVersion, BigDecimal strength, FlavourProfile flavours) {
        FlavourPreferences preferences = new FlavourPreferences();
        preferences.drinkVersion = drinkVersion;
        preferences.change(strength, flavours);
        return preferences;
    }

    public void change(BigDecimal strength, FlavourProfile flavours) {
        this.strength = strength;
        this.flavours = flavours;
    }
}
