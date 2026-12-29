package com.drinkdj.entity;

import com.drinkdj.entity.enums.AlbumKind;
import com.drinkdj.entity.enums.PublicStatus;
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
@Table(name = "album")
@Getter
public class Album {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "album_id")
    private Integer albumId;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_email", nullable = false, updatable = false)
    private User owner;

    @Column(name = "name", nullable = false, length = 100)
    private String name;

    @Column(name = "icon")
    private String icon;

    @Column(name = "photo")
    private String photo;

    @Column(name = "kind", nullable = false, updatable = false, columnDefinition = "album_kind")
    @ColumnTransformer(write = "CAST(? AS album_kind)")
    private AlbumKind kind;

    @Column(name = "public_status", nullable = false, columnDefinition = "public_status")
    @ColumnTransformer(write = "CAST(? AS public_status)")
    private PublicStatus publicStatus;

    @Generated
    @Column(name = "date_of_creation", insertable = false, updatable = false)
    private LocalDateTime dateOfCreation;

    protected Album() {
    }

    public static Album custom(User owner, String name, String icon, String photo) {
        Album album = new Album();
        album.owner = owner;
        album.name = name;
        album.icon = icon;
        album.photo = photo;
        album.kind = AlbumKind.CUSTOM;
        album.publicStatus = PublicStatus.PRIVATE;
        return album;
    }

    public boolean isOwnedBy(String email) {
        return owner.getEmail().equals(email);
    }

    public void rename(String name) {
        this.name = name;
    }

    public void changeIcon(String icon) {
        this.icon = icon;
    }

    public void changePhoto(String photo) {
        this.photo = photo;
    }

    public void changePublicStatus(PublicStatus publicStatus) {
        this.publicStatus = publicStatus;
    }
}
