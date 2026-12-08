package com.drinkdj.entity;

import com.drinkdj.entity.enums.Perception;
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

import java.time.LocalDateTime;
import org.hibernate.annotations.ColumnTransformer;
import org.hibernate.annotations.Generated;

@Entity
@Table(name = "review")
@Getter
public class Review {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "review_id")
    private Integer reviewId;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_email", nullable = false, updatable = false)
    private User user;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "drink_version_id", nullable = false, updatable = false)
    private DrinkVersion drinkVersion;

    @Column(name = "number_of_stars", nullable = false)
    private Integer numberOfStars;

    @Column(name = "notes", length = 1000)
    private String notes;

    @Generated
    @Column(name = "date_of_creation", insertable = false, updatable = false)
    private LocalDateTime dateOfCreation;

    @Column(name = "sweetness_perception", nullable = false, columnDefinition = "perception")
    @ColumnTransformer(write = "CAST(? AS perception)")
    private Perception sweetnessPerception;

    @Column(name = "sourness_perception", nullable = false, columnDefinition = "perception")
    @ColumnTransformer(write = "CAST(? AS perception)")
    private Perception sournessPerception;

    @Column(name = "bitterness_perception", nullable = false, columnDefinition = "perception")
    @ColumnTransformer(write = "CAST(? AS perception)")
    private Perception bitternessPerception;

    @Column(name = "strength_perception", nullable = false, columnDefinition = "perception")
    @ColumnTransformer(write = "CAST(? AS perception)")
    private Perception strengthPerception;

    protected Review() {
    }

    public Review(
        User user,
        DrinkVersion drinkVersion,
        int numberOfStars,
        String notes,
        Perception sweetnessPerception,
        Perception sournessPerception,
        Perception bitternessPerception,
        Perception strengthPerception
    ) {
        this.user = user;
        this.drinkVersion = drinkVersion;
        this.numberOfStars = numberOfStars;
        this.notes = notes;
        this.sweetnessPerception = sweetnessPerception;
        this.sournessPerception = sournessPerception;
        this.bitternessPerception = bitternessPerception;
        this.strengthPerception = strengthPerception;
    }
}
