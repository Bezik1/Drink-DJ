package com.drinkdj.repository.view;

import com.drinkdj.entity.view.PublicAlbum;
import java.util.List;

public interface PublicAlbumRepository extends ReadOnlyRepository<PublicAlbum, Integer> {

    List<PublicAlbum> findAllByOrderByNameAsc();

    List<PublicAlbum> findAllByNameContainingIgnoreCaseOrderByNameAsc(String name);
}
