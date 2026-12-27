package com.drinkdj.entity.view;

import com.drinkdj.entity.enums.AlbumKind;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;

import org.hibernate.annotations.Immutable;

@Entity
@Immutable
@Getter
@Table(name = "public_album")
public class PublicAlbum {

    @Id
    @Column(name = "album_id")
    private Integer albumId;

    @Column(name = "name")
    private String name;

    @Column(name = "icon")
    private String icon;

    @Column(name = "photo")
    private String photo;

    @Column(name = "kind", columnDefinition = "album_kind")
    private AlbumKind kind;

    @Column(name = "number_of_drinks")
    private Long numberOfDrinks;

    @Column(name = "username")
    private String username;

    protected PublicAlbum() {
    }
}
