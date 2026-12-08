package com.drinkdj.entity.converter;

import com.drinkdj.entity.enums.AlbumKind;
import jakarta.persistence.Converter;

@Converter(autoApply = true)
public class AlbumKindConverter extends LowercaseEnumConverter<AlbumKind> {
    public AlbumKindConverter() {
        super(AlbumKind.class);
    }
}
