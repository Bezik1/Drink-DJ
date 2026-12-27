package com.drinkdj.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;

import com.drinkdj.entity.Album;

public interface AlbumRepository extends JpaRepository<Album, Integer> {

    List<Album> findAllByOwnerEmailOrderByKindAscNameAsc(String email);

    List<Album> findAllByOwnerEmailAndNameContainingIgnoreCaseOrderByKindAscNameAsc(String email, String name);
}