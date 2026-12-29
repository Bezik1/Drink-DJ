CALL tests.prc_start_tests();


-- Purpose: 	 Acceptance Test of Drink.drink_id, Drink.name,
--				 Drink.description, Drink.photo.
-- Description:  Insert a new Drink, with a unique drink_id and a name,
--				 together with its first Drink_Version, its Version_Ingredient
--				 and Flavour_Preferences, in one transaction. The test passes,
--				 when the database accepts it.
-- Requirements: R07, R08
CALL tests.prc_run_test(
	'R07, R08',
	'Acceptance Test',
	'Insert a new Drink, with a unique drink_id and a name, together with its first Drink_Version, its Version_Ingredient and Flavour_Preferences, in one transaction.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Daiquiri', 'Rum with lime and sugar.', NULL);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 99, 1, 'Daiquiri', 'main', NULL, 'celina@example.com', NULL);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Rejection Test of Drink.drink_id, Drink.name,
--				 Drink.description, Drink.photo.
-- Description:  Insert a new Drink, with a drink_id, that is already in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains pk_drink.
-- Requirements: R07, R08
CALL tests.prc_run_test(
	'R07, R08',
	'Rejection Test',
	'Insert a new Drink, with a drink_id, that is already in the database.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (1, 'Daiquiri', 'Rum with lime and sugar.', NULL);
	$test$,
	'pk_drink'
);


-- Purpose: 	 Rejection Test of Drink.drink_id, Drink.name,
--				 Drink.description, Drink.photo.
-- Description:  Insert a new Drink, with a blank name. The test passes, when
--				 the database refuses it with an error, that contains column
--				 "name" of relation "drink".
-- Requirements: R07, R08
CALL tests.prc_run_test(
	'R07, R08',
	'Rejection Test',
	'Insert a new Drink, with a blank name.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, NULL, 'Rum with lime and sugar.', NULL);
	$test$,
	'column "name" of relation "drink"'
);


-- Purpose: 	 Rejection Test of Drink.drink_id, Drink.name,
--				 Drink.description, Drink.photo.
-- Description:  Insert a new Drink, with an empty name. The test passes, when
--				 the database refuses it with an error, that contains
--				 check_name.
-- Requirements: R07, R08
CALL tests.prc_run_test(
	'R07, R08',
	'Rejection Test',
	'Insert a new Drink, with an empty name.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, '', 'Rum with lime and sugar.', NULL);
	$test$,
	'check_name'
);


-- Purpose: 	 Acceptance Test of Drink.drink_id, Drink_Version.drink_id.
-- Description:  Insert two Drink_Versions of the same Drink. The test passes,
--				 when the database accepts it.
-- Requirements: R08
CALL tests.prc_run_test(
	'R08',
	'Acceptance Test',
	'Insert two Drink_Versions of the same Drink.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (98, 1, 4, 'Mojito Extra Lime', 'main', 'More lime.', 'ania@example.com', 99);

		CALL tests.prc_complete_drink_version(98);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink.drink_id, Drink_Version.drink_id.
-- Description:  Delete a Drink, after which its Drink_Versions, their
--				 Version_Ingredients and Reviews are deleted too. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: R08
CALL tests.prc_run_test(
	'R08',
	'Acceptance Test',
	'Delete a Drink, after which its Drink_Versions, their Version_Ingredients and Reviews are deleted too.',
	$test$
		DELETE FROM drink
		WHERE drink_id = 1;

		SELECT tests.assert(
				NOT EXISTS (SELECT 1 FROM drink_version WHERE drink_id = 1)
				AND NOT EXISTS (SELECT 1 FROM version_ingredient WHERE drink_version_id IN (1, 2))
				AND NOT EXISTS (SELECT 1 FROM review WHERE drink_version_id IN (1, 2)),
			'the Drink_Versions are deleted'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink.drink_id, Drink_Version.drink_id.
-- Description:  Insert a new Drink without a Drink_Version and commit the
--				 transaction. The test passes, when the database refuses it
--				 with an error, that contains must have at least one drink
--				 version.
-- Requirements: R08
CALL tests.prc_run_test(
	'R08',
	'Rejection Test',
	'Insert a new Drink without a Drink_Version and commit the transaction.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Daiquiri', 'Rum with lime and sugar.', NULL);
	$test$,
	'must have at least one drink version'
);


-- Purpose: 	 Rejection Test of Drink.drink_id, Drink_Version.drink_id.
-- Description:  Insert a new Drink_Version, with a drink_id, that is not in
--				 the database. The test passes, when the database refuses it
--				 with an error, that contains fk_drink_version_to_drink.
-- Requirements: R08
CALL tests.prc_run_test(
	'R08',
	'Rejection Test',
	'Insert a new Drink_Version, with a drink_id, that is not in the database.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 999, 1, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', NULL);
	$test$,
	'fk_drink_version_to_drink'
);


-- Purpose: 	 Acceptance Test of Drink_Version.version_number.
-- Description:  Insert a new Drink_Version of a Drink, with the version_number
--				 greater by one than its highest one. The test passes, when the
--				 database accepts it.
-- Requirements: R08, R10
CALL tests.prc_run_test(
	'R08, R10',
	'Acceptance Test',
	'Insert a new Drink_Version of a Drink, with the version_number greater by one than its highest one.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version.version_number.
-- Description:  Insert the first Drink_Version of a new Drink, with
--				 version_number 1. The test passes, when the database accepts
--				 it.
-- Requirements: R08, R10
CALL tests.prc_run_test(
	'R08, R10',
	'Acceptance Test',
	'Insert the first Drink_Version of a new Drink, with version_number 1.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Daiquiri', 'Rum with lime and sugar.', NULL);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 99, 1, 'Daiquiri', 'main', NULL, 'celina@example.com', NULL);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version.version_number.
-- Description:  Insert a new Drink_Version, with a version_number, that its
--				 Drink already has. The test passes, when the database refuses
--				 it with an error, that contains must have the version number
--				 3, not 2.
-- Requirements: R08, R10
CALL tests.prc_run_test(
	'R08, R10',
	'Rejection Test',
	'Insert a new Drink_Version, with a version_number, that its Drink already has.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 2, 'Mojito Extra Mint', 'sweet', 'More mint.', 'ania@example.com', 1);
	$test$,
	'must have the version number 3, not 2'
);


-- Purpose: 	 Rejection Test of Drink_Version.version_number.
-- Description:  Insert a new Drink_Version, with a version_number, that skips
--				 the next number. The test passes, when the database refuses it
--				 with an error, that contains must have the version number 3,
--				 not 4.
-- Requirements: R08, R10
CALL tests.prc_run_test(
	'R08, R10',
	'Rejection Test',
	'Insert a new Drink_Version, with a version_number, that skips the next number.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 4, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);
	$test$,
	'must have the version number 3, not 4'
);


-- Purpose: 	 Rejection Test of Drink_Version.version_number.
-- Description:  Insert the first Drink_Version of a new Drink, with
--				 version_number 0. The test passes, when the database refuses
--				 it with an error, that contains must have the version number
--				 1, not 0.
-- Requirements: R08, R10
CALL tests.prc_run_test(
	'R08, R10',
	'Rejection Test',
	'Insert the first Drink_Version of a new Drink, with version_number 0.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Daiquiri', 'Rum with lime and sugar.', NULL);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 99, 0, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', NULL);
	$test$,
	'must have the version number 1, not 0'
);


-- Purpose: 	 Acceptance Test of Drink_Version.base_drink_version_id.
-- Description:  Insert a new Drink_Version in a new branch, based on an
--				 earlier Drink_Version of the same Drink. The test passes, when
--				 the database accepts it.
-- Requirements: R11
CALL tests.prc_run_test(
	'R11',
	'Acceptance Test',
	'Insert a new Drink_Version in a new branch, based on an earlier Drink_Version of the same Drink.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'sweet', 'More mint.', 'ania@example.com', 1);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version.base_drink_version_id.
-- Description:  Insert the first Drink_Version of a new Drink, that is not
--				 based on any Drink_Version. The test passes, when the database
--				 accepts it.
-- Requirements: R11
CALL tests.prc_run_test(
	'R11',
	'Acceptance Test',
	'Insert the first Drink_Version of a new Drink, that is not based on any Drink_Version.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Daiquiri', 'Rum with lime and sugar.', NULL);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 99, 1, 'Daiquiri', 'main', NULL, 'celina@example.com', NULL);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version.base_drink_version_id.
-- Description:  Insert a new Drink_Version, based on a Drink_Version of
--				 another Drink. The test passes, when the database refuses it
--				 with an error, that contains must be based on an earlier
--				 version.
-- Requirements: R11
CALL tests.prc_run_test(
	'R11',
	'Rejection Test',
	'Insert a new Drink_Version, based on a Drink_Version of another Drink.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'sweet', 'More mint.', 'ania@example.com', 3);
	$test$,
	'must be based on an earlier version'
);


-- Purpose: 	 Rejection Test of Drink_Version.base_drink_version_id.
-- Description:  Insert the first Drink_Version of a new Drink, based on a
--				 Drink_Version. The test passes, when the database refuses it
--				 with an error, that contains cannot be based on another drink
--				 version.
-- Requirements: R11
CALL tests.prc_run_test(
	'R11',
	'Rejection Test',
	'Insert the first Drink_Version of a new Drink, based on a Drink_Version.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Daiquiri', 'Rum with lime and sugar.', NULL);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 99, 1, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 1);
	$test$,
	'cannot be based on another drink version'
);


-- Purpose: 	 Acceptance Test of Drink_Version.branch.
-- Description:  Insert a new Drink_Version in a branch, based on the latest
--				 Drink_Version of that branch. The test passes, when the
--				 database accepts it.
-- Requirements: R12
CALL tests.prc_run_test(
	'R12',
	'Acceptance Test',
	'Insert a new Drink_Version in a branch, based on the latest Drink_Version of that branch.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version.branch.
-- Description:  Insert two Drink_Versions in a new branch, the second based on
--				 the first. The test passes, when the database accepts it.
-- Requirements: R12
CALL tests.prc_run_test(
	'R12',
	'Acceptance Test',
	'Insert two Drink_Versions in a new branch, the second based on the first.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'sweet', 'More mint.', 'ania@example.com', 1);

		CALL tests.prc_complete_drink_version(99);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (98, 1, 4, 'Mojito Very Sweet', 'sweet', 'Even more syrup.', 'ania@example.com', 99);

		CALL tests.prc_complete_drink_version(98);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version.branch.
-- Description:  Insert a new Drink_Version in a branch, based on a
--				 Drink_Version, that is not the latest one of that branch. The
--				 test passes, when the database refuses it with an error, that
--				 contains can be continued only from its latest drink version.
-- Requirements: R12
CALL tests.prc_run_test(
	'R12',
	'Rejection Test',
	'Insert a new Drink_Version in a branch, based on a Drink_Version, that is not the latest one of that branch.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 1);
	$test$,
	'can be continued only from its latest drink version'
);


-- Purpose: 	 Rejection Test of Drink_Version.branch.
-- Description:  Insert a new Drink_Version, with a blank branch. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "branch" of relation "drink_version".
-- Requirements: R12
CALL tests.prc_run_test(
	'R12',
	'Rejection Test',
	'Insert a new Drink_Version, with a blank branch.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', NULL, 'More mint.', 'ania@example.com', 2);
	$test$,
	'column "branch" of relation "drink_version"'
);


-- Purpose: 	 Rejection Test of Drink_Version.branch.
-- Description:  Insert a new Drink_Version, with an empty branch. The test
--				 passes, when the database refuses it with an error, that
--				 contains check_branch.
-- Requirements: R12
CALL tests.prc_run_test(
	'R12',
	'Rejection Test',
	'Insert a new Drink_Version, with an empty branch.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', '  ', 'More mint.', 'ania@example.com', 2);
	$test$,
	'check_branch'
);


-- Purpose: 	 Acceptance Test of Drink_Version.name, Drink_Version.message,
--				 Drink_Version.date_of_creation.
-- Description:  Insert a new Drink_Version without a message, after which its
--				 date_of_creation is set. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: R09, R13
CALL tests.prc_run_test(
	'R09, R13',
	'Acceptance Test',
	'Insert a new Drink_Version without a message, after which its date_of_creation is set.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', NULL, 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		SELECT tests.assert(
				(
					SELECT dv.message IS NULL AND dv.date_of_creation IS NOT NULL
					FROM drink_version dv
					WHERE dv.drink_version_id = 99
				),
			'the Drink_Version has no message and has the date_of_creation'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version.name, Drink_Version.message,
--				 Drink_Version.date_of_creation.
-- Description:  Insert a new Drink_Version, with a blank name. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "name" of relation "drink_version".
-- Requirements: R09, R13
CALL tests.prc_run_test(
	'R09, R13',
	'Rejection Test',
	'Insert a new Drink_Version, with a blank name.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, NULL, 'main', 'More mint.', 'ania@example.com', 2);
	$test$,
	'column "name" of relation "drink_version"'
);


-- Purpose: 	 Acceptance Test of Drink_Version.author_email.
-- Description:  Insert a new Drink_Version of a Drink authored by another
--				 User, after which the Drink_Version, on which it is based, is
--				 not changed. The test passes, when the database accepts it and
--				 its assertions hold.
-- Requirements: R09, R15, R16
CALL tests.prc_run_test(
	'R09, R15, R16',
	'Acceptance Test',
	'Insert a new Drink_Version of a Drink authored by another User, after which the Drink_Version, on which it is based, is not changed.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'celina@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		SELECT tests.assert(
				(
					SELECT dv.author_email = 'bartek@example.com' AND dv.name = 'Mojito Less Sweet'
					FROM drink_version dv
					WHERE dv.drink_version_id = 2
				),
			'the base Drink_Version is not changed'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version.author_email.
-- Description:  Insert a new Drink_Version of a classic Drink, without an
--				 author. The test passes, when the database accepts it.
-- Requirements: R09, R15, R16
CALL tests.prc_run_test(
	'R09, R15, R16',
	'Acceptance Test',
	'Insert a new Drink_Version of a classic Drink, without an author.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 2, 2, 'Gin and Tonic Light', 'main', 'More mint.', NULL, 3);

		CALL tests.prc_complete_drink_version(99, 'Gin');
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version.author_email.
-- Description:  Insert a new Drink_Version, with an author_email, that is not
--				 in the database. The test passes, when the database refuses it
--				 with an error, that contains fk_drink_version_to_user.
-- Requirements: R09, R15, R16
CALL tests.prc_run_test(
	'R09, R15, R16',
	'Rejection Test',
	'Insert a new Drink_Version, with an author_email, that is not in the database.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'nobody@example.com', 2);
	$test$,
	'fk_drink_version_to_user'
);


-- Purpose: 	 Rejection Test of Drink_Version.author_email.
-- Description:  Update the name of a Drink_Version. The test passes, when the
--				 database refuses it with an error, that contains cannot be
--				 changed, a change is saved as a new drink version.
-- Requirements: R09, R15, R16
CALL tests.prc_run_test(
	'R09, R15, R16',
	'Rejection Test',
	'Update the name of a Drink_Version.',
	$test$
		UPDATE drink_version
		SET name = 'Mojito Classic'
		WHERE drink_version_id = 1;
	$test$,
	'cannot be changed, a change is saved as a new drink version'
);


-- Purpose: 	 Rejection Test of Drink_Version.author_email.
-- Description:  Update the author_email of a Drink_Version to another User.
--				 The test passes, when the database refuses it with an error,
--				 that contains cannot be changed, a change is saved as a new
--				 drink version.
-- Requirements: R09, R15, R16
CALL tests.prc_run_test(
	'R09, R15, R16',
	'Rejection Test',
	'Update the author_email of a Drink_Version to another User.',
	$test$
		UPDATE drink_version
		SET author_email = 'celina@example.com'
		WHERE drink_version_id = 1;
	$test$,
	'cannot be changed, a change is saved as a new drink version'
);


-- Purpose: 	 Acceptance Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Read the base_spirit of every Drink, after which it is White
--				 Rum, Gin and empty for Virgin Mojito, a mocktail. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Acceptance Test',
	'Read the base_spirit of every Drink, after which it is White Rum, Gin and empty for Virgin Mojito, a mocktail.',
	$test$
		SELECT tests.assert(
				(
					SELECT dd.base_spirit = 'White Rum' FROM drink_details dd
					WHERE dd.drink_id = 1
				) AND (
					SELECT dd.base_spirit = 'Gin' FROM drink_details dd
					WHERE dd.drink_id = 2
				) AND (
					SELECT dd.base_spirit IS NULL FROM drink_details dd
					WHERE dd.drink_id = 3
				),
			'the base_spirit is calculated from the Ingredients'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Insert a new Drink, whose first Drink_Version contains 50 of
--				 Vodka, 20 of Gin, 30 of White Rum and 60 of Lime Juice, after
--				 which its base_spirit is Vodka. The test passes, when the
--				 database accepts it and its assertions hold.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Acceptance Test',
	'Insert a new Drink, whose first Drink_Version contains 50 of Vodka, 20 of Gin, 30 of White Rum and 60 of Lime Juice, after which its base_spirit is Vodka.',
	$test$
		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Long Island', 'Vodka, gin and rum with lime.', NULL);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 99, 1, 'Long Island', 'main', NULL, 'celina@example.com', NULL);

		CALL tests.prc_complete_drink_version(99, 'Vodka', 50);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES
			(95, 99, 'Gin', 20),
			(96, 99, 'White Rum', 30),
			(97, 99, 'Lime Juice', 60);

		SELECT tests.assert(
				(
					SELECT dd.base_spirit = 'Vodka' FROM drink_details dd
					WHERE dd.drink_id = 99
				),
			'the alcoholic Ingredient with the largest amount is the base_spirit'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Insert a new Ingredient Cachaca, with strength 0.380, and a
--				 new Drink, whose first Drink_Version contains 40 of Cachaca
--				 and 40 of Gin, after which its base_spirit is Gin, because Gin
--				 has the greater strength. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Acceptance Test',
	'Insert a new Ingredient Cachaca, with strength 0.380, and a new Drink, whose first Drink_Version contains 40 of Cachaca and 40 of Gin, after which its base_spirit is Gin, because Gin has the greater strength.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Cachaca', 0.380, 3, 0, 1, 1, 2, 1, 0, 0, 6, 'liquid', 22.5, 30, 45);

		INSERT INTO drink (drink_id, name, description, photo)
		VALUES (99, 'Cachaca and Gin', 'Cachaca and gin in equal parts.', NULL);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 99, 1, 'Cachaca and Gin', 'main', NULL, 'celina@example.com', NULL);

		CALL tests.prc_complete_drink_version(99, 'Cachaca', 40);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (95, 99, 'Gin', 40);

		SELECT tests.assert(
				(
					SELECT dd.base_spirit = 'Gin' FROM drink_details dd
					WHERE dd.drink_id = 99
				),
			'the stronger Ingredient wins a tie of amounts'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Insert a new Ingredient Rum Raisins, with strength 0.100 and
--				 the liquid_status non_liquid, and a new Drink_Version of
--				 Mojito, that contains 60 of Rum Raisins and 40 of White Rum,
--				 after which its base_spirit is White Rum. The test passes,
--				 when the database accepts it and its assertions hold.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Acceptance Test',
	'Insert a new Ingredient Rum Raisins, with strength 0.100 and the liquid_status non_liquid, and a new Drink_Version of Mojito, that contains 60 of Rum Raisins and 40 of White Rum, after which its base_spirit is White Rum.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Rum Raisins', 0.100, 8, 1, 1, 0, 6, 0, 0, 0, 5, 'non_liquid', 22.5, 30, 45);

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Raisin Mojito', 'main', 'Rum raisins instead of syrup.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99, 'White Rum', 40);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (95, 99, 'Rum Raisins', 60);

		SELECT tests.assert(
				(
					SELECT dd.base_spirit = 'White Rum' FROM drink_details dd
					WHERE dd.drink_id = 1
				),
			'a non liquid Ingredient is not the base_spirit'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Insert a new Drink_Version of Gin and Tonic, that contains 60
--				 of White Rum and 40 of Gin, after which the base_spirit of Gin
--				 and Tonic is White Rum. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Acceptance Test',
	'Insert a new Drink_Version of Gin and Tonic, that contains 60 of White Rum and 40 of Gin, after which the base_spirit of Gin and Tonic is White Rum.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 2, 2, 'Rum and Tonic', 'main', 'Rum instead of most of the gin.', 'ania@example.com', 3);

		CALL tests.prc_complete_drink_version(99, 'White Rum', 60);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (95, 99, 'Gin', 40);

		SELECT tests.assert(
				(
					SELECT dd.base_spirit = 'White Rum' FROM drink_details dd
					WHERE dd.drink_id = 2
				),
			'the latest Drink_Version gives the base_spirit'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Insert a new Drink_Version of Mojito, that contains only Lime
--				 Juice, after which its base_spirit is empty. The test passes,
--				 when the database accepts it and its assertions hold.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Acceptance Test',
	'Insert a new Drink_Version of Mojito, that contains only Lime Juice, after which its base_spirit is empty.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Zero', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99, 'Lime Juice');

		SELECT tests.assert(
				(
					SELECT dd.base_spirit IS NULL FROM drink_details dd
					WHERE dd.drink_id = 1
				),
			'the mocktail has no base_spirit'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Insert a new Drink, with a given base_spirit. The test passes,
--				 when the database refuses it with an error, that contains
--				 column "base_spirit" of relation "drink" does not exist.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Rejection Test',
	'Insert a new Drink, with a given base_spirit.',
	$test$
		INSERT INTO drink (drink_id, name, base_spirit)
		VALUES (99, 'Daiquiri', 'White Rum');
	$test$,
	'column "base_spirit" of relation "drink" does not exist'
);


-- Purpose: 	 Rejection Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Insert a new Ingredient, with a given base_spirit. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "base_spirit" of relation "ingredient" does
--				 not exist.
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Rejection Test',
	'Insert a new Ingredient, with a given base_spirit.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, base_spirit)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 'tequila');
	$test$,
	'column "base_spirit" of relation "ingredient" does not exist'
);


-- Purpose: 	 Rejection Test of Drink_Details.base_spirit,
--				 utils.get_drink_base_spirit.
-- Description:  Update the base_spirit of a Drink in Drink_Details. The test
--				 passes, when the database refuses it with an error, that
--				 contains cannot update column "base_spirit" of view
--				 "drink_details".
-- Requirements: R14, R31
CALL tests.prc_run_test(
	'R14, R31',
	'Rejection Test',
	'Update the base_spirit of a Drink in Drink_Details.',
	$test$
		UPDATE drink_details
		SET base_spirit = 'Gin'
		WHERE drink_id = 1;
	$test$,
	'cannot update column "base_spirit" of view "drink_details"'
);


SELECT
	requirements,
	test_kind,
	description,
	CASE WHEN passed THEN 'PASSED' ELSE 'FAILED' END	AS result,
	error_message
FROM test_result
ORDER BY passed, test_number;
