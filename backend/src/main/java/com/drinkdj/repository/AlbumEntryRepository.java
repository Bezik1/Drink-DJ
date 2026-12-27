package com.drinkdj.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.drinkdj.entity.AlbumEntry;
import com.drinkdj.entity.Drink;

public interface AlbumEntryRepository extends JpaRepository<AlbumEntry, Integer> {

    boolean existsByAlbumAlbumIdAndDrinkDrinkId(Integer albumId, Integer drinkId);

    long deleteByAlbumAlbumIdAndDrinkDrinkId(Integer albumId, Integer drinkId);

    @Query("SELECT e.drink FROM AlbumEntry e WHERE e.album.albumId = :albumId ORDER BY e.dateOfAdding")
    List<Drink> findDrinksInAlbum(@Param("albumId") Integer albumId);
}