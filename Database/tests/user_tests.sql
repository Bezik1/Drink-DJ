CALL tests.prc_start_tests();


-- Purpose: 	 Acceptance Test of User.email.
-- Description:  Insert a new User, with a unique email, a username and a
--				 password, together with its Flavour_Preferences and its
--				 favourites, to_check_out and your_drinks Albums, in one
--				 transaction. The test passes, when the database accepts it.
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Acceptance Test',
	'Insert a new User, with a unique email, a username and a password, together with its Flavour_Preferences and its favourites, to_check_out and your_drinks Albums, in one transaction.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		CALL tests.prc_complete_user('dawid@example.com', 99, 99);
	$test$
);


-- Purpose: 	 Rejection Test of User.email.
-- Description:  Insert a new User, with an email, that is already in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains pk_user.
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Rejection Test',
	'Insert a new User, with an email, that is already in the database.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('ania@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);
	$test$,
	'pk_user'
);


-- Purpose: 	 Rejection Test of User.email.
-- Description:  Insert a new User, with a blank email. The test passes, when
--				 the database refuses it with an error, that contains column
--				 "email" of relation "user".
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Rejection Test',
	'Insert a new User, with a blank email.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES (NULL, 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);
	$test$,
	'column "email" of relation "user"'
);


-- Purpose: 	 Rejection Test of User.email.
-- Description:  Insert a new User, with the email dawid.example.com. The test
--				 passes, when the database refuses it with an error, that
--				 contains check_email.
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Rejection Test',
	'Insert a new User, with the email dawid.example.com.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid.example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);
	$test$,
	'check_email'
);


-- Purpose: 	 Acceptance Test of User.username.
-- Description:  Insert two Users, with different usernames. The test passes,
--				 when the database accepts it.
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Acceptance Test',
	'Insert two Users, with different usernames.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		CALL tests.prc_complete_user('dawid@example.com', 99, 99);

		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('ewa@example.com', 'ewa', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		CALL tests.prc_complete_user('ewa@example.com', 98, 95);
	$test$
);


-- Purpose: 	 Acceptance Test of User.username.
-- Description:  Log in with the email and with the username of the same User.
--				 The test passes, when the database accepts it and its
--				 assertions hold.
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Acceptance Test',
	'Log in with the email and with the username of the same User.',
	$test$
		SELECT tests.fn_assert(
				(
					SELECT u.email FROM "user" u
					WHERE u.email = 'ania@example.com' OR u.username = 'ania@example.com'
				) = 'ania@example.com',
			'the login with the email finds the User'
		);

		SELECT tests.fn_assert(
				(
					SELECT u.email FROM "user" u
					WHERE u.email = 'ania' OR u.username = 'ania'
				) = 'ania@example.com',
			'the login with the username finds the User'
		);
	$test$
);


-- Purpose: 	 Rejection Test of User.username.
-- Description:  Insert a new User, with a username, that is already in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains unique_user_username.
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Rejection Test',
	'Insert a new User, with a username, that is already in the database.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'ania', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);
	$test$,
	'unique_user_username'
);


-- Purpose: 	 Rejection Test of User.username.
-- Description:  Insert a new User, with a blank username. The test passes,
--				 when the database refuses it with an error, that contains
--				 column "username" of relation "user".
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Rejection Test',
	'Insert a new User, with a blank username.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', NULL, '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);
	$test$,
	'column "username" of relation "user"'
);


-- Purpose: 	 Rejection Test of User.username.
-- Description:  Insert a new User, with a username of only spaces. The test
--				 passes, when the database refuses it with an error, that
--				 contains check_username.
-- Requirements: R01, R02
CALL tests.prc_run_test(
	'R01, R02',
	'Rejection Test',
	'Insert a new User, with a username of only spaces.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', '   ', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);
	$test$,
	'check_username'
);


-- Purpose: 	 Acceptance Test of User.profile_image,
--				 User.date_of_account_creation.
-- Description:  Insert a new User, with only an email, a username and a
--				 password, after which it has no profile_image and its
--				 date_of_account_creation is set. The test passes, when the
--				 database accepts it and its assertions hold.
-- Requirements: R01, R03
CALL tests.prc_run_test(
	'R01, R03',
	'Acceptance Test',
	'Insert a new User, with only an email, a username and a password, after which it has no profile_image and its date_of_account_creation is set.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		CALL tests.prc_complete_user('dawid@example.com', 99, 99);

		SELECT tests.fn_assert(
				(
					SELECT u.profile_image IS NULL AND u.date_of_account_creation IS NOT NULL
					FROM "user" u
					WHERE u.email = 'dawid@example.com'
				),
			'the User has no profile_image and has the date_of_account_creation'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of User.profile_image,
--				 User.date_of_account_creation.
-- Description:  Update the profile_image of a User, that has none. The test
--				 passes, when the database accepts it.
-- Requirements: R01, R03
CALL tests.prc_run_test(
	'R01, R03',
	'Acceptance Test',
	'Update the profile_image of a User, that has none.',
	$test$
		UPDATE "user"
		SET profile_image = 'https://example.com/celina.png'
		WHERE email = 'celina@example.com';
	$test$
);


-- Purpose: 	 Rejection Test of User.profile_image,
--				 User.date_of_account_creation.
-- Description:  Insert a new User, with a blank date_of_account_creation. The
--				 test passes, when the database refuses it with an error, that
--				 contains column "date_of_account_creation" of relation "user".
-- Requirements: R01, R03
CALL tests.prc_run_test(
	'R01, R03',
	'Rejection Test',
	'Insert a new User, with a blank date_of_account_creation.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image, date_of_account_creation)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL, NULL);
	$test$,
	'column "date_of_account_creation" of relation "user"'
);


-- Purpose: 	 Acceptance Test of User.password.
-- Description:  Insert a new User, with a bcrypt hash with cost 12 as
--				 password. The test passes, when the database accepts it.
-- Requirements: R01, R54
CALL tests.prc_run_test(
	'R01, R54',
	'Acceptance Test',
	'Insert a new User, with a bcrypt hash with cost 12 as password.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		CALL tests.prc_complete_user('dawid@example.com', 99, 99);
	$test$
);


-- Purpose: 	 Rejection Test of User.password.
-- Description:  Insert a new User, with the plain text password secret123. The
--				 test passes, when the database refuses it with an error, that
--				 contains check_password.
-- Requirements: R01, R54
CALL tests.prc_run_test(
	'R01, R54',
	'Rejection Test',
	'Insert a new User, with the plain text password secret123.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', 'secret123', NULL);
	$test$,
	'check_password'
);


-- Purpose: 	 Rejection Test of User.password.
-- Description:  Insert a new User, with a bcrypt hash with cost 03 as
--				 password. The test passes, when the database refuses it with
--				 an error, that contains check_password.
-- Requirements: R01, R54
CALL tests.prc_run_test(
	'R01, R54',
	'Rejection Test',
	'Insert a new User, with a bcrypt hash with cost 03 as password.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$03$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);
	$test$,
	'check_password'
);


-- Purpose: 	 Rejection Test of User.password.
-- Description:  Insert a new User, with a blank password. The test passes,
--				 when the database refuses it with an error, that contains
--				 column "password" of relation "user".
-- Requirements: R01, R54
CALL tests.prc_run_test(
	'R01, R54',
	'Rejection Test',
	'Insert a new User, with a blank password.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', NULL, NULL);
	$test$,
	'column "password" of relation "user"'
);


-- Purpose: 	 Acceptance Test of Passkey.credential_identifier,
--				 Passkey.user_email, Passkey.public_key.
-- Description:  Insert a new Passkey, with a unique credential_identifier, the
--				 user_email of an existing User and a public_key. The test
--				 passes, when the database accepts it.
-- Requirements: R04, R05, R54
CALL tests.prc_run_test(
	'R04, R05, R54',
	'Acceptance Test',
	'Insert a new Passkey, with a unique credential_identifier, the user_email of an existing User and a public_key.',
	$test$
		INSERT INTO passkey (credential_identifier, user_email, public_key)
		VALUES ('credential-celina-iphone', 'celina@example.com', 'pQECAyYgASFYIK8sV2mQ0tB4Hc1Xy7Zw');
	$test$
);


-- Purpose: 	 Acceptance Test of Passkey.credential_identifier,
--				 Passkey.user_email, Passkey.public_key.
-- Description:  Insert a second Passkey of a User, that already has one. The
--				 test passes, when the database accepts it.
-- Requirements: R04, R05, R54
CALL tests.prc_run_test(
	'R04, R05, R54',
	'Acceptance Test',
	'Insert a second Passkey of a User, that already has one.',
	$test$
		INSERT INTO passkey (credential_identifier, user_email, public_key)
		VALUES ('credential-ania-ipad', 'ania@example.com', 'pQECAyYgASFYIF3kQ9nWm2Lr7Tx5Bc0V');
	$test$
);


-- Purpose: 	 Rejection Test of Passkey.credential_identifier,
--				 Passkey.user_email, Passkey.public_key.
-- Description:  Insert a new Passkey, with a credential_identifier, that is
--				 already in the database. The test passes, when the database
--				 refuses it with an error, that contains pk_passkey.
-- Requirements: R04, R05, R54
CALL tests.prc_run_test(
	'R04, R05, R54',
	'Rejection Test',
	'Insert a new Passkey, with a credential_identifier, that is already in the database.',
	$test$
		INSERT INTO passkey (credential_identifier, user_email, public_key)
		VALUES ('credential-ania-iphone', 'celina@example.com', 'pQECAyYgASFYIK8sV2mQ0tB4Hc1Xy7Zw');
	$test$,
	'pk_passkey'
);


-- Purpose: 	 Rejection Test of Passkey.credential_identifier,
--				 Passkey.user_email, Passkey.public_key.
-- Description:  Insert a new Passkey, with a user_email, that is not in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains fk_passkey_to_user.
-- Requirements: R04, R05, R54
CALL tests.prc_run_test(
	'R04, R05, R54',
	'Rejection Test',
	'Insert a new Passkey, with a user_email, that is not in the database.',
	$test$
		INSERT INTO passkey (credential_identifier, user_email, public_key)
		VALUES ('credential-nobody-iphone', 'nobody@example.com', 'pQECAyYgASFYIK8sV2mQ0tB4Hc1Xy7Zw');
	$test$,
	'fk_passkey_to_user'
);


-- Purpose: 	 Rejection Test of Passkey.credential_identifier,
--				 Passkey.user_email, Passkey.public_key.
-- Description:  Insert a new Passkey, with a blank public_key. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "public_key" of relation "passkey".
-- Requirements: R04, R05, R54
CALL tests.prc_run_test(
	'R04, R05, R54',
	'Rejection Test',
	'Insert a new Passkey, with a blank public_key.',
	$test$
		INSERT INTO passkey (credential_identifier, user_email, public_key)
		VALUES ('credential-celina-iphone', 'celina@example.com', NULL);
	$test$,
	'column "public_key" of relation "passkey"'
);


-- Purpose: 	 Rejection Test of Passkey.credential_identifier,
--				 Passkey.user_email, Passkey.public_key.
-- Description:  Insert a new Passkey, with an empty public_key. The test
--				 passes, when the database refuses it with an error, that
--				 contains check_public_key.
-- Requirements: R04, R05, R54
CALL tests.prc_run_test(
	'R04, R05, R54',
	'Rejection Test',
	'Insert a new Passkey, with an empty public_key.',
	$test$
		INSERT INTO passkey (credential_identifier, user_email, public_key)
		VALUES ('credential-celina-iphone', 'celina@example.com', '');
	$test$,
	'check_public_key'
);


-- Purpose: 	 Acceptance Test of Flavour_Preferences.strength,
--				 Flavour_Preferences.sweetness ... fizziness.
-- Description:  Update the Flavour_Preferences of a User to strength 0 and
--				 every flavour 0, and then to strength 1 and every flavour 10.
--				 The test passes, when the database accepts it.
-- Requirements: R19, R32
CALL tests.prc_run_test(
	'R19, R32',
	'Acceptance Test',
	'Update the Flavour_Preferences of a User to strength 0 and every flavour 0, and then to strength 1 and every flavour 10.',
	$test$
		UPDATE flavour_preferences
		SET strength = 0, sweetness = 0, sourness = 0, spiciness = 0, bitterness = 0,
			fruitiness = 0, herbalness = 0, smokiness = 0, fizziness = 0
		WHERE user_email = 'ania@example.com';

		UPDATE flavour_preferences
		SET strength = 1, sweetness = 10, sourness = 10, spiciness = 10, bitterness = 10,
			fruitiness = 10, herbalness = 10, smokiness = 10, fizziness = 10
		WHERE user_email = 'ania@example.com';
	$test$
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.strength,
--				 Flavour_Preferences.sweetness ... fizziness.
-- Description:  Update the Flavour_Preferences of a User to strength 1.5. The
--				 test passes, when the database refuses it with an error, that
--				 contains check_strength.
-- Requirements: R19, R32
CALL tests.prc_run_test(
	'R19, R32',
	'Rejection Test',
	'Update the Flavour_Preferences of a User to strength 1.5.',
	$test$
		UPDATE flavour_preferences
		SET strength = 1.5
		WHERE user_email = 'ania@example.com';
	$test$,
	'check_strength'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.strength,
--				 Flavour_Preferences.sweetness ... fizziness.
-- Description:  Update the Flavour_Preferences of a User to strength -0.1. The
--				 test passes, when the database refuses it with an error, that
--				 contains check_strength.
-- Requirements: R19, R32
CALL tests.prc_run_test(
	'R19, R32',
	'Rejection Test',
	'Update the Flavour_Preferences of a User to strength -0.1.',
	$test$
		UPDATE flavour_preferences
		SET strength = -0.1
		WHERE user_email = 'ania@example.com';
	$test$,
	'check_strength'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.strength,
--				 Flavour_Preferences.sweetness ... fizziness.
-- Description:  Update the Flavour_Preferences of a User to sweetness 11. The
--				 test passes, when the database refuses it with an error, that
--				 contains check_flavour_levels.
-- Requirements: R19, R32
CALL tests.prc_run_test(
	'R19, R32',
	'Rejection Test',
	'Update the Flavour_Preferences of a User to sweetness 11.',
	$test$
		UPDATE flavour_preferences
		SET sweetness = 11
		WHERE user_email = 'ania@example.com';
	$test$,
	'check_flavour_levels'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.strength,
--				 Flavour_Preferences.sweetness ... fizziness.
-- Description:  Update the Flavour_Preferences of a User to bitterness -1. The
--				 test passes, when the database refuses it with an error, that
--				 contains check_flavour_levels.
-- Requirements: R19, R32
CALL tests.prc_run_test(
	'R19, R32',
	'Rejection Test',
	'Update the Flavour_Preferences of a User to bitterness -1.',
	$test$
		UPDATE flavour_preferences
		SET bitterness = -1
		WHERE user_email = 'ania@example.com';
	$test$,
	'check_flavour_levels'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.strength,
--				 Flavour_Preferences.sweetness ... fizziness.
-- Description:  Update the Flavour_Preferences of a User to a blank fizziness.
--				 The test passes, when the database refuses it with an error,
--				 that contains column "fizziness" of relation
--				 "flavour_preferences".
-- Requirements: R19, R32
CALL tests.prc_run_test(
	'R19, R32',
	'Rejection Test',
	'Update the Flavour_Preferences of a User to a blank fizziness.',
	$test$
		UPDATE flavour_preferences
		SET fizziness = NULL
		WHERE user_email = 'ania@example.com';
	$test$,
	'column "fizziness" of relation "flavour_preferences"'
);


-- Purpose: 	 Acceptance Test of Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Delete the Flavour_Preferences of a User and insert new ones
--				 for the User in the same transaction. The test passes, when
--				 the database accepts it.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Acceptance Test',
	'Delete the Flavour_Preferences of a User and insert new ones for the User in the same transaction.',
	$test$
		DELETE FROM flavour_preferences
		WHERE user_email = 'ania@example.com';

		INSERT INTO flavour_preferences (flavour_preferences_id, user_email, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 'ania@example.com', 0.200, 4, 4, 1, 3, 5, 6, 1, 4);
	$test$
);


-- Purpose: 	 Acceptance Test of Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Delete a Drink_Version, after which its Flavour_Preferences
--				 are deleted too. The test passes, when the database accepts it
--				 and its assertions hold.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Acceptance Test',
	'Delete a Drink_Version, after which its Flavour_Preferences are deleted too.',
	$test$
		DELETE FROM drink_version
		WHERE drink_version_id = 2;

		SELECT tests.fn_assert(
				NOT EXISTS (
					SELECT 1 FROM flavour_preferences fp
					WHERE fp.drink_version_id = 2
				),
			'the Flavour_Preferences are deleted'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert second Flavour_Preferences of a User. The test passes,
--				 when the database refuses it with an error, that contains
--				 unique_flavour_preferences_user.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Insert second Flavour_Preferences of a User.',
	$test$
		INSERT INTO flavour_preferences (flavour_preferences_id, user_email, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 'ania@example.com', 0.200, 4, 4, 1, 3, 5, 6, 1, 4);
	$test$,
	'unique_flavour_preferences_user'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert second Flavour_Preferences of a Drink_Version. The test
--				 passes, when the database refuses it with an error, that
--				 contains unique_flavour_preferences_drink_version.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Insert second Flavour_Preferences of a Drink_Version.',
	$test$
		INSERT INTO flavour_preferences (flavour_preferences_id, drink_version_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 1, 0.200, 4, 4, 1, 3, 5, 6, 1, 4);
	$test$,
	'unique_flavour_preferences_drink_version'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert new Flavour_Preferences, with both a user_email and a
--				 drink_version_id. The test passes, when the database refuses
--				 it with an error, that contains
--				 check_flavour_preferences_owner.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Insert new Flavour_Preferences, with both a user_email and a drink_version_id.',
	$test$
		INSERT INTO flavour_preferences (flavour_preferences_id, user_email, drink_version_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 'ania@example.com', 1, 0.200, 4, 4, 1, 3, 5, 6, 1, 4);
	$test$,
	'check_flavour_preferences_owner'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert new Flavour_Preferences, without a user_email and a
--				 drink_version_id. The test passes, when the database refuses
--				 it with an error, that contains
--				 check_flavour_preferences_owner.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Insert new Flavour_Preferences, without a user_email and a drink_version_id.',
	$test$
		INSERT INTO flavour_preferences (flavour_preferences_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 0.200, 4, 4, 1, 3, 5, 6, 1, 4);
	$test$,
	'check_flavour_preferences_owner'
);


-- Purpose: 	 Rejection Test of Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert new Flavour_Preferences, with a user_email, that is not
--				 in the database. The test passes, when the database refuses it
--				 with an error, that contains fk_flavour_preferences_to_user.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Insert new Flavour_Preferences, with a user_email, that is not in the database.',
	$test$
		INSERT INTO flavour_preferences (flavour_preferences_id, user_email, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 'nobody@example.com', 0.200, 4, 4, 1, 3, 5, 6, 1, 4);
	$test$,
	'fk_flavour_preferences_to_user'
);


-- Purpose: 	 Acceptance Test of User.email, Drink_Version.drink_version_id,
--				 Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert a new User together with its Flavour_Preferences in one
--				 transaction. The test passes, when the database accepts it.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Acceptance Test',
	'Insert a new User together with its Flavour_Preferences in one transaction.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		CALL tests.prc_complete_user('dawid@example.com', 99, 99);
	$test$
);


-- Purpose: 	 Acceptance Test of User.email, Drink_Version.drink_version_id,
--				 Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert a new Drink_Version together with its
--				 Flavour_Preferences in one transaction. The test passes, when
--				 the database accepts it.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Acceptance Test',
	'Insert a new Drink_Version together with its Flavour_Preferences in one transaction.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Rejection Test of User.email, Drink_Version.drink_version_id,
--				 Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert a new User without Flavour_Preferences and commit the
--				 transaction. The test passes, when the database refuses it
--				 with an error, that contains must prefer exactly one flavour
--				 preferences.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Insert a new User without Flavour_Preferences and commit the transaction.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		INSERT INTO album (album_id, user_email, name, kind)
		VALUES
			(99, 'dawid@example.com', 'Favourites', 'favourites'),
			(100, 'dawid@example.com', 'To Check Out', 'to_check_out'),
			(101, 'dawid@example.com', 'Your Drinks', 'your_drinks');
	$test$,
	'must prefer exactly one flavour preferences'
);


-- Purpose: 	 Rejection Test of User.email, Drink_Version.drink_version_id,
--				 Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Insert a new Drink_Version without Flavour_Preferences and
--				 commit the transaction. The test passes, when the database
--				 refuses it with an error, that contains must prefer exactly
--				 one flavour preferences.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Insert a new Drink_Version without Flavour_Preferences and commit the transaction.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (99, 99, 'White Rum', 40);
	$test$,
	'must prefer exactly one flavour preferences'
);


-- Purpose: 	 Rejection Test of User.email, Drink_Version.drink_version_id,
--				 Flavour_Preferences.user_email,
--				 Flavour_Preferences.drink_version_id.
-- Description:  Delete the Flavour_Preferences of a User and commit the
--				 transaction. The test passes, when the database refuses it
--				 with an error, that contains must prefer exactly one flavour
--				 preferences.
-- Requirements: R33, R34
CALL tests.prc_run_test(
	'R33, R34',
	'Rejection Test',
	'Delete the Flavour_Preferences of a User and commit the transaction.',
	$test$
		DELETE FROM flavour_preferences
		WHERE user_email = 'bartek@example.com';
	$test$,
	'must prefer exactly one flavour preferences'
);


-- Purpose: 	 Acceptance Test of Passkey.user_email,
--				 Flavour_Preferences.user_email, Review.user_email,
--				 Like.user_email, Album.user_email, Drink_Version.author_email.
-- Description:  Delete a User, after which its Passkeys, Flavour_Preferences,
--				 Reviews, Likes and Albums are deleted too, and its
--				 Drink_Versions remain without an author. The test passes, when
--				 the database accepts it and its assertions hold.
-- Requirements: R53
CALL tests.prc_run_test(
	'R53',
	'Acceptance Test',
	'Delete a User, after which its Passkeys, Flavour_Preferences, Reviews, Likes and Albums are deleted too, and its Drink_Versions remain without an author.',
	$test$
		DELETE FROM "user"
		WHERE email = 'ania@example.com';

		SELECT tests.fn_assert(
				NOT EXISTS (SELECT 1 FROM passkey WHERE user_email = 'ania@example.com')
				AND NOT EXISTS (SELECT 1 FROM flavour_preferences WHERE user_email = 'ania@example.com')
				AND NOT EXISTS (SELECT 1 FROM review WHERE user_email = 'ania@example.com')
				AND NOT EXISTS (SELECT 1 FROM "like" WHERE user_email = 'ania@example.com')
				AND NOT EXISTS (SELECT 1 FROM album WHERE user_email = 'ania@example.com'),
			'the data of the User is deleted'
		);

		SELECT tests.fn_assert(
				(
					SELECT dv.author_email IS NULL FROM drink_version dv
					WHERE dv.drink_version_id = 1
				),
			'the Drink_Version remains without an author'
		);
	$test$
);


SELECT
	requirements,
	test_kind,
	description,
	CASE WHEN passed THEN 'PASSED' ELSE 'FAILED' END	AS result,
	error_message
FROM test_result
ORDER BY passed, test_number;
