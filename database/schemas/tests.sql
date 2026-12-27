CREATE SCHEMA tests;


CREATE FUNCTION tests.assert (
	given_condition		boolean,
	given_message		varchar
)
RETURNS void AS $assert$
BEGIN
	IF given_condition IS NOT TRUE THEN
		RAISE EXCEPTION 'Assertion failed: %!', given_message;
	END IF;
END;
$assert$ LANGUAGE plpgsql;


CREATE PROCEDURE tests.prc_complete_user (
	given_email						varchar,
	given_flavour_preferences_id	integer,
	given_first_album_id			integer
)
AS $prc_complete_user$
BEGIN
	INSERT INTO flavour_preferences (flavour_preferences_id, user_email, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
	VALUES (given_flavour_preferences_id, given_email, 0.100, 5, 5, 0, 2, 5, 3, 0, 5);

	INSERT INTO album (album_id, user_email, name, kind)
	VALUES
		(given_first_album_id, given_email, 'Favourites', 'favourites'),
		(given_first_album_id + 1, given_email, 'To Check Out', 'to_check_out'),
		(given_first_album_id + 2, given_email, 'Your Drinks', 'your_drinks');
END;
$prc_complete_user$ LANGUAGE plpgsql;


CREATE PROCEDURE tests.prc_complete_drink_version (
	given_drink_version_id	integer,
	given_ingredient_name	varchar		DEFAULT 'White Rum',
	given_amount			integer		DEFAULT 40
)
AS $prc_complete_drink_version$
BEGIN
	INSERT INTO version_ingredient (drink_version_id, ingredient_name, amount)
	VALUES (given_drink_version_id, given_ingredient_name, given_amount);

	INSERT INTO flavour_preferences (drink_version_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
	VALUES (given_drink_version_id, 0.100, 5, 5, 0, 2, 5, 3, 0, 5);
END;
$prc_complete_drink_version$ LANGUAGE plpgsql;


-- Sequences are not rolled back with a test, so the counters are moved both
-- before and after the test data, to give every test the same generated ids.
CREATE PROCEDURE tests.prc_move_id_counters ()
AS $prc_move_id_counters$
DECLARE
	id_table	varchar;
	id_column	varchar;
BEGIN
	FOR id_table, id_column IN
		SELECT * FROM (VALUES
			('drink', 'drink_id'),
			('drink_version', 'drink_version_id'),
			('flavour_preferences', 'flavour_preferences_id'),
			('ingredient_pair', 'ingredient_pair_id'),
			('version_ingredient', 'version_ingredient_id'),
			('review', 'review_id'),
			('like', 'like_id'),
			('album', 'album_id'),
			('album_entry', 'album_entry_id')
		) AS id_columns
	LOOP
		EXECUTE format(
			'SELECT setval(pg_get_serial_sequence(%L, %L), (SELECT COALESCE(MAX(%I), 0) + 1 FROM %I), false)',
			quote_ident(id_table), id_column, id_column, id_table
		);
	END LOOP;
END;
$prc_move_id_counters$ LANGUAGE plpgsql;


CREATE PROCEDURE tests.prc_load_test_data ()
AS $prc_load_test_data$
BEGIN
	CALL tests.prc_move_id_counters();

	INSERT INTO "user" (email, username, password, profile_image, date_of_account_creation)
	VALUES
		('ania@example.com', 'ania', '$2y$12$BpI25wMMvHm9gpM4sJW38eE3kv7ikNyGMBYkOpsLlyrW6pL7nh3y2', 'https://example.com/ania.png', '2026-10-01 10:00:00'),
		('bartek@example.com', 'bartek', '$2y$12$41x0xfC0a/OVPL1sreLaYeTfsxssNK9hcfJZVITMbL19mWICecbyq', 'https://example.com/bartek.png', '2026-10-02 11:00:00'),
		('celina@example.com', 'celina', '$2y$12$gMj2S9WJ3EueHhx7p/yRregpJqZhO6vYIRAH/w3eVp8aUVe5M82iq', NULL, '2026-10-03 12:00:00');

	INSERT INTO passkey (credential_identifier, user_email, public_key, date_of_creation)
	VALUES
		('credential-ania-iphone', 'ania@example.com', 'pQECAyYgASFYIAbS1Wc0BHTYDJmRTVN0', '2026-10-01 10:05:00'),
		('credential-bartek-iphone', 'bartek@example.com', 'pQECAyYgASFYIHmV4kJ2WQ5sMB91Hc8E', '2026-10-02 11:05:00');

	INSERT INTO flavour_preferences (flavour_preferences_id, user_email, drink_version_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
	VALUES
		(1, 'ania@example.com', NULL, 0.150, 5, 5, 1, 2, 6, 5, 0, 6),
		(2, 'bartek@example.com', NULL, 0.250, 2, 4, 2, 4, 3, 6, 1, 5),
		(3, 'celina@example.com', NULL, 0.000, 6, 6, 0, 1, 7, 4, 0, 7);

	INSERT INTO album (album_id, user_email, name, icon, photo, kind, public_status, date_of_creation)
	VALUES
		(1, 'ania@example.com', 'Favourites', 'heart', NULL, 'favourites', 'private', '2026-10-01 10:00:00'),
		(2, 'ania@example.com', 'To Check Out', 'bookmark', NULL, 'to_check_out', 'private', '2026-10-01 10:00:00'),
		(3, 'ania@example.com', 'Your Drinks', 'glass', NULL, 'your_drinks', 'private', '2026-10-01 10:00:00'),
		(4, 'bartek@example.com', 'Favourites', 'heart', NULL, 'favourites', 'private', '2026-10-02 11:00:00'),
		(5, 'bartek@example.com', 'To Check Out', 'bookmark', NULL, 'to_check_out', 'private', '2026-10-02 11:00:00'),
		(6, 'bartek@example.com', 'Your Drinks', 'glass', NULL, 'your_drinks', 'private', '2026-10-02 11:00:00'),
		(7, 'celina@example.com', 'Favourites', 'heart', NULL, 'favourites', 'private', '2026-10-03 12:00:00'),
		(8, 'celina@example.com', 'To Check Out', 'bookmark', NULL, 'to_check_out', 'private', '2026-10-03 12:00:00'),
		(9, 'celina@example.com', 'Your Drinks', 'glass', NULL, 'your_drinks', 'private', '2026-10-03 12:00:00'),
		(10, 'ania@example.com', 'Summer Drinks', 'sun', 'https://example.com/summer.png', 'custom', 'private', '2026-11-01 09:00:00'),
		(11, 'celina@example.com', 'Party', NULL, NULL, 'custom', 'private', '2026-11-02 09:00:00');

	UPDATE album SET public_status = 'public'
	WHERE album_id = 10;

	INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
	VALUES
		('Vodka', 0.400, 0, 0, 1, 1, 0, 0, 0, 0, 6, 'liquid', 25.5, 30.0, 60.0),
		('Gin', 0.400, 0, 0, 1, 2, 0, 8, 0, 0, 6, 'liquid', 30.0, 45.0, 60.0),
		('White Rum', 0.375, 3, 0, 1, 0, 1, 0, 0, 0, 5, 'liquid', 30.0, 45.0, 60.0),
		('Lime Juice', 0.000, 1, 9, 0, 1, 6, 0, 0, 0, 8, 'liquid', 12.8, 15.0, 23.0),
		('Simple Syrup', 0.000, 10, 0, 0, 0, 0, 0, 0, 0, 7, 'liquid', 8.0, 11.0, 15.0),
		('Tonic Water', 0.000, 3, 0, 0, 5, 1, 1, 0, 9, 5, 'liquid', 51.0, 60.0, 120.0),
		('Mint', 0.000, 1, 0, 1, 0, 0, 9, 0, 0, 9, 'non_liquid', 2.5, 3.0, 5.6),
		('Soda Water', 0.000, 0, 0, 0, 0, 0, 0, 0, 10, 3, 'liquid', 45.0, 60.0, 75.0);

	INSERT INTO ingredient_pair (ingredient_pair_id, first_ingredient_name, second_ingredient_name, compatibility)
	VALUES
		(1, 'Gin', 'Tonic Water', 0.95),
		(2, 'Lime Juice', 'White Rum', 0.90),
		(3, 'Mint', 'White Rum', 0.85),
		(4, 'Lime Juice', 'Simple Syrup', 0.80),
		(5, 'Lime Juice', 'Mint', 0.75),
		(6, 'Gin', 'Lime Juice', 0.70),
		(7, 'Simple Syrup', 'White Rum', 0.70),
		(8, 'Mint', 'Simple Syrup', 0.60),
		(9, 'Soda Water', 'White Rum', 0.60),
		(10, 'Lime Juice', 'Vodka', 0.60),
		(11, 'Lime Juice', 'Soda Water', 0.50),
		(12, 'Mint', 'Soda Water', 0.50),
		(13, 'Simple Syrup', 'Soda Water', 0.40),
		(14, 'Lime Juice', 'Tonic Water', 0.40);

	INSERT INTO drink (drink_id, name, description, photo, date_of_creation)
	VALUES
		(1, 'Mojito', 'White rum with lime, sugar, mint and soda.', 'https://example.com/mojito.png', '2026-10-05 18:00:00'),
		(2, 'Gin and Tonic', 'Classic highball of gin and tonic water.', NULL, '2026-10-06 18:00:00'),
		(3, 'Virgin Mojito', 'Mojito without alcohol.', NULL, '2026-10-07 18:00:00');

	INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, date_of_creation, author_email, base_drink_version_id)
	VALUES
		(1, 1, 1, 'Mojito', 'main', NULL, '2026-10-05 18:00:00', 'ania@example.com', NULL),
		(2, 1, 2, 'Mojito Less Sweet', 'main', 'Less syrup and more lime.', '2026-10-08 19:00:00', 'bartek@example.com', 1),
		(3, 2, 1, 'Gin and Tonic', 'main', NULL, '2026-10-06 18:00:00', NULL, NULL),
		(4, 3, 1, 'Virgin Mojito', 'main', NULL, '2026-10-07 18:00:00', 'celina@example.com', NULL);

	INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
	VALUES
		(1, 1, 'White Rum', 50),
		(2, 1, 'Lime Juice', 25),
		(3, 1, 'Simple Syrup', 20),
		(4, 1, 'Mint', 6),
		(5, 1, 'Soda Water', 60),
		(6, 2, 'White Rum', 50),
		(7, 2, 'Lime Juice', 30),
		(8, 2, 'Simple Syrup', 10),
		(9, 2, 'Mint', 6),
		(10, 2, 'Soda Water', 60),
		(11, 3, 'Gin', 50),
		(12, 3, 'Tonic Water', 150),
		(13, 3, 'Lime Juice', 10),
		(14, 4, 'Lime Juice', 30),
		(15, 4, 'Simple Syrup', 20),
		(16, 4, 'Mint', 6),
		(17, 4, 'Soda Water', 120);

	INSERT INTO flavour_preferences (flavour_preferences_id, user_email, drink_version_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
	VALUES
		(4, NULL, 1, 0.150, 6, 5, 0, 1, 5, 5, 0, 6),
		(5, NULL, 2, 0.150, 4, 6, 0, 1, 5, 5, 0, 6),
		(6, NULL, 3, 0.150, 2, 2, 0, 4, 2, 4, 0, 8),
		(7, NULL, 4, 0.000, 6, 6, 0, 1, 6, 6, 0, 8);

	INSERT INTO album_entry (album_entry_id, album_id, drink_id, date_of_adding)
	VALUES
		(11, 1, 2, '2026-11-03 20:00:00'),
		(12, 10, 1, '2026-11-04 20:00:00'),
		(13, 10, 3, '2026-11-04 20:05:00'),
		(14, 5, 2, '2026-11-05 20:00:00');

	INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes, date_of_creation, sweetness_perception, sourness_perception, bitterness_perception, strength_perception)
	VALUES
		(1, 'bartek@example.com', 1, 5, 'Fresh and balanced.', '2026-11-10 21:00:00', 'just_right', 'just_right', 'just_right', 'too_little'),
		(2, 'celina@example.com', 1, 4, NULL, '2026-11-11 21:00:00', 'too_much', 'just_right', 'not_rated', 'not_rated'),
		(3, 'ania@example.com', 3, 3, 'Too bitter for me.', '2026-11-12 21:00:00', 'too_little', 'not_rated', 'too_much', 'just_right');

	INSERT INTO "like" (like_id, user_email, ingredient_name)
	VALUES
		(1, 'ania@example.com', 'Mint'),
		(2, 'ania@example.com', 'White Rum'),
		(3, 'bartek@example.com', 'Gin');

	CALL tests.prc_move_id_counters();
END;
$prc_load_test_data$ LANGUAGE plpgsql;


CREATE PROCEDURE tests.prc_start_tests ()
AS $prc_start_tests$
BEGIN
	IF to_regclass('pg_temp.test_result') IS NOT NULL THEN
		DROP TABLE pg_temp.test_result;
	END IF;

	CREATE TEMPORARY TABLE test_result (
		test_number		serial,
		requirements	varchar(100)	NOT NULL,
		test_kind		varchar(20)		NOT NULL,
		description		varchar(300)	NOT NULL,
		passed			boolean			NOT NULL,
		error_message	varchar(1000)	DEFAULT NULL
	);
END;
$prc_start_tests$ LANGUAGE plpgsql;


CREATE PROCEDURE tests.prc_run_test (
	given_requirements	varchar,
	given_test_kind		varchar,
	given_description	varchar,
	given_statements	text,
	expected_error		varchar			DEFAULT NULL
)
AS $prc_run_test$
BEGIN
	BEGIN
		SET CONSTRAINTS ALL DEFERRED;
		CALL tests.prc_load_test_data();
		SET CONSTRAINTS ALL IMMEDIATE;
		SET CONSTRAINTS ALL DEFERRED;
		EXECUTE given_statements;
		SET CONSTRAINTS ALL IMMEDIATE;
		RAISE EXCEPTION 'Test is rolled back!' USING ERRCODE = 'TR001';
	EXCEPTION
		WHEN SQLSTATE 'TR001' THEN
			INSERT INTO test_result (requirements, test_kind, description, passed, error_message)
			VALUES (given_requirements, given_test_kind, given_description, expected_error IS NULL,
				CASE WHEN expected_error IS NOT NULL THEN 'Accepted, but it should be refused!' END);
		WHEN OTHERS THEN
			INSERT INTO test_result (requirements, test_kind, description, passed, error_message)
			VALUES (given_requirements, given_test_kind, given_description,
				expected_error IS NOT NULL AND SQLERRM ILIKE '%' || expected_error || '%', SQLERRM);
	END;
END;
$prc_run_test$ LANGUAGE plpgsql;
