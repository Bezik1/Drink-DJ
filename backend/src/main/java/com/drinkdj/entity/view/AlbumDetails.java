package com.drinkdj.entity.view;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;

import org.hibernate.annotations.Immutable;

@Entity
@Immutable
@Table(name = "album_details")
@Getter
public class AlbumDetails {

    @Id
    @Column(name = "album_id")
    private Integer albumId;

    @Column(name = "icon")
    private String icon;

    @Column(name = "number_of_drinks")
    private Long numberOfDrinks;

    protected AlbumDetails() {
    }
}
