package com.drinkdj.service;

import com.drinkdj.dto.request.CreateAlbumRequest;
import com.drinkdj.dto.request.UpdateAlbumRequest;
import com.drinkdj.dto.response.AlbumResponse;
import com.drinkdj.dto.response.DrinkReferenceResponse;
import com.drinkdj.dto.response.PublicAlbumResponse;
import com.drinkdj.entity.Album;
import com.drinkdj.entity.AlbumEntry;
import com.drinkdj.entity.Drink;
import com.drinkdj.entity.User;
import com.drinkdj.entity.enums.PublicStatus;
import com.drinkdj.entity.view.AlbumDetails;
import com.drinkdj.entity.view.PublicAlbum;
import com.drinkdj.exception.ApiException;
import com.drinkdj.mapper.AlbumMapper;
import com.drinkdj.mapper.DrinkMapper;
import com.drinkdj.repository.AlbumEntryRepository;
import com.drinkdj.repository.AlbumRepository;
import com.drinkdj.repository.DrinkRepository;
import com.drinkdj.repository.UserRepository;
import com.drinkdj.repository.view.AlbumDetailsRepository;
import com.drinkdj.repository.view.PublicAlbumRepository;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class AlbumService {

    private final AlbumRepository albumRepository;
    private final AlbumEntryRepository albumEntryRepository;
    private final AlbumDetailsRepository albumDetailsRepository;
    private final PublicAlbumRepository publicAlbumRepository;
    private final DrinkRepository drinkRepository;
    private final UserRepository userRepository;
    private final AlbumMapper albumMapper;
    private final DrinkMapper drinkMapper;

    @Transactional(readOnly = true)
    public List<AlbumResponse> list(String email, String name) {
        List<Album> albums = name == null || name.isBlank()
                ? albumRepository.findAllByOwnerEmailOrderByKindAscNameAsc(email)
                : albumRepository.findAllByOwnerEmailAndNameContainingIgnoreCaseOrderByKindAscNameAsc(
                        email, name.trim());
        Map<Integer, AlbumDetails> details = albumDetailsRepository
                .findAllById(albums.stream().map(Album::getAlbumId).toList()).stream()
                .collect(Collectors.toMap(AlbumDetails::getAlbumId, Function.identity()));
        return albums.stream()
                .map(album -> albumMapper.toResponse(album, details.get(album.getAlbumId())))
                .toList();
    }

    @Transactional
    public AlbumResponse create(String email, CreateAlbumRequest request) {
        User owner = userRepository.findById(email).orElseThrow(() -> ApiException.notFound("User", email));
        Album album = albumRepository.save(
                Album.custom(owner, request.name().trim(), request.icon(), request.photo()));
        if (request.drinkIds() != null) {
            request.drinkIds().stream().distinct().forEach(drinkId -> addEntry(album, drinkId));
        }
        return flushAndRead(album);
    }

    @Transactional
    public AlbumResponse update(String email, Integer albumId, UpdateAlbumRequest request) {
        Album album = requireOwnedAlbum(email, albumId);
        if (request.name() != null) {
            album.rename(request.name().trim());
        }
        if (request.icon() != null) {
            album.changeIcon(request.icon().isBlank() ? null : request.icon());
        }
        if (request.photo() != null) {
            album.changePhoto(request.photo().isBlank() ? null : request.photo());
        }
        return flushAndRead(album);
    }

    @Transactional
    public AlbumResponse changePublicStatus(String email, Integer albumId, PublicStatus publicStatus) {
        Album album = requireOwnedAlbum(email, albumId);
        album.changePublicStatus(publicStatus);
        return flushAndRead(album);
    }

    @Transactional
    public void delete(String email, Integer albumId) {
        albumRepository.delete(requireOwnedAlbum(email, albumId));
    }

    @Transactional(readOnly = true)
    public List<DrinkReferenceResponse> drinks(String email, Integer albumId) {
        requireOwnedAlbum(email, albumId);
        return albumEntryRepository.findDrinksInAlbum(albumId).stream().map(drinkMapper::toReference).toList();
    }

    @Transactional
    public void addDrink(String email, Integer albumId, Integer drinkId) {
        addEntry(requireOwnedAlbum(email, albumId), drinkId);
    }

    @Transactional
    public void removeDrink(String email, Integer albumId, Integer drinkId) {
        requireOwnedAlbum(email, albumId);
        if (albumEntryRepository.deleteByAlbumAlbumIdAndDrinkDrinkId(albumId, drinkId) == 0) {
            throw ApiException.notFound("Drink in album", drinkId);
        }
    }

    @Transactional(readOnly = true)
    public List<PublicAlbumResponse> listPublic(String name) {
        List<PublicAlbum> albums = name == null || name.isBlank()
                ? publicAlbumRepository.findAllByOrderByNameAsc()
                : publicAlbumRepository.findAllByNameContainingIgnoreCaseOrderByNameAsc(name.trim());
        return albums.stream().map(albumMapper::toResponse).toList();
    }

    @Transactional(readOnly = true)
    public List<DrinkReferenceResponse> publicDrinks(Integer albumId) {
        if (!publicAlbumRepository.existsById(albumId)) {
            throw ApiException.notFound("Public album", albumId);
        }
        return drinkRepository.findAllInPublicAlbum(albumId).stream().map(drinkMapper::toReference).toList();
    }

    private void addEntry(Album album, Integer drinkId) {
        Drink drink = drinkRepository.findById(drinkId)
                .orElseThrow(() -> ApiException.notFound("Drink", drinkId));
        if (!albumEntryRepository.existsByAlbumAlbumIdAndDrinkDrinkId(album.getAlbumId(), drinkId)) {
            albumEntryRepository.save(new AlbumEntry(album, drink));
        }
    }

    private AlbumResponse flushAndRead(Album album) {
        albumRepository.flush();
        AlbumDetails details = albumDetailsRepository.findById(album.getAlbumId())
                .orElseThrow(() -> ApiException.notFound("Album", album.getAlbumId()));
        return albumMapper.toResponse(album, details);
    }

    private Album requireOwnedAlbum(String email, Integer albumId) {
        return albumRepository.findById(albumId)
                .filter(album -> album.isOwnedBy(email))
                .orElseThrow(() -> ApiException.notFound("Album", albumId));
    }
}
