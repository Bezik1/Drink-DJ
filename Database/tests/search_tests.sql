CALL tests.prc_start_tests();


-- Purpose: 	 Acceptance Test of utils.fn_search_drinks.
-- Description:  Search Drinks by the text mint, tonic and rum, after which the
--				 Drinks, whose name, base_spirit or an Ingredient of the
--				 latest Drink_Version contains the text, are found. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: FR10
CALL tests.prc_run_test(
	'FR10',
	'Acceptance Test',
	'Search Drinks by the text mint, tonic and rum, after which the Drinks, whose name, base_spirit or an Ingredient of the latest Drink_Version contains the text, are found.',
	$test$
		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id ORDER BY s.drink_id)
				FROM utils.fn_search_drinks('mint') s
			) = ARRAY[1, 3],
			'the search by an Ingredient finds Mojito and Virgin Mojito'
		);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id ORDER BY s.drink_id)
				FROM utils.fn_search_drinks('TONIC') s
			) = ARRAY[2],
			'the search by a name finds Gin and Tonic'
		);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id ORDER BY s.drink_id)
				FROM utils.fn_search_drinks('rum') s
			) = ARRAY[1],
			'the search by a base spirit finds Mojito'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of utils.fn_search_drinks.
-- Description:  Filter Drinks by base_spirit, by mocktail or alcoholic and by
--				 included and excluded Ingredients, and count them before the
--				 filters are applied. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: FR11
CALL tests.prc_run_test(
	'FR11',
	'Acceptance Test',
	'Filter Drinks by base_spirit, by mocktail or alcoholic and by included and excluded Ingredients, and count them before the filters are applied.',
	$test$
		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id ORDER BY s.drink_id)
				FROM utils.fn_search_drinks(given_base_spirits => ARRAY['Gin', 'Vodka'])
				AS s
			) = ARRAY[2],
			'the filter by base spirit finds Gin and Tonic'
		);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id ORDER BY s.drink_id)
				FROM utils.fn_search_drinks(given_is_mocktail => true) s
			) = ARRAY[3],
			'the filter of mocktails finds Virgin Mojito'
		);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id ORDER BY s.drink_id)
				FROM utils.fn_search_drinks(
					given_included_ingredients => ARRAY['Lime Juice', 'Mint']
				) s
			) = ARRAY[1, 3],
			'the included Ingredients find Mojito and Virgin Mojito'
		);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id ORDER BY s.drink_id)
				FROM utils.fn_search_drinks(given_excluded_ingredients => ARRAY['Mint']) s
			) = ARRAY[2],
			'the excluded Ingredient leaves Gin and Tonic'
		);

		SELECT tests.fn_assert(
			(
				SELECT COUNT(*)
				FROM utils.fn_search_drinks(given_is_mocktail => false)
			) = 2,
			'two Drinks are alcoholic'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of utils.fn_search_drinks.
-- Description:  Insert a new Drink_Version of Gin and Tonic, that contains 60
--				 of White Rum and 40 of Gin, and filter Drinks by base_spirit,
--				 after which Gin and Tonic is found by White Rum and not by
--				 Gin. The test passes, when the database accepts it and its
--				 assertions hold.
-- Requirements: FR11
CALL tests.prc_run_test(
	'FR11',
	'Acceptance Test',
	'Insert a new Drink_Version of Gin and Tonic, that contains 60 of White Rum and 40 of Gin, and filter Drinks by base_spirit, after which Gin and Tonic is found by White Rum and not by Gin.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 2, 2, 'Rum and Tonic', 'main', 'Rum instead of most of the gin.', 'ania@example.com', 3);

		CALL tests.prc_complete_drink_version(99, 'White Rum', 60);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (95, 99, 'Gin', 40);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id || ':' || s.base_spirit ORDER BY s.drink_id)
				FROM utils.fn_search_drinks(given_base_spirits => ARRAY['White Rum']) s
			) = ARRAY['1:White Rum', '2:White Rum'],
			'the filter by White Rum finds Mojito and Gin and Tonic'
		);

		SELECT tests.fn_assert(
			NOT EXISTS (
				SELECT 1 FROM utils.fn_search_drinks(given_base_spirits => ARRAY['Gin'])
			),
			'the filter by Gin finds no Drink'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of utils.fn_search_drinks.
-- Description:  Add three Reviews with 4 stars of Gin and Tonic and sort
--				 Drinks by popularity and by average_rating. The test passes, when the
--				 database accepts it and its assertions hold.
-- Requirements: FR12
CALL tests.prc_run_test(
	'FR12',
	'Acceptance Test',
	'Add three Reviews with 4 stars of Gin and Tonic and sort Drinks by popularity and by average_rating.',
	$test$
		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars)
		VALUES
			(97, 'celina@example.com', 3, 4),
			(98, 'celina@example.com', 3, 4),
			(99, 'bartek@example.com', 3, 4);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id)
				FROM utils.fn_search_drinks(given_sort => 'popularity') s
			) = ARRAY[2, 1, 3],
			'Gin and Tonic is the most popular'
		);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(s.drink_id)
				FROM utils.fn_search_drinks(given_sort => 'average_rating') s
			) = ARRAY[1, 2, 3],
			'Mojito has the best average rating'
		);
	$test$
);


-- Purpose: 	 Rejection Test of utils.fn_search_drinks.
-- Description:  Sort Drinks by their name. The test passes, when the database
--				 refuses it with an error, that contains can be sorted only by
--				 popularity or average_rating.
-- Requirements: FR12
CALL tests.prc_run_test(
	'FR12',
	'Rejection Test',
	'Sort Drinks by their name.',
	$test$
		SELECT * FROM utils.fn_search_drinks(given_sort => 'name');
	$test$,
	'can be sorted only by popularity or average_rating'
);


-- Purpose: 	 Acceptance Test of utils.fn_match_drinks.
-- Description:  Match Drinks to the Ingredients of the user, after which only
--				 the Drinks, whose all Ingredients of the latest Drink_Version
--				 are among them, are found. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: FR14
CALL tests.prc_run_test(
	'FR14',
	'Acceptance Test',
	'Match Drinks to the Ingredients of the user, after which only the Drinks, whose all Ingredients of the latest Drink_Version are among them, are found.',
	$test$
		SELECT tests.fn_assert(
			(
				SELECT array_agg(m.drink_id ORDER BY m.drink_id)
				FROM utils.fn_match_drinks(ARRAY['Gin', 'Tonic Water', 'Lime Juice', 'Mint']) m
			) = ARRAY[2],
			'only Gin and Tonic can be made'
		);

		SELECT tests.fn_assert(
			(
				SELECT array_agg(m.drink_id ORDER BY m.drink_id)
				FROM utils.fn_match_drinks(
					ARRAY['White Rum', 'Lime Juice', 'Simple Syrup', 'Mint', 'Soda Water']
				) m
			) = ARRAY[1, 3],
			'Mojito and Virgin Mojito can be made'
		);

		SELECT tests.fn_assert(
			NOT EXISTS (SELECT 1 FROM utils.fn_match_drinks(ARRAY['Mint'])),
			'no Drink is made only of Mint'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of the search time.
-- Description:  Insert 10,000 Drinks with their Drink_Versions, Ingredients,
--				 Reviews and Album entries, then search, filter, sort, count
--				 and match them, after which each of these takes less than 1
--				 second. The test passes, when the database accepts it and its
--				 assertions hold.
-- Requirements: NFR09
CALL tests.prc_run_test(
	'NFR09',
	'Acceptance Test',
	'Insert 10,000 Drinks with their Drink_Versions, Ingredients, Reviews and Album entries, then search, filter, sort, count and match them, after which each of these takes less than 1 second.',
	$test$
		INSERT INTO drink (drink_id, name)
		SELECT 1000 + g, 'Drink ' || g
		FROM generate_series(1, 10000) g;

		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, author_email)
		SELECT 1000 + g, 1000 + g, 1, 'Drink ' || g, 'main',
			CASE WHEN g % 10 = 0 THEN 'ania@example.com' END
		FROM generate_series(1, 10000) g;

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		SELECT 1000 + g * 4, 1000 + g, 'Lime Juice', 20 + g % 10
		FROM generate_series(1, 10000) g
		UNION ALL
		SELECT 1001 + g * 4, 1000 + g, 'Mint', 6
		FROM generate_series(1, 10000) g
		WHERE g % 3 = 0
		UNION ALL
		SELECT 1002 + g * 4, 1000 + g, 'Soda Water', 60
		FROM generate_series(1, 10000) g
		WHERE g % 5 = 0
		UNION ALL
		SELECT 1003 + g * 4, 1000 + g, (ARRAY['White Rum', 'Gin', 'Vodka'])[1 + g % 4], 50
		FROM generate_series(1, 10000) g
		WHERE g % 4 < 3;

		INSERT INTO flavour_preferences (flavour_preferences_id, drink_version_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		SELECT 1000 + g, 1000 + g, 0.100, 5, 5, 0, 2, 5, 3, 0, 5
		FROM generate_series(1, 10000) g;

		INSERT INTO review (review_id, user_email, drink_version_id, number_of_stars)
		SELECT 1000 + g, 'bartek@example.com', 1000 + g, 1 + g % 5
		FROM generate_series(1, 10000) g
		WHERE g % 7 = 0;

		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		SELECT 100000 + g, 7, 1000 + g
		FROM generate_series(1, 10000) g
		WHERE g % 11 = 0;

		SET CONSTRAINTS ALL IMMEDIATE;

		ANALYZE drink;
		ANALYZE drink_version;
		ANALYZE version_ingredient;
		ANALYZE review;
		ANALYZE album_entry;

		DO $timing$
		DECLARE
			started timestamptz;
		BEGIN
			started := clock_timestamp();
			PERFORM * FROM utils.fn_search_drinks('mint');
			PERFORM tests.fn_assert(clock_timestamp() - started < interval '1 second',
				'the search by text takes less than 1 second');

			started := clock_timestamp();
			PERFORM * FROM utils.fn_search_drinks(
				given_base_spirits => ARRAY['White Rum', 'Gin'],
				given_is_mocktail => false,
				given_included_ingredients => ARRAY['Lime Juice'],
				given_excluded_ingredients => ARRAY['Soda Water'],
				given_sort => 'average_rating'
			);
			PERFORM tests.fn_assert(clock_timestamp() - started < interval '1 second',
				'the filters and the sorting take less than 1 second');

			started := clock_timestamp();
			PERFORM COUNT(*) FROM utils.fn_search_drinks(given_is_mocktail => true);
			PERFORM tests.fn_assert(clock_timestamp() - started < interval '1 second',
				'the count of the filtered Drinks takes less than 1 second');

			started := clock_timestamp();
			PERFORM * FROM utils.fn_match_drinks(ARRAY['White Rum', 'Lime Juice', 'Mint']);
			PERFORM tests.fn_assert(clock_timestamp() - started < interval '1 second',
				'the match of Ingredients takes less than 1 second');
		END;
		$timing$;

		SELECT tests.fn_assert(
			(SELECT COUNT(*) FROM utils.fn_search_drinks()) = 10003,
			'all 10,003 Drinks are searched'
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
