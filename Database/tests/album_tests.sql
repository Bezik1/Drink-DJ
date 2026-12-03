CALL tests.prc_start_tests();


-- Purpose: 	 Acceptance Test of Album.album_id, Album.user_email,
--				 Album.name, Album.kind.
-- Description:  Insert a new Album, with only a unique album_id, the
--				 user_email of an existing User and a name, after which its
--				 kind is custom. The test passes, when the database accepts it
--				 and its assertions hold.
-- Requirements: R46, R47
CALL tests.prc_run_test(
	'R46, R47',
	'Acceptance Test',
	'Insert a new Album, with only a unique album_id, the user_email of an existing User and a name, after which its kind is custom.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (99, 'ania@example.com', 'Winter Drinks');

		SELECT tests.fn_assert(
				(
					SELECT a.kind = 'custom' FROM album a
					WHERE a.album_id = 99
				),
			'the kind is custom'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Album.album_id, Album.user_email,
--				 Album.name, Album.kind.
-- Description:  Insert a new Album, with an album_id, that is already in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains pk_album.
-- Requirements: R46, R47
CALL tests.prc_run_test(
	'R46, R47',
	'Rejection Test',
	'Insert a new Album, with an album_id, that is already in the database.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (1, 'ania@example.com', 'Winter Drinks');
	$test$,
	'pk_album'
);


-- Purpose: 	 Rejection Test of Album.album_id, Album.user_email,
--				 Album.name, Album.kind.
-- Description:  Insert a new Album, with a user_email, that is not in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains fk_album_to_user.
-- Requirements: R46, R47
CALL tests.prc_run_test(
	'R46, R47',
	'Rejection Test',
	'Insert a new Album, with a user_email, that is not in the database.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (99, 'nobody@example.com', 'Winter Drinks');
	$test$,
	'fk_album_to_user'
);


-- Purpose: 	 Rejection Test of Album.album_id, Album.user_email,
--				 Album.name, Album.kind.
-- Description:  Insert a new Album, with an empty name. The test passes, when
--				 the database refuses it with an error, that contains
--				 check_name.
-- Requirements: R46, R47
CALL tests.prc_run_test(
	'R46, R47',
	'Rejection Test',
	'Insert a new Album, with an empty name.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (99, 'ania@example.com', '');
	$test$,
	'check_name'
);


-- Purpose: 	 Rejection Test of Album.album_id, Album.user_email,
--				 Album.name, Album.kind.
-- Description:  Insert a new Album, with a blank name. The test passes, when
--				 the database refuses it with an error, that contains column
--				 "name" of relation "album".
-- Requirements: R46, R47
CALL tests.prc_run_test(
	'R46, R47',
	'Rejection Test',
	'Insert a new Album, with a blank name.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (99, 'ania@example.com', NULL);
	$test$,
	'column "name" of relation "album"'
);


-- Purpose: 	 Rejection Test of Album.album_id, Album.user_email,
--				 Album.name, Album.kind.
-- Description:  Insert a new Album, with the kind wishlist. The test passes,
--				 when the database refuses it with an error, that contains
--				 invalid input value for enum album_kind.
-- Requirements: R46, R47
CALL tests.prc_run_test(
	'R46, R47',
	'Rejection Test',
	'Insert a new Album, with the kind wishlist.',
	$test$
		INSERT INTO album (album_id, user_email, name, kind)
		VALUES (99, 'ania@example.com', 'Winter Drinks', 'wishlist');
	$test$,
	'invalid input value for enum album_kind'
);


-- Purpose: 	 Acceptance Test of Album.user_email, Album.kind.
-- Description:  Insert two custom Albums of the same User. The test passes,
--				 when the database accepts it.
-- Requirements: R47, R48
CALL tests.prc_run_test(
	'R47, R48',
	'Acceptance Test',
	'Insert two custom Albums of the same User.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (99, 'ania@example.com', 'Winter Drinks');

		INSERT INTO album (album_id, user_email, name)
		VALUES (98, 'ania@example.com', 'Autumn Drinks');
	$test$
);


-- Purpose: 	 Acceptance Test of Album.user_email, Album.kind.
-- Description:  Delete a custom Album. The test passes, when the database
--				 accepts it.
-- Requirements: R47, R48
CALL tests.prc_run_test(
	'R47, R48',
	'Acceptance Test',
	'Delete a custom Album.',
	$test$
		DELETE FROM album
		WHERE album_id = 10;
	$test$
);


-- Purpose: 	 Rejection Test of Album.user_email, Album.kind.
-- Description:  Insert a second favourites Album of a User. The test passes,
--				 when the database refuses it with an error, that contains
--				 unique_album_system_kind.
-- Requirements: R47, R48
CALL tests.prc_run_test(
	'R47, R48',
	'Rejection Test',
	'Insert a second favourites Album of a User.',
	$test$
		INSERT INTO album (album_id, user_email, name, kind)
		VALUES (99, 'ania@example.com', 'Winter Drinks', 'favourites');
	$test$,
	'unique_album_system_kind'
);


-- Purpose: 	 Rejection Test of Album.user_email, Album.kind.
-- Description:  Insert a new User without the favourites, to_check_out and
--				 your_drinks Albums and commit the transaction. The test
--				 passes, when the database refuses it with an error, that
--				 contains must own the favourites, to_check_out and your_drinks
--				 albums.
-- Requirements: R47, R48
CALL tests.prc_run_test(
	'R47, R48',
	'Rejection Test',
	'Insert a new User without the favourites, to_check_out and your_drinks Albums and commit the transaction.',
	$test$
		INSERT INTO "user" (email, username, password, profile_image)
		VALUES ('dawid@example.com', 'dawid', '$2y$12$G5ks7f0CLj2kNn9kVFgnje4BNmIS9.ddI00Uw1OyR8udlKVm5VeD6', NULL);

		INSERT INTO flavour_preferences (flavour_preferences_id, user_email, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 'dawid@example.com', 0.100, 5, 5, 0, 2, 5, 3, 0, 5);
	$test$,
	'must own the favourites, to_check_out and your_drinks albums'
);


-- Purpose: 	 Rejection Test of Album.user_email, Album.kind.
-- Description:  Delete the favourites Album of a User. The test passes, when
--				 the database refuses it with an error, that contains cannot be
--				 deleted or changed.
-- Requirements: R47, R48
CALL tests.prc_run_test(
	'R47, R48',
	'Rejection Test',
	'Delete the favourites Album of a User.',
	$test$
		DELETE FROM album
		WHERE album_id = 1;
	$test$,
	'cannot be deleted or changed'
);


-- Purpose: 	 Rejection Test of Album.user_email, Album.kind.
-- Description:  Update the kind of the to_check_out Album of a User to custom.
--				 The test passes, when the database refuses it with an error,
--				 that contains cannot be deleted or changed.
-- Requirements: R47, R48
CALL tests.prc_run_test(
	'R47, R48',
	'Rejection Test',
	'Update the kind of the to_check_out Album of a User to custom.',
	$test$
		UPDATE album
		SET kind = 'custom'
		WHERE album_id = 2;
	$test$,
	'cannot be deleted or changed'
);


-- Purpose: 	 Acceptance Test of Album.icon, Album.photo,
--				 Album_Details.icon.
-- Description:  Insert a new Album without an icon and a photo, after which it
--				 shows the default icon. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: R46, R48
CALL tests.prc_run_test(
	'R46, R48',
	'Acceptance Test',
	'Insert a new Album without an icon and a photo, after which it shows the default icon.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (99, 'ania@example.com', 'Winter Drinks');

		SELECT tests.fn_assert(
				(
					SELECT ad.icon = 'default_album_icon' FROM album_details ad
					WHERE ad.album_id = 99
				),
			'the Album shows the default icon'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Album.icon, Album.photo,
--				 Album_Details.icon.
-- Description:  Insert a new Album with an icon and a photo, after which it
--				 shows its own icon. The test passes, when the database accepts
--				 it and its assertions hold.
-- Requirements: R46, R48
CALL tests.prc_run_test(
	'R46, R48',
	'Acceptance Test',
	'Insert a new Album with an icon and a photo, after which it shows its own icon.',
	$test$
		INSERT INTO album (album_id, user_email, name, icon, photo)
		VALUES (99, 'ania@example.com', 'Winter Drinks', 'snowflake', 'https://example.com/winter.png');

		SELECT tests.fn_assert(
				(
					SELECT ad.icon = 'snowflake' FROM album_details ad
					WHERE ad.album_id = 99
				),
			'the Album shows its icon'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Album_Entry.album_id, Album_Entry.drink_id,
--				 Album_Entry.date_of_adding.
-- Description:  Insert a new Album_Entry, with an existing Album and Drink,
--				 after which its date_of_adding is set. The test passes, when
--				 the database accepts it and its assertions hold.
-- Requirements: R49
CALL tests.prc_run_test(
	'R49',
	'Acceptance Test',
	'Insert a new Album_Entry, with an existing Album and Drink, after which its date_of_adding is set.',
	$test$
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (99, 7, 1);

		SELECT tests.fn_assert(
				(
					SELECT ae.date_of_adding IS NOT NULL FROM album_entry ae
					WHERE ae.album_entry_id = 99
				),
			'the date_of_adding is set'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Album_Entry.album_id, Album_Entry.drink_id,
--				 Album_Entry.date_of_adding.
-- Description:  Insert the same Drink into two Albums. The test passes, when
--				 the database accepts it.
-- Requirements: R49
CALL tests.prc_run_test(
	'R49',
	'Acceptance Test',
	'Insert the same Drink into two Albums.',
	$test$
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (99, 7, 1);

		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (98, 11, 1);
	$test$
);


-- Purpose: 	 Acceptance Test of Album_Entry.album_id, Album_Entry.drink_id,
--				 Album_Entry.date_of_adding.
-- Description:  Delete an Album, after which its Album_Entries are deleted
--				 too. The test passes, when the database accepts it and its
--				 assertions hold.
-- Requirements: R49
CALL tests.prc_run_test(
	'R49',
	'Acceptance Test',
	'Delete an Album, after which its Album_Entries are deleted too.',
	$test$
		DELETE FROM album
		WHERE album_id = 10;

		SELECT tests.fn_assert(
				NOT EXISTS (
					SELECT 1 FROM album_entry ae
					WHERE ae.album_id = 10
				),
			'the Album_Entries are deleted'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Album_Entry.album_id, Album_Entry.drink_id,
--				 Album_Entry.date_of_adding.
-- Description:  Insert a new Album_Entry, with a Drink, that the Album already
--				 contains. The test passes, when the database refuses it with
--				 an error, that contains unique_album_entry.
-- Requirements: R49
CALL tests.prc_run_test(
	'R49',
	'Rejection Test',
	'Insert a new Album_Entry, with a Drink, that the Album already contains.',
	$test$
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (99, 1, 2);
	$test$,
	'unique_album_entry'
);


-- Purpose: 	 Rejection Test of Album_Entry.album_id, Album_Entry.drink_id,
--				 Album_Entry.date_of_adding.
-- Description:  Insert a new Album_Entry, with a drink_id, that is not in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains fk_album_entry_to_drink.
-- Requirements: R49
CALL tests.prc_run_test(
	'R49',
	'Rejection Test',
	'Insert a new Album_Entry, with a drink_id, that is not in the database.',
	$test$
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (99, 7, 999);
	$test$,
	'fk_album_entry_to_drink'
);


-- Purpose: 	 Rejection Test of Album_Entry.album_id, Album_Entry.drink_id,
--				 Album_Entry.date_of_adding.
-- Description:  Insert a new Album_Entry, with an album_id, that is not in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains fk_album_entry_to_album.
-- Requirements: R49
CALL tests.prc_run_test(
	'R49',
	'Rejection Test',
	'Insert a new Album_Entry, with an album_id, that is not in the database.',
	$test$
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (99, 999, 1);
	$test$,
	'fk_album_entry_to_album'
);


-- Purpose: 	 Acceptance Test of Album_Details.number_of_drinks,
--				 Album_Entry.album_id.
-- Description:  Read the number_of_drinks of an Album, after which it is 2.
--				 The test passes, when the database accepts it and its
--				 assertions hold.
-- Requirements: R46, R50
CALL tests.prc_run_test(
	'R46, R50',
	'Acceptance Test',
	'Read the number_of_drinks of an Album, after which it is 2.',
	$test$
		SELECT tests.fn_assert(
				(
					SELECT ad.number_of_drinks = 2 FROM album_details ad
					WHERE ad.album_id = 10
				),
			'the number_of_drinks is 2'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Album_Details.number_of_drinks,
--				 Album_Entry.album_id.
-- Description:  Insert a new Drink_Version of a Drink by a User, after which
--				 the Drink is in the your_drinks Album of the User. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: R46, R50
CALL tests.prc_run_test(
	'R46, R50',
	'Acceptance Test',
	'Insert a new Drink_Version of a Drink by a User, after which the Drink is in the your_drinks Album of the User.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'celina@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		SELECT tests.fn_assert(
				EXISTS (
					SELECT 1 FROM album_entry ae
					WHERE ae.album_id = 9 AND ae.drink_id = 1
				),
			'the Drink is in the your_drinks Album'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Album_Details.number_of_drinks,
--				 Album_Entry.album_id.
-- Description:  Insert a Drink, that has no Drink_Version authored by the
--				 owner, into a your_drinks Album. The test passes, when the
--				 database refuses it with an error, that contains includes only
--				 the drinks authored by its owner.
-- Requirements: R46, R50
CALL tests.prc_run_test(
	'R46, R50',
	'Rejection Test',
	'Insert a Drink, that has no Drink_Version authored by the owner, into a your_drinks Album.',
	$test$
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (99, 3, 2);
	$test$,
	'includes only the drinks authored by its owner'
);


-- Purpose: 	 Rejection Test of Album_Details.number_of_drinks,
--				 Album_Entry.album_id.
-- Description:  Remove a Drink authored by the owner from a your_drinks Album.
--				 The test passes, when the database refuses it with an error,
--				 that contains cannot be removed from album.
-- Requirements: R46, R50
CALL tests.prc_run_test(
	'R46, R50',
	'Rejection Test',
	'Remove a Drink authored by the owner from a your_drinks Album.',
	$test$
		DELETE FROM album_entry
		WHERE album_id = 3 AND drink_id = 1;
	$test$,
	'cannot be removed from album'
);


-- Purpose: 	 Rejection Test of Album_Details.number_of_drinks,
--				 Album_Entry.album_id.
-- Description:  Update the number_of_drinks of an Album in Album_Details. The
--				 test passes, when the database refuses it with an error, that
--				 contains cannot update view "album_details".
-- Requirements: R46, R50
CALL tests.prc_run_test(
	'R46, R50',
	'Rejection Test',
	'Update the number_of_drinks of an Album in Album_Details.',
	$test$
		UPDATE album_details
		SET number_of_drinks = 5
		WHERE album_id = 10;
	$test$,
	'cannot update view "album_details"'
);


-- Purpose: 	 Acceptance Test of Album.public_status.
-- Description:  Insert a new Album, after which it is private. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: R46, R51
CALL tests.prc_run_test(
	'R46, R51',
	'Acceptance Test',
	'Insert a new Album, after which it is private.',
	$test$
		INSERT INTO album (album_id, user_email, name)
		VALUES (99, 'ania@example.com', 'Winter Drinks');

		SELECT tests.fn_assert(
				(
					SELECT a.public_status = 'private' FROM album a
					WHERE a.album_id = 99
				),
			'the Album is private'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Album.public_status.
-- Description:  Share a private Album and withdraw a public Album. The test
--				 passes, when the database accepts it.
-- Requirements: R46, R51
CALL tests.prc_run_test(
	'R46, R51',
	'Acceptance Test',
	'Share a private Album and withdraw a public Album.',
	$test$
		UPDATE album
		SET public_status = 'public'
		WHERE album_id = 11;

		UPDATE album
		SET public_status = 'private'
		WHERE album_id = 10;
	$test$
);


-- Purpose: 	 Rejection Test of Album.public_status.
-- Description:  Insert a new Album, that is public. The test passes, when the
--				 database refuses it with an error, that contains must be
--				 private.
-- Requirements: R46, R51
CALL tests.prc_run_test(
	'R46, R51',
	'Rejection Test',
	'Insert a new Album, that is public.',
	$test$
		INSERT INTO album (album_id, user_email, name, public_status)
		VALUES (99, 'ania@example.com', 'Winter Drinks', 'public');
	$test$,
	'must be private'
);


-- Purpose: 	 Rejection Test of Album.public_status.
-- Description:  Update the public_status of an Album to friends. The test
--				 passes, when the database refuses it with an error, that
--				 contains invalid input value for enum public_status.
-- Requirements: R46, R51
CALL tests.prc_run_test(
	'R46, R51',
	'Rejection Test',
	'Update the public_status of an Album to friends.',
	$test$
		UPDATE album
		SET public_status = 'friends'
		WHERE album_id = 10;
	$test$,
	'invalid input value for enum public_status'
);


-- Purpose: 	 Acceptance Test of Public_Album.album_id,
--				 Public_Album.username, Public_Album_Entry.drink_id.
-- Description:  Read the public Albums, after which only the public Album is
--				 shown, with the username of its owner. The test passes, when
--				 the database accepts it and its assertions hold.
-- Requirements: R06, R52
CALL tests.prc_run_test(
	'R06, R52',
	'Acceptance Test',
	'Read the public Albums, after which only the public Album is shown, with the username of its owner.',
	$test$
		SELECT tests.fn_assert(
				(
					SELECT array_agg(pa.album_id::text || ' ' || pa.username)
					FROM public_album pa
				) = ARRAY['10 ania'],
			'only the public Album is shown'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Public_Album.album_id,
--				 Public_Album.username, Public_Album_Entry.drink_id.
-- Description:  Share a private Album, after which it is shown in
--				 Public_Album. The test passes, when the database accepts it
--				 and its assertions hold.
-- Requirements: R06, R52
CALL tests.prc_run_test(
	'R06, R52',
	'Acceptance Test',
	'Share a private Album, after which it is shown in Public_Album.',
	$test$
		UPDATE album
		SET public_status = 'public'
		WHERE album_id = 11;

		SELECT tests.fn_assert(
				EXISTS (
					SELECT 1 FROM public_album pa
					WHERE pa.album_id = 11 AND pa.username = 'celina'
				),
			'the shared Album is shown'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Public_Album.album_id,
--				 Public_Album.username, Public_Album_Entry.drink_id.
-- Description:  Read the columns of Public_Album, after which none of them is
--				 an email. The test passes, when the database accepts it and
--				 its assertions hold.
-- Requirements: R06, R52
CALL tests.prc_run_test(
	'R06, R52',
	'Acceptance Test',
	'Read the columns of Public_Album, after which none of them is an email.',
	$test$
		SELECT tests.fn_assert(
				NOT EXISTS (
					SELECT 1 FROM information_schema.columns c
					WHERE c.table_name = 'public_album' AND c.column_name LIKE '%email%'
				),
			'Public_Album has no email'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Public_Album.album_id,
--				 Public_Album.username, Public_Album_Entry.drink_id.
-- Description:  Read the Drinks of public Albums, after which only the Drinks
--				 of the public Album are shown. The test passes, when the
--				 database accepts it and its assertions hold.
-- Requirements: R06, R52
CALL tests.prc_run_test(
	'R06, R52',
	'Acceptance Test',
	'Read the Drinks of public Albums, after which only the Drinks of the public Album are shown.',
	$test$
		SELECT tests.fn_assert(
				(
					SELECT array_agg(pae.drink_id ORDER BY pae.drink_id)
					FROM public_album_entry pae
				) = ARRAY[1, 3],
			'only the Drinks of the public Album are shown'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Public_Album.album_id,
--				 Public_Album.username, Public_Album_Entry.drink_id.
-- Description:  Update the Drink of an entry in Public_Album_Entry. The test
--				 passes, when the database refuses it with an error, that
--				 contains cannot update view "public_album_entry".
-- Requirements: R06, R52
CALL tests.prc_run_test(
	'R06, R52',
	'Rejection Test',
	'Update the Drink of an entry in Public_Album_Entry.',
	$test$
		UPDATE public_album_entry
		SET drink_id = 2
		WHERE album_id = 10;
	$test$,
	'cannot update view "public_album_entry"'
);


SELECT
	requirements,
	test_kind,
	description,
	CASE WHEN passed THEN 'PASSED' ELSE 'FAILED' END	AS result,
	error_message
FROM test_result
ORDER BY passed, test_number;
