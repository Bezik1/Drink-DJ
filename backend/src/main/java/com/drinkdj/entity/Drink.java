package com.drinkdj.entity;

import java.time.LocalDateTime;

import org.hibernate.annotations.Generated;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;

@Entity
@Table(name = "drink")
@Getter 
public class Drink {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "drink_id")
    private Integer drinkId;

    @Column(name = "name", nullable = false, length = 100)
    private String name;

    @Column(name = "description", length = 1000)
    private String description;

    @Column(name = "photo")
    private String photo;

    @Generated
    @Column(name = "date_of_creation", insertable = false, updatable = false)
    private LocalDateTime dateOfCreation;

    protected Drink() {
    }

    public Drink(String name, String description, String photo) {
        this.name = name;
        this.description = description;
        this.photo = photo;
    }
}
