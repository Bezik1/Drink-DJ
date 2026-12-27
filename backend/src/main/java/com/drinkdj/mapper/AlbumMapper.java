package com.drinkdj.mapper;

import com.drinkdj.dto.response.AlbumResponse;
import com.drinkdj.dto.response.PublicAlbumResponse;
import com.drinkdj.entity.Album;
import com.drinkdj.entity.view.AlbumDetails;
import com.drinkdj.entity.view.PublicAlbum;
import org.springframework.stereotype.Component;

@Component
public class AlbumMapper {

    public AlbumResponse toResponse(Album album, AlbumDetails details) {
        return new AlbumResponse(album.getAlbumId(), album.getName(), details.getIcon(), album.getPhoto(),
                album.getKind(), album.getPublicStatus(), details.getNumberOfDrinks());
    }

    public PublicAlbumResponse toResponse(PublicAlbum album) {
        return new PublicAlbumResponse(album.getAlbumId(), album.getName(), album.getIcon(), album.getPhoto(),
                album.getKind(), album.getNumberOfDrinks(), album.getUsername());
    }
}
