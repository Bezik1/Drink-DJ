package com.drinkdj.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.time.LocalDateTime;
import lombok.Getter;
import org.hibernate.annotations.Generated;

@Entity
@Table(name = "passkey")
@Getter
public class Passkey {

    @Id
    @Column(name = "credential_identifier")
    private String credentialIdentifier;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_email", nullable = false, updatable = false)
    private User user;

    @Column(name = "public_key", nullable = false, updatable = false, length = 1000)
    private String publicKey;

    @Generated
    @Column(name = "date_of_creation", insertable = false, updatable = false)
    private LocalDateTime dateOfCreation;

    protected Passkey() {
    }

    public Passkey(User user, String credentialIdentifier, String publicKey) {
        this.user = user;
        this.credentialIdentifier = credentialIdentifier;
        this.publicKey = publicKey;
    }
}
