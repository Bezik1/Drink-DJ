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

import java.time.LocalDateTime;
import org.hibernate.annotations.Generated;

@Entity
@Table(name = "album_entry")
@Getter
public class AlbumEntry {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "album_entry_id")
    private Integer albumEntryId;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "album_id", nullable = false, updatable = false)
    private Album album;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "drink_id", nullable = false, updatable = false)
    private Drink drink;

    @Generated
    @Column(name = "date_of_adding", insertable = false, updatable = false)
    private LocalDateTime dateOfAdding;

    protected AlbumEntry() {
    }

    public AlbumEntry(Album album, Drink drink) {
        this.album = album;
        this.drink = drink;
    }
}
