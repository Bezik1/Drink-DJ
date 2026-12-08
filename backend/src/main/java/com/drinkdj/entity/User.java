package com.drinkdj.entity;

import java.time.LocalDateTime;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import org.hibernate.annotations.Generated;

@Entity
@Table(name = "\"user\"")
@Getter
public class User {
    @Id
    @Column(name = "email", length = 100)
    private String email;

    @Column(name = "username", nullable = false, length = 100)
    private String username;

    @Column(name = "password", nullable = false)
    private String password;

    @Column(name = "profile_image")
    private String profileImage;

    @Generated
    @Column(name = "date_of_account_creation", insertable = false, updatable = false)
    private LocalDateTime dayOfAccountCreation;

    protected User() {
    }

    public User(String username, String email, String passwordHash) {
        this.username = username;
        this.email = email;
        this.password = passwordHash;
    }

    public void changeUsername(String username) {
        this.username = username;
    }

    public void changeProfileImage(String profileImage) {
        this.profileImage = profileImage;
    }

    public void changePassword(String passwordHash) {
        this.password = passwordHash;
    }
}
