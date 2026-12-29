package com.drinkdj.entity;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

import org.hibernate.annotations.Generated;

import com.drinkdj.entity.embeddable.FlavourProfile;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OneToOne;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;
import lombok.Getter;

@Entity
@Table(name = "drink_version")
@Getter
public class DrinkVersion {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "drink_version_id")
    private Integer drinkVersionId;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "drink_id", nullable = false, updatable = false)
    private Drink drink;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "base_drink_version_id", updatable = false)
    private DrinkVersion baseDrinkVersion;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "author_email", updatable = false)
    private User author;

    @Column(name = "version_number", nullable = false, updatable = false)
    private Integer versionNumber;

    @Column(name = "name", nullable = false, updatable = false, length = 100)
    private String name;

    @Column(name = "branch", nullable = false, updatable = false, length = 100)
    private String branch;

    @Column(name = "message", updatable = false, length = 1000)
    private String message;

    @Generated
    @Column(name = "date_of_creation", insertable = false, updatable = false)
    private LocalDateTime dateOfCreation;

    @OneToMany(mappedBy = "drinkVersion", cascade = CascadeType.PERSIST)
    @OrderBy("amount DESC")
    private List<VersionIngredient> ingredients = new ArrayList<>();

    @OneToOne(mappedBy = "drinkVersion", cascade = CascadeType.PERSIST)
    private FlavourPreferences wantedFlavour;

    protected DrinkVersion() {
    }

    public DrinkVersion(
        Drink drink,
        DrinkVersion baseDrinkVersion,
        User author,
        int versionNumber,
        String name,
        String branch,
        String message
    ) {
        this.drink = drink;
        this.baseDrinkVersion = baseDrinkVersion;
        this.author = author;
        this.versionNumber = versionNumber;
        this.name = name;
        this.branch = branch;
        this.message = message;
    }

    public void addIngredient(Ingredient ingredient, int amount) {
        ingredients.add(new VersionIngredient(this, ingredient, amount));
    }

    public void defineWantedFlavour(BigDecimal strength, FlavourProfile flavours) {
        wantedFlavour = FlavourPreferences.forDrinkVersion(this, strength, flavours);
    }
}
