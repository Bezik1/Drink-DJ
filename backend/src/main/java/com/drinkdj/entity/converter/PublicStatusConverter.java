package com.drinkdj.entity.converter;

import com.drinkdj.entity.enums.PublicStatus;
import jakarta.persistence.Converter;

@Converter(autoApply = true)
public class PublicStatusConverter extends LowercaseEnumConverter<PublicStatus>{
    public PublicStatusConverter() {
        super(PublicStatus.class);
    }
}
