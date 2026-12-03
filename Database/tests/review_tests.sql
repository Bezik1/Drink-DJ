CALL tests.prc_start_tests();


-- Purpose: 	 Acceptance Test of Review.review_id, Review.user_email,
--				 Review.drink_version_id.
-- Description:  Insert a new Review, with a unique review_id, the user_email
--				 of an existing User and the drink_version_id of an existing
--				 Drink_Version. The test passes, when the database accepts it.
-- Requirements: R40, R42
CALL tests.prc_run_test(
	'R40, R42',
	'Acceptance Test',
	'Insert a new Review, with a unique review_id, the user_email of an existing User and the drink_version_id of an existing Drink_Version.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', 2, 4, 'Nice.');
	$test$
);


-- Purpose: 	 Acceptance Test of Review.review_id, Review.user_email,
--				 Review.drink_version_id.
-- Description:  Insert two Reviews of the same User about the same
--				 Drink_Version. The test passes, when the database accepts it.
-- Requirements: R40, R42
CALL tests.prc_run_test(
	'R40, R42',
	'Acceptance Test',
	'Insert two Reviews of the same User about the same Drink_Version.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', 2, 4, 'Nice.');

		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (98, 'ania@example.com', 2, 5, 'Better now.');
	$test$
);


-- Purpose: 	 Rejection Test of Review.review_id, Review.user_email,
--				 Review.drink_version_id.
-- Description:  Insert a new Review, with a review_id, that is already in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains pk_review.
-- Requirements: R40, R42
CALL tests.prc_run_test(
	'R40, R42',
	'Rejection Test',
	'Insert a new Review, with a review_id, that is already in the database.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (1, 'ania@example.com', 1, 4, 'Nice.');
	$test$,
	'pk_review'
);


-- Purpose: 	 Rejection Test of Review.review_id, Review.user_email,
--				 Review.drink_version_id.
-- Description:  Insert a new Review, with a user_email, that is not in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains fk_review_to_user.
-- Requirements: R40, R42
CALL tests.prc_run_test(
	'R40, R42',
	'Rejection Test',
	'Insert a new Review, with a user_email, that is not in the database.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'nobody@example.com', 1, 4, 'Nice.');
	$test$,
	'fk_review_to_user'
);


-- Purpose: 	 Rejection Test of Review.review_id, Review.user_email,
--				 Review.drink_version_id.
-- Description:  Insert a new Review, with a drink_version_id, that is not in
--				 the database. The test passes, when the database refuses it
--				 with an error, that contains fk_review_to_drink_version.
-- Requirements: R40, R42
CALL tests.prc_run_test(
	'R40, R42',
	'Rejection Test',
	'Insert a new Review, with a drink_version_id, that is not in the database.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', 999, 4, 'Nice.');
	$test$,
	'fk_review_to_drink_version'
);


-- Purpose: 	 Rejection Test of Review.review_id, Review.user_email,
--				 Review.drink_version_id.
-- Description:  Insert a new Review, with a blank drink_version_id. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "drink_version_id" of relation "review".
-- Requirements: R40, R42
CALL tests.prc_run_test(
	'R40, R42',
	'Rejection Test',
	'Insert a new Review, with a blank drink_version_id.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', NULL, 4, 'Nice.');
	$test$,
	'column "drink_version_id" of relation "review"'
);


-- Purpose: 	 Acceptance Test of Review.number_of_stars, Review.notes,
--				 Review.sweetness_perception ... strength_perception.
-- Description:  Insert a new Review, with 1 star, without notes and
--				 perceptions, after which every perception is not_rated. The
--				 test passes, when the database accepts it and its assertions
--				 hold.
-- Requirements: R40, R41
CALL tests.prc_run_test(
	'R40, R41',
	'Acceptance Test',
	'Insert a new Review, with 1 star, without notes and perceptions, after which every perception is not_rated.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', 1, 1, NULL);

		SELECT tests.fn_assert(
				(
					SELECT r.sweetness_perception = 'not_rated' AND r.sourness_perception = 'not_rated'
						AND r.bitterness_perception = 'not_rated' AND r.strength_perception = 'not_rated'
					FROM review r
					WHERE r.review_id = 99
				),
			'every perception is not_rated'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Review.number_of_stars, Review.notes,
--				 Review.sweetness_perception ... strength_perception.
-- Description:  Insert a new Review, with 5 stars and the perceptions
--				 too_little, just_right, too_much and just_right. The test
--				 passes, when the database accepts it.
-- Requirements: R40, R41
CALL tests.prc_run_test(
	'R40, R41',
	'Acceptance Test',
	'Insert a new Review, with 5 stars and the perceptions too_little, just_right, too_much and just_right.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes, sweetness_perception, sourness_perception, bitterness_perception, strength_perception)
		VALUES (99, 'ania@example.com', 1, 5, 'Nice.', 'too_little', 'just_right', 'too_much', 'just_right');
	$test$
);


-- Purpose: 	 Rejection Test of Review.number_of_stars, Review.notes,
--				 Review.sweetness_perception ... strength_perception.
-- Description:  Insert a new Review, with 0 stars. The test passes, when the
--				 database refuses it with an error, that contains
--				 check_number_of_stars.
-- Requirements: R40, R41
CALL tests.prc_run_test(
	'R40, R41',
	'Rejection Test',
	'Insert a new Review, with 0 stars.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', 1, 0, 'Nice.');
	$test$,
	'check_number_of_stars'
);


-- Purpose: 	 Rejection Test of Review.number_of_stars, Review.notes,
--				 Review.sweetness_perception ... strength_perception.
-- Description:  Insert a new Review, with 6 stars. The test passes, when the
--				 database refuses it with an error, that contains
--				 check_number_of_stars.
-- Requirements: R40, R41
CALL tests.prc_run_test(
	'R40, R41',
	'Rejection Test',
	'Insert a new Review, with 6 stars.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', 1, 6, 'Nice.');
	$test$,
	'check_number_of_stars'
);


-- Purpose: 	 Rejection Test of Review.number_of_stars, Review.notes,
--				 Review.sweetness_perception ... strength_perception.
-- Description:  Insert a new Review, with a blank number_of_stars. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "number_of_stars" of relation "review".
-- Requirements: R40, R41
CALL tests.prc_run_test(
	'R40, R41',
	'Rejection Test',
	'Insert a new Review, with a blank number_of_stars.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'ania@example.com', 1, NULL, 'Nice.');
	$test$,
	'column "number_of_stars" of relation "review"'
);


-- Purpose: 	 Rejection Test of Review.number_of_stars, Review.notes,
--				 Review.sweetness_perception ... strength_perception.
-- Description:  Insert a new Review, with the sweetness_perception perfect.
--				 The test passes, when the database refuses it with an error,
--				 that contains invalid input value for enum perception.
-- Requirements: R40, R41
CALL tests.prc_run_test(
	'R40, R41',
	'Rejection Test',
	'Insert a new Review, with the sweetness_perception perfect.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes, sweetness_perception, sourness_perception, bitterness_perception, strength_perception)
		VALUES (99, 'ania@example.com', 1, 4, 'Nice.', 'perfect', 'just_right', 'just_right', 'just_right');
	$test$,
	'invalid input value for enum perception'
);


-- Purpose: 	 Rejection Test of Review.number_of_stars, Review.notes,
--				 Review.sweetness_perception ... strength_perception.
-- Description:  Insert a new Review, with a blank sweetness_perception. The
--				 test passes, when the database refuses it with an error, that
--				 contains column "sweetness_perception" of relation "review".
-- Requirements: R40, R41
CALL tests.prc_run_test(
	'R40, R41',
	'Rejection Test',
	'Insert a new Review, with a blank sweetness_perception.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes, sweetness_perception, sourness_perception, bitterness_perception, strength_perception)
		VALUES (99, 'ania@example.com', 1, 4, 'Nice.', NULL, 'just_right', 'just_right', 'just_right');
	$test$,
	'column "sweetness_perception" of relation "review"'
);


-- Purpose: 	 Acceptance Test of Drink_Details.average_rating.
-- Description:  Read the average_rating of every Drink, after which it is
--				 4.50, 3.00 and empty for a Drink without Reviews. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: R43
CALL tests.prc_run_test(
	'R43',
	'Acceptance Test',
	'Read the average_rating of every Drink, after which it is 4.50, 3.00 and empty for a Drink without Reviews.',
	$test$
		SELECT tests.fn_assert(
				(
					SELECT dd.average_rating = 4.50 FROM drink_details dd
					WHERE dd.drink_id = 1
				) AND (
					SELECT dd.average_rating = 3.00 FROM drink_details dd
					WHERE dd.drink_id = 2
				) AND (
					SELECT dd.average_rating IS NULL FROM drink_details dd
					WHERE dd.drink_id = 3
				),
			'the average_rating is calculated'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Details.average_rating.
-- Description:  Insert a new Review with 1 star about another Drink_Version of
--				 the same Drink, after which its average_rating is 3.33. The
--				 test passes, when the database accepts it and its assertions
--				 hold.
-- Requirements: R43
CALL tests.prc_run_test(
	'R43',
	'Acceptance Test',
	'Insert a new Review with 1 star about another Drink_Version of the same Drink, after which its average_rating is 3.33.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars, notes)
		VALUES (99, 'celina@example.com', 2, 1, 'Nice.');

		SELECT tests.fn_assert(
				(
					SELECT dd.average_rating = 3.33 FROM drink_details dd
					WHERE dd.drink_id = 1
				),
			'the average_rating is 3.33'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Details.average_rating.
-- Description:  Update the average_rating of a Drink in Drink_Details. The
--				 test passes, when the database refuses it with an error, that
--				 contains cannot update column "average_rating" of view
--				 "drink_details".
-- Requirements: R43
CALL tests.prc_run_test(
	'R43',
	'Rejection Test',
	'Update the average_rating of a Drink in Drink_Details.',
	$test$
		UPDATE drink_details
		SET average_rating = 5
		WHERE drink_id = 1;
	$test$,
	'cannot update column "average_rating" of view "drink_details"'
);


-- Purpose: 	 Acceptance Test of Drink_Details.popularity.
-- Description:  Read the popularity of every Drink, after which it is 5, 3 and
--				 2. The test passes, when the database accepts it and its
--				 assertions hold.
-- Requirements: R44
CALL tests.prc_run_test(
	'R44',
	'Acceptance Test',
	'Read the popularity of every Drink, after which it is 5, 3 and 2.',
	$test$
		SELECT tests.fn_assert(
				(
					SELECT array_agg(dd.popularity ORDER BY dd.drink_id)
					FROM drink_details dd
				) = ARRAY[5, 3, 2]::bigint[],
			'the popularity is calculated'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Details.popularity.
-- Description:  Add a Drink to an Album, after which its popularity grows by
--				 one. The test passes, when the database accepts it and its
--				 assertions hold.
-- Requirements: R44
CALL tests.prc_run_test(
	'R44',
	'Acceptance Test',
	'Add a Drink to an Album, after which its popularity grows by one.',
	$test$
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (99, 7, 1);

		SELECT tests.fn_assert(
				(
					SELECT dd.popularity = 6 FROM drink_details dd
					WHERE dd.drink_id = 1
				),
			'the popularity is 6'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Details.popularity.
-- Description:  Update the popularity of a Drink in Drink_Details. The test
--				 passes, when the database refuses it with an error, that
--				 contains cannot update column "popularity" of view
--				 "drink_details".
-- Requirements: R44
CALL tests.prc_run_test(
	'R44',
	'Rejection Test',
	'Update the popularity of a Drink in Drink_Details.',
	$test$
		UPDATE drink_details
		SET popularity = 100
		WHERE drink_id = 1;
	$test$,
	'cannot update column "popularity" of view "drink_details"'
);


-- Purpose: 	 Acceptance Test of Like.user_email, Like.ingredient_name.
-- Description:  Insert a new Like of a spirit, with the user_email of an
--				 existing User. The test passes, when the database accepts it.
-- Requirements: R45
CALL tests.prc_run_test(
	'R45',
	'Acceptance Test',
	'Insert a new Like of a spirit, with the user_email of an existing User.',
	$test$
		INSERT INTO "like" (like_id, user_email, ingredient_name)
		VALUES (99, 'celina@example.com', 'Vodka');
	$test$
);


-- Purpose: 	 Acceptance Test of Like.user_email, Like.ingredient_name.
-- Description:  Delete a Like, after which the User can like the same
--				 Ingredient again. The test passes, when the database accepts
--				 it.
-- Requirements: R45
CALL tests.prc_run_test(
	'R45',
	'Acceptance Test',
	'Delete a Like, after which the User can like the same Ingredient again.',
	$test$
		DELETE FROM "like"
		WHERE user_email = 'ania@example.com' AND ingredient_name = 'Mint';

		INSERT INTO "like" (like_id, user_email, ingredient_name)
		VALUES (99, 'ania@example.com', 'Mint');
	$test$
);


-- Purpose: 	 Rejection Test of Like.user_email, Like.ingredient_name.
-- Description:  Insert a new Like of an Ingredient, that the User already
--				 likes. The test passes, when the database refuses it with an
--				 error, that contains unique_like.
-- Requirements: R45
CALL tests.prc_run_test(
	'R45',
	'Rejection Test',
	'Insert a new Like of an Ingredient, that the User already likes.',
	$test$
		INSERT INTO "like" (like_id, user_email, ingredient_name)
		VALUES (99, 'ania@example.com', 'Mint');
	$test$,
	'unique_like'
);


-- Purpose: 	 Rejection Test of Like.user_email, Like.ingredient_name.
-- Description:  Insert a new Like, with an ingredient_name, that is not in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains fk_like_to_ingredient.
-- Requirements: R45
CALL tests.prc_run_test(
	'R45',
	'Rejection Test',
	'Insert a new Like, with an ingredient_name, that is not in the database.',
	$test$
		INSERT INTO "like" (like_id, user_email, ingredient_name)
		VALUES (99, 'ania@example.com', 'Absinthe');
	$test$,
	'fk_like_to_ingredient'
);


-- Purpose: 	 Rejection Test of Like.user_email, Like.ingredient_name.
-- Description:  Insert a new Like, with a user_email, that is not in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains fk_like_to_user.
-- Requirements: R45
CALL tests.prc_run_test(
	'R45',
	'Rejection Test',
	'Insert a new Like, with a user_email, that is not in the database.',
	$test$
		INSERT INTO "like" (like_id, user_email, ingredient_name)
		VALUES (99, 'nobody@example.com', 'Mint');
	$test$,
	'fk_like_to_user'
);


SELECT
	requirements,
	test_kind,
	description,
	CASE WHEN passed THEN 'PASSED' ELSE 'FAILED' END	AS result,
	error_message
FROM test_result
ORDER BY passed, test_number;
