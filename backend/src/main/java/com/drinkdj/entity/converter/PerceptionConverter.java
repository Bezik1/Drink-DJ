package com.drinkdj.entity.converter;

import com.drinkdj.entity.enums.Perception;
import jakarta.persistence.Converter;

@Converter(autoApply = true)
public class PerceptionConverter extends LowercaseEnumConverter<Perception> {
    public PerceptionConverter() {
        super(Perception.class);
    }
}
