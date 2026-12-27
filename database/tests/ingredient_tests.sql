CALL tests.prc_start_tests();


-- Purpose: 	 Acceptance Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert a new Ingredient, with a unique name and strength
--				 0.400. The test passes, when the database accepts it.
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Acceptance Test',
	'Insert a new Ingredient, with a unique name and strength 0.400.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$
);


-- Purpose: 	 Acceptance Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert two new Ingredients, with strength 0 and 1. The test
--				 passes, when the database accepts it.
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Acceptance Test',
	'Insert two new Ingredients, with strength 0 and 1.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Water', 0, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);

		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Pure Alcohol', 1, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$
);


-- Purpose: 	 Rejection Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert a new Ingredient, with a name, that is already in the
--				 database. The test passes, when the database refuses it with
--				 an error, that contains pk_ingredient.
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Rejection Test',
	'Insert a new Ingredient, with a name, that is already in the database.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Gin', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'pk_ingredient'
);


-- Purpose: 	 Rejection Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert a new Ingredient, with a blank name. The test passes,
--				 when the database refuses it with an error, that contains
--				 column "name" of relation "ingredient".
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Rejection Test',
	'Insert a new Ingredient, with a blank name.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES (NULL, 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'column "name" of relation "ingredient"'
);


-- Purpose: 	 Rejection Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert a new Ingredient, with an empty name. The test passes,
--				 when the database refuses it with an error, that contains
--				 check_name.
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Rejection Test',
	'Insert a new Ingredient, with an empty name.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES (' ', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'check_name'
);


-- Purpose: 	 Rejection Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert a new Ingredient, with strength 1.2. The test passes,
--				 when the database refuses it with an error, that contains
--				 check_strength.
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Rejection Test',
	'Insert a new Ingredient, with strength 1.2.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 1.2, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'check_strength'
);


-- Purpose: 	 Rejection Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert a new Ingredient, with strength -0.1. The test passes,
--				 when the database refuses it with an error, that contains
--				 check_strength.
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Rejection Test',
	'Insert a new Ingredient, with strength -0.1.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', -0.1, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'check_strength'
);


-- Purpose: 	 Rejection Test of Ingredient.name, Ingredient.strength.
-- Description:  Insert a new Ingredient, with a blank strength. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "strength" of relation "ingredient".
-- Requirements: R17, R18
CALL tests.prc_run_test(
	'R17, R18',
	'Rejection Test',
	'Insert a new Ingredient, with a blank strength.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', NULL, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'column "strength" of relation "ingredient"'
);


-- Purpose: 	 Acceptance Test of Ingredient.sweetness ... fizziness.
-- Description:  Insert two new Ingredients, with every flavour 0 and with
--				 every flavour 10. The test passes, when the database accepts
--				 it.
-- Requirements: R17, R19
CALL tests.prc_run_test(
	'R17, R19',
	'Acceptance Test',
	'Insert two new Ingredients, with every flavour 0 and with every flavour 10.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Water', 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 'liquid', 22.5, 30, 45);

		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Flavour Bomb', 0, 10, 10, 10, 10, 10, 10, 10, 10, 6, 'liquid', 22.5, 30, 45);
	$test$
);


-- Purpose: 	 Rejection Test of Ingredient.sweetness ... fizziness.
-- Description:  Insert a new Ingredient, with smokiness 11. The test passes,
--				 when the database refuses it with an error, that contains
--				 check_flavour_levels.
-- Requirements: R17, R19
CALL tests.prc_run_test(
	'R17, R19',
	'Rejection Test',
	'Insert a new Ingredient, with smokiness 11.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 11, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'check_flavour_levels'
);


-- Purpose: 	 Rejection Test of Ingredient.sweetness ... fizziness.
-- Description:  Insert a new Ingredient, with sweetness -1. The test passes,
--				 when the database refuses it with an error, that contains
--				 check_flavour_levels.
-- Requirements: R17, R19
CALL tests.prc_run_test(
	'R17, R19',
	'Rejection Test',
	'Insert a new Ingredient, with sweetness -1.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, -1, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'check_flavour_levels'
);


-- Purpose: 	 Rejection Test of Ingredient.sweetness ... fizziness.
-- Description:  Insert a new Ingredient, with a blank sourness. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "sourness" of relation "ingredient".
-- Requirements: R17, R19
CALL tests.prc_run_test(
	'R17, R19',
	'Rejection Test',
	'Insert a new Ingredient, with a blank sourness.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, NULL, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$,
	'column "sourness" of relation "ingredient"'
);


-- Purpose: 	 Acceptance Test of Ingredient.intensity,
--				 Ingredient.liquid_status.
-- Description:  Insert two new Ingredients, with intensity 1 and liquid, and
--				 with intensity 10 and non_liquid. The test passes, when the
--				 database accepts it.
-- Requirements: R17, R20
CALL tests.prc_run_test(
	'R17, R20',
	'Acceptance Test',
	'Insert two new Ingredients, with intensity 1 and liquid, and with intensity 10 and non_liquid.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Water', 0, 0, 0, 2, 1, 1, 1, 1, 0, 1, 'liquid', 22.5, 30, 45);

		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Chili', 0, 0, 0, 2, 1, 1, 1, 1, 0, 10, 'non_liquid', 22.5, 30, 45);
	$test$
);


-- Purpose: 	 Rejection Test of Ingredient.intensity,
--				 Ingredient.liquid_status.
-- Description:  Insert a new Ingredient, with intensity 11. The test passes,
--				 when the database refuses it with an error, that contains
--				 check_intensity.
-- Requirements: R17, R20
CALL tests.prc_run_test(
	'R17, R20',
	'Rejection Test',
	'Insert a new Ingredient, with intensity 11.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 11, 'liquid', 22.5, 30, 45);
	$test$,
	'check_intensity'
);


-- Purpose: 	 Rejection Test of Ingredient.intensity,
--				 Ingredient.liquid_status.
-- Description:  Insert a new Ingredient, with intensity 0. The test passes,
--				 when the database refuses it with an error, that contains
--				 check_intensity.
-- Requirements: R17, R20
CALL tests.prc_run_test(
	'R17, R20',
	'Rejection Test',
	'Insert a new Ingredient, with intensity 0.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Water', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'liquid', 22.5, 30, 45);
	$test$,
	'check_intensity'
);


-- Purpose: 	 Rejection Test of Ingredient.intensity,
--				 Ingredient.liquid_status.
-- Description:  Insert a new Ingredient, with a blank intensity. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "intensity" of relation "ingredient".
-- Requirements: R17, R20
CALL tests.prc_run_test(
	'R17, R20',
	'Rejection Test',
	'Insert a new Ingredient, with a blank intensity.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, NULL, 'liquid', 22.5, 30, 45);
	$test$,
	'column "intensity" of relation "ingredient"'
);


-- Purpose: 	 Rejection Test of Ingredient.intensity,
--				 Ingredient.liquid_status.
-- Description:  Insert a new Ingredient, with the liquid_status solid. The
--				 test passes, when the database refuses it with an error, that
--				 contains invalid input value for enum liquid_status.
-- Requirements: R17, R20
CALL tests.prc_run_test(
	'R17, R20',
	'Rejection Test',
	'Insert a new Ingredient, with the liquid_status solid.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'solid', 22.5, 30, 45);
	$test$,
	'invalid input value for enum liquid_status'
);


-- Purpose: 	 Rejection Test of Ingredient.intensity,
--				 Ingredient.liquid_status.
-- Description:  Insert a new Ingredient, with a blank liquid_status. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "liquid_status" of relation "ingredient".
-- Requirements: R17, R20
CALL tests.prc_run_test(
	'R17, R20',
	'Rejection Test',
	'Insert a new Ingredient, with a blank liquid_status.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, NULL, 22.5, 30, 45);
	$test$,
	'column "liquid_status" of relation "ingredient"'
);


-- Purpose: 	 Acceptance Test of Ingredient.lower_quartile_amount,
--				 Ingredient.median_amount, Ingredient.upper_quartile_amount.
-- Description:  Insert a new Ingredient, with the lower quartile amount 22.5,
--				 the median amount 30 and the upper quartile amount 45. The test
--				 passes, when the database accepts it.
-- Requirements: R55, R56
CALL tests.prc_run_test(
	'R55, R56',
	'Acceptance Test',
	'Insert a new Ingredient, with the lower quartile amount 22.5, the median amount 30 and the upper quartile amount 45.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 30, 45);
	$test$
);


-- Purpose: 	 Acceptance Test of Ingredient.lower_quartile_amount,
--				 Ingredient.median_amount, Ingredient.upper_quartile_amount.
-- Description:  Insert a new Ingredient, with the lower quartile, median and
--				 upper quartile amounts equal to 5. The test passes, when the
--				 database accepts it.
-- Requirements: R55, R56
CALL tests.prc_run_test(
	'R55, R56',
	'Acceptance Test',
	'Insert a new Ingredient, with the lower quartile, median and upper quartile amounts equal to 5.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 5, 5, 5);
	$test$
);


-- Purpose: 	 Rejection Test of Ingredient.lower_quartile_amount,
--				 Ingredient.median_amount, Ingredient.upper_quartile_amount.
-- Description:  Insert a new Ingredient, with the lower quartile amount 0. The
--				 test passes, when the database refuses it with an error, that
--				 contains check_usual_amounts.
-- Requirements: R55, R56
CALL tests.prc_run_test(
	'R55, R56',
	'Rejection Test',
	'Insert a new Ingredient, with the lower quartile amount 0.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 0, 30, 45);
	$test$,
	'check_usual_amounts'
);


-- Purpose: 	 Rejection Test of Ingredient.lower_quartile_amount,
--				 Ingredient.median_amount, Ingredient.upper_quartile_amount.
-- Description:  Insert a new Ingredient, with a median amount less than its
--				 lower quartile amount. The test passes, when the database
--				 refuses it with an error, that contains check_usual_amounts.
-- Requirements: R55, R56
CALL tests.prc_run_test(
	'R55, R56',
	'Rejection Test',
	'Insert a new Ingredient, with a median amount less than its lower quartile amount.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 30, 22.5, 45);
	$test$,
	'check_usual_amounts'
);


-- Purpose: 	 Rejection Test of Ingredient.lower_quartile_amount,
--				 Ingredient.median_amount, Ingredient.upper_quartile_amount.
-- Description:  Insert a new Ingredient, with a median amount greater than its
--				 upper quartile amount. The test passes, when the database
--				 refuses it with an error, that contains check_usual_amounts.
-- Requirements: R55, R56
CALL tests.prc_run_test(
	'R55, R56',
	'Rejection Test',
	'Insert a new Ingredient, with a median amount greater than its upper quartile amount.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, 50, 45);
	$test$,
	'check_usual_amounts'
);


-- Purpose: 	 Rejection Test of Ingredient.lower_quartile_amount,
--				 Ingredient.median_amount, Ingredient.upper_quartile_amount.
-- Description:  Insert a new Ingredient, with a blank median amount. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "median_amount" of relation "ingredient".
-- Requirements: R55, R56
CALL tests.prc_run_test(
	'R55, R56',
	'Rejection Test',
	'Insert a new Ingredient, with a blank median amount.',
	$test$
		INSERT INTO ingredient (name, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness, intensity, liquid_status, lower_quartile_amount, median_amount, upper_quartile_amount)
		VALUES ('Tequila', 0.400, 0, 0, 2, 1, 1, 1, 1, 0, 6, 'liquid', 22.5, NULL, 45);
	$test$,
	'column "median_amount" of relation "ingredient"'
);


-- Purpose: 	 Acceptance Test of Ingredient_Pair.first_ingredient_name,
--				 Ingredient_Pair.second_ingredient_name,
--				 Ingredient_Pair.compatibility.
-- Description:  Insert a new Ingredient_Pair, with two existing Ingredients in
--				 the alphabetical order and compatibility 0.30. The test
--				 passes, when the database accepts it.
-- Requirements: R21, R22
CALL tests.prc_run_test(
	'R21, R22',
	'Acceptance Test',
	'Insert a new Ingredient_Pair, with two existing Ingredients in the alphabetical order and compatibility 0.30.',
	$test$
		INSERT INTO ingredient_pair (ingredient_pair_id, first_ingredient_name, second_ingredient_name, compatibility)
		VALUES (99, 'Mint', 'Vodka', 0.30);
	$test$
);


-- Purpose: 	 Acceptance Test of Ingredient_Pair.first_ingredient_name,
--				 Ingredient_Pair.second_ingredient_name,
--				 Ingredient_Pair.compatibility.
-- Description:  Delete an Ingredient, that no Drink_Version contains, after
--				 which its Ingredient_Pairs are deleted too. The test passes,
--				 when the database accepts it and its assertions hold.
-- Requirements: R21, R22
CALL tests.prc_run_test(
	'R21, R22',
	'Acceptance Test',
	'Delete an Ingredient, that no Drink_Version contains, after which its Ingredient_Pairs are deleted too.',
	$test$
		DELETE FROM ingredient
		WHERE name = 'Vodka';

		SELECT tests.assert(
				NOT EXISTS (
					SELECT 1 FROM ingredient_pair ip
					WHERE 'Vodka' IN (ip.first_ingredient_name, ip.second_ingredient_name)
				),
			'the Ingredient_Pairs are deleted'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Ingredient_Pair.first_ingredient_name,
--				 Ingredient_Pair.second_ingredient_name,
--				 Ingredient_Pair.compatibility.
-- Description:  Insert a new Ingredient_Pair, with two Ingredients, that are
--				 already paired. The test passes, when the database refuses it
--				 with an error, that contains unique_ingredient_pair.
-- Requirements: R21, R22
CALL tests.prc_run_test(
	'R21, R22',
	'Rejection Test',
	'Insert a new Ingredient_Pair, with two Ingredients, that are already paired.',
	$test$
		INSERT INTO ingredient_pair (ingredient_pair_id, first_ingredient_name, second_ingredient_name, compatibility)
		VALUES (99, 'Gin', 'Tonic Water', 0.50);
	$test$,
	'unique_ingredient_pair'
);


-- Purpose: 	 Rejection Test of Ingredient_Pair.first_ingredient_name,
--				 Ingredient_Pair.second_ingredient_name,
--				 Ingredient_Pair.compatibility.
-- Description:  Insert a new Ingredient_Pair, with two Ingredients in the
--				 reverse alphabetical order. The test passes, when the database
--				 refuses it with an error, that contains
--				 check_ingredient_pair_order.
-- Requirements: R21, R22
CALL tests.prc_run_test(
	'R21, R22',
	'Rejection Test',
	'Insert a new Ingredient_Pair, with two Ingredients in the reverse alphabetical order.',
	$test$
		INSERT INTO ingredient_pair (ingredient_pair_id, first_ingredient_name, second_ingredient_name, compatibility)
		VALUES (99, 'White Rum', 'Lime Juice', 0.50);
	$test$,
	'check_ingredient_pair_order'
);


-- Purpose: 	 Rejection Test of Ingredient_Pair.first_ingredient_name,
--				 Ingredient_Pair.second_ingredient_name,
--				 Ingredient_Pair.compatibility.
-- Description:  Insert a new Ingredient_Pair, with the same Ingredient twice.
--				 The test passes, when the database refuses it with an error,
--				 that contains check_ingredient_pair_order.
-- Requirements: R21, R22
CALL tests.prc_run_test(
	'R21, R22',
	'Rejection Test',
	'Insert a new Ingredient_Pair, with the same Ingredient twice.',
	$test$
		INSERT INTO ingredient_pair (ingredient_pair_id, first_ingredient_name, second_ingredient_name, compatibility)
		VALUES (99, 'Gin', 'Gin', 0.50);
	$test$,
	'check_ingredient_pair_order'
);


-- Purpose: 	 Rejection Test of Ingredient_Pair.first_ingredient_name,
--				 Ingredient_Pair.second_ingredient_name,
--				 Ingredient_Pair.compatibility.
-- Description:  Insert a new Ingredient_Pair, with compatibility 1.20. The
--				 test passes, when the database refuses it with an error, that
--				 contains check_compatibility.
-- Requirements: R21, R22
CALL tests.prc_run_test(
	'R21, R22',
	'Rejection Test',
	'Insert a new Ingredient_Pair, with compatibility 1.20.',
	$test$
		INSERT INTO ingredient_pair (ingredient_pair_id, first_ingredient_name, second_ingredient_name, compatibility)
		VALUES (99, 'Mint', 'Vodka', 1.20);
	$test$,
	'check_compatibility'
);


-- Purpose: 	 Rejection Test of Ingredient_Pair.first_ingredient_name,
--				 Ingredient_Pair.second_ingredient_name,
--				 Ingredient_Pair.compatibility.
-- Description:  Insert a new Ingredient_Pair, with a first_ingredient_name,
--				 that is not in the database. The test passes, when the
--				 database refuses it with an error, that contains
--				 fk_ingredient_pair_first_to_ingredient.
-- Requirements: R21, R22
CALL tests.prc_run_test(
	'R21, R22',
	'Rejection Test',
	'Insert a new Ingredient_Pair, with a first_ingredient_name, that is not in the database.',
	$test$
		INSERT INTO ingredient_pair (ingredient_pair_id, first_ingredient_name, second_ingredient_name, compatibility)
		VALUES (99, 'Absinthe', 'Gin', 0.50);
	$test$,
	'fk_ingredient_pair_first_to_ingredient'
);


-- Purpose: 	 Acceptance Test of Version_Ingredient.drink_version_id,
--				 Version_Ingredient.ingredient_name, Version_Ingredient.amount.
-- Description:  Insert a new Drink_Version together with two
--				 Version_Ingredients, with different Ingredients. The test
--				 passes, when the database accepts it.
-- Requirements: R23, R24
CALL tests.prc_run_test(
	'R23, R24',
	'Acceptance Test',
	'Insert a new Drink_Version together with two Version_Ingredients, with different Ingredients.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (99, 99, 'Mint', 10);
	$test$
);


-- Purpose: 	 Rejection Test of Version_Ingredient.drink_version_id,
--				 Version_Ingredient.ingredient_name, Version_Ingredient.amount.
-- Description:  Insert a new Version_Ingredient, with an Ingredient, that the
--				 Drink_Version already contains. The test passes, when the
--				 database refuses it with an error, that contains
--				 unique_version_ingredient.
-- Requirements: R23, R24
CALL tests.prc_run_test(
	'R23, R24',
	'Rejection Test',
	'Insert a new Version_Ingredient, with an Ingredient, that the Drink_Version already contains.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (99, 99, 'White Rum', 10);
	$test$,
	'unique_version_ingredient'
);


-- Purpose: 	 Rejection Test of Version_Ingredient.drink_version_id,
--				 Version_Ingredient.ingredient_name, Version_Ingredient.amount.
-- Description:  Insert a new Version_Ingredient, with amount 0. The test
--				 passes, when the database refuses it with an error, that
--				 contains check_amount.
-- Requirements: R23, R24
CALL tests.prc_run_test(
	'R23, R24',
	'Rejection Test',
	'Insert a new Version_Ingredient, with amount 0.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (99, 99, 'Mint', 0);
	$test$,
	'check_amount'
);


-- Purpose: 	 Rejection Test of Version_Ingredient.drink_version_id,
--				 Version_Ingredient.ingredient_name, Version_Ingredient.amount.
-- Description:  Insert a new Version_Ingredient, with a blank amount. The test
--				 passes, when the database refuses it with an error, that
--				 contains column "amount" of relation "version_ingredient".
-- Requirements: R23, R24
CALL tests.prc_run_test(
	'R23, R24',
	'Rejection Test',
	'Insert a new Version_Ingredient, with a blank amount.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (99, 99, 'Mint', NULL);
	$test$,
	'column "amount" of relation "version_ingredient"'
);


-- Purpose: 	 Rejection Test of Version_Ingredient.drink_version_id,
--				 Version_Ingredient.ingredient_name, Version_Ingredient.amount.
-- Description:  Insert a new Version_Ingredient, with an ingredient_name, that
--				 is not in the database. The test passes, when the database
--				 refuses it with an error, that contains
--				 fk_version_ingredient_to_ingredient.
-- Requirements: R23, R24
CALL tests.prc_run_test(
	'R23, R24',
	'Rejection Test',
	'Insert a new Version_Ingredient, with an ingredient_name, that is not in the database.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (99, 99, 'Absinthe', 10);
	$test$,
	'fk_version_ingredient_to_ingredient'
);


-- Purpose: 	 Rejection Test of Version_Ingredient.drink_version_id,
--				 Version_Ingredient.ingredient_name, Version_Ingredient.amount.
-- Description:  Delete an Ingredient, that a Drink_Version still contains. The
--				 test passes, when the database refuses it with an error, that
--				 contains fk_version_ingredient_to_ingredient.
-- Requirements: R23, R24
CALL tests.prc_run_test(
	'R23, R24',
	'Rejection Test',
	'Delete an Ingredient, that a Drink_Version still contains.',
	$test$
		DELETE FROM ingredient
		WHERE name = 'Mint';
	$test$,
	'fk_version_ingredient_to_ingredient'
);


-- Purpose: 	 Acceptance Test of Drink_Version.drink_version_id,
--				 Version_Ingredient.drink_version_id.
-- Description:  Insert a new Drink_Version together with its
--				 Version_Ingredient in one transaction. The test passes, when
--				 the database accepts it.
-- Requirements: R23
CALL tests.prc_run_test(
	'R23',
	'Acceptance Test',
	'Insert a new Drink_Version together with its Version_Ingredient in one transaction.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 1, 3, 'Mojito Extra Mint', 'main', 'More mint.', 'ania@example.com', 2);

		CALL tests.prc_complete_drink_version(99);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version.drink_version_id,
--				 Version_Ingredient.drink_version_id.
-- Description:  Delete a Drink_Version together with its Version_Ingredients.
--				 The test passes, when the database accepts it.
-- Requirements: R23
CALL tests.prc_run_test(
	'R23',
	'Acceptance Test',
	'Delete a Drink_Version together with its Version_Ingredients.',
	$test$
		DELETE FROM drink_version
		WHERE drink_version_id = 2;
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version.drink_version_id,
--				 Version_Ingredient.drink_version_id.
-- Description:  Insert a new Drink_Version without a Version_Ingredient and
--				 commit the transaction. The test passes, when the database
--				 refuses it with an error, that contains must contain at least
--				 one ingredient.
-- Requirements: R23
CALL tests.prc_run_test(
	'R23',
	'Rejection Test',
	'Insert a new Drink_Version without a Version_Ingredient and commit the transaction.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 3, 2, 'Virgin Mojito Light', 'main', 'More mint.', 'celina@example.com', 4);

		INSERT INTO flavour_preferences (flavour_preferences_id, drink_version_id, strength, sweetness, sourness, spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
		VALUES (99, 99, 0.000, 6, 6, 0, 1, 6, 6, 0, 8);
	$test$,
	'must contain at least one ingredient'
);


-- Purpose: 	 Rejection Test of Drink_Version.drink_version_id,
--				 Version_Ingredient.drink_version_id.
-- Description:  Delete every Version_Ingredient of a Drink_Version and commit
--				 the transaction. The test passes, when the database refuses it
--				 with an error, that contains must contain at least one
--				 ingredient.
-- Requirements: R23
CALL tests.prc_run_test(
	'R23',
	'Rejection Test',
	'Delete every Version_Ingredient of a Drink_Version and commit the transaction.',
	$test$
		DELETE FROM version_ingredient
		WHERE drink_version_id = 4;
	$test$,
	'must contain at least one ingredient'
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.strength,
--				 Drink_Version_Details.is_mocktail,
--				 utils.calculate_strength.
-- Description:  Read the strength of Drink_Versions, after which an alcoholic
--				 one has strength 0.121 and a mocktail has strength 0. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: R25, R26, R27, R29, R31
CALL tests.prc_run_test(
	'R25, R26, R27, R29, R31',
	'Acceptance Test',
	'Read the strength of Drink_Versions, after which an alcoholic one has strength 0.121 and a mocktail has strength 0.',
	$test$
		SELECT tests.assert(
				(
					SELECT dvd.strength = 0.121 AND NOT dvd.is_mocktail
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 1
				),
			'the strength of the Drink_Version is 0.121'
		);

		SELECT tests.assert(
				(
					SELECT dvd.strength = 0 AND dvd.is_mocktail
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 4
				),
			'the Drink_Version is a mocktail'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.strength,
--				 Drink_Version_Details.is_mocktail,
--				 utils.calculate_strength.
-- Description:  Insert a new Drink_Version, that contains only Mint, after
--				 which its strength is not calculated and it is a mocktail. The
--				 test passes, when the database accepts it and its assertions
--				 hold.
-- Requirements: R25, R26, R27, R29, R31
CALL tests.prc_run_test(
	'R25, R26, R27, R29, R31',
	'Acceptance Test',
	'Insert a new Drink_Version, that contains only Mint, after which its strength is not calculated and it is a mocktail.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 3, 2, 'Mint Water', 'main', 'More mint.', 'celina@example.com', 4);

		CALL tests.prc_complete_drink_version(99, 'Mint');

		SELECT tests.assert(
				(
					SELECT dvd.strength IS NULL AND dvd.is_mocktail
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 99
				),
			'the strength is not calculated'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version_Details.strength,
--				 Drink_Version_Details.is_mocktail,
--				 utils.calculate_strength.
-- Description:  Update the strength of a Drink_Version in
--				 Drink_Version_Details. The test passes, when the database
--				 refuses it with an error, that contains cannot update view
--				 "drink_version_details".
-- Requirements: R25, R26, R27, R29, R31
CALL tests.prc_run_test(
	'R25, R26, R27, R29, R31',
	'Rejection Test',
	'Update the strength of a Drink_Version in Drink_Version_Details.',
	$test$
		UPDATE drink_version_details
		SET strength = 0.500
		WHERE drink_version_id = 1;
	$test$,
	'cannot update view "drink_version_details"'
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.sweetness ...
--				 fizziness, utils.calculate_flavour.
-- Description:  Read the flavour profile of a Drink_Version, after which it is
--				 2.92, 2.18, 0.37, 0.24, 1.76, 0.59, 0 and 2.18. The test
--				 passes, when the database accepts it and its assertions hold.
-- Requirements: R25, R28
CALL tests.prc_run_test(
	'R25, R28',
	'Acceptance Test',
	'Read the flavour profile of a Drink_Version, after which it is 2.92, 2.18, 0.37, 0.24, 1.76, 0.59, 0 and 2.18.',
	$test$
		SELECT tests.assert(
				(
					SELECT dvd.sweetness = 2.92 AND dvd.sourness = 2.18 AND dvd.spiciness = 0.37
						AND dvd.bitterness = 0.24 AND dvd.fruitiness = 1.76 AND dvd.herbalness = 0.59
						AND dvd.smokiness = 0 AND dvd.fizziness = 2.18
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 1
				),
			'the flavour profile is calculated'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.sweetness ...
--				 fizziness, utils.calculate_flavour.
-- Description:  Insert a new Drink_Version, that contains only Mint, after
--				 which its flavour profile is the flavour profile of Mint. The
--				 test passes, when the database accepts it and its assertions
--				 hold.
-- Requirements: R25, R28
CALL tests.prc_run_test(
	'R25, R28',
	'Acceptance Test',
	'Insert a new Drink_Version, that contains only Mint, after which its flavour profile is the flavour profile of Mint.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 3, 2, 'Mint Leaves', 'main', 'More mint.', 'celina@example.com', 4);

		CALL tests.prc_complete_drink_version(99, 'Mint', 6);

		SELECT tests.assert(
				(
					SELECT (dvd.sweetness, dvd.sourness, dvd.spiciness, dvd.bitterness, dvd.fruitiness, dvd.herbalness, dvd.smokiness, dvd.fizziness)
						= (1.00, 0.00, 1.00, 0.00, 0.00, 9.00, 0.00, 0.00)
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 99
				),
			'the flavour profile is the one of Mint'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version_Details.sweetness ...
--				 fizziness, utils.calculate_flavour.
-- Description:  Update the sweetness of a Drink_Version in
--				 Drink_Version_Details. The test passes, when the database
--				 refuses it with an error, that contains cannot update view
--				 "drink_version_details".
-- Requirements: R25, R28
CALL tests.prc_run_test(
	'R25, R28',
	'Rejection Test',
	'Update the sweetness of a Drink_Version in Drink_Version_Details.',
	$test$
		UPDATE drink_version_details
		SET sweetness = 5
		WHERE drink_version_id = 1;
	$test$,
	'cannot update view "drink_version_details"'
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.compatibility_score,
--				 utils.calculate_compatibility_score.
-- Description:  Read the compatibility_score of a Drink_Version, after which
--				 it is 1.32. The test passes, when the database accepts it and
--				 its assertions hold.
-- Requirements: R21, R22, R25, R30
CALL tests.prc_run_test(
	'R21, R22, R25, R30',
	'Acceptance Test',
	'Read the compatibility_score of a Drink_Version, after which it is 1.32.',
	$test$
		SELECT tests.assert(
				(
					SELECT dvd.compatibility_score = 1.32
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 1
				),
			'the compatibility_score is 1.32'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.compatibility_score,
--				 utils.calculate_compatibility_score.
-- Description:  Insert a new Drink_Version, whose two Ingredients have no
--				 compatibility, after which its compatibility_score is 0. The
--				 test passes, when the database accepts it and its assertions
--				 hold.
-- Requirements: R21, R22, R25, R30
CALL tests.prc_run_test(
	'R21, R22, R25, R30',
	'Acceptance Test',
	'Insert a new Drink_Version, whose two Ingredients have no compatibility, after which its compatibility_score is 0.',
	$test$
		INSERT INTO drink_version (drink_version_id, drink_id, version_number, name, branch, message, author_email, base_drink_version_id)
		VALUES (99, 2, 2, 'Gin and Mint', 'main', 'More mint.', 'ania@example.com', 3);

		CALL tests.prc_complete_drink_version(99, 'Gin');

		INSERT INTO version_ingredient (version_ingredient_id, drink_version_id, ingredient_name, amount)
		VALUES (99, 99, 'Mint', 6);

		SELECT tests.assert(
				(
					SELECT dvd.compatibility_score = 0
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 99
				),
			'the compatibility_score is 0'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version_Details.compatibility_score,
--				 utils.calculate_compatibility_score.
-- Description:  Update the compatibility_score of a Drink_Version in
--				 Drink_Version_Details. The test passes, when the database
--				 refuses it with an error, that contains cannot update view
--				 "drink_version_details".
-- Requirements: R21, R22, R25, R30
CALL tests.prc_run_test(
	'R21, R22, R25, R30',
	'Rejection Test',
	'Update the compatibility_score of a Drink_Version in Drink_Version_Details.',
	$test$
		UPDATE drink_version_details
		SET compatibility_score = 1
		WHERE drink_version_id = 1;
	$test$,
	'cannot update view "drink_version_details"'
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.score,
--				 utils.calculate_score.
-- Description:  Read the score of every Drink_Version, after which they are
--				 1105.20, 1113.90, 609.09 and 723.52. The test passes, when the
--				 database accepts it and its assertions hold.
-- Requirements: R25, R35, R36, R37
CALL tests.prc_run_test(
	'R25, R35, R36, R37',
	'Acceptance Test',
	'Read the score of every Drink_Version, after which they are 1105.20, 1113.90, 609.09 and 723.52.',
	$test$
		SELECT tests.assert(
				(
					SELECT array_agg(dvd.score ORDER BY dvd.drink_version_id)
					FROM drink_version_details dvd
				) = ARRAY[1105.20, 1113.90, 609.09, 723.52],
			'the scores are calculated'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of Drink_Version_Details.score,
--				 utils.calculate_score.
-- Description:  Update the Flavour_Preferences of a Drink_Version, after which
--				 its score changes. The test passes, when the database accepts
--				 it and its assertions hold.
-- Requirements: R25, R35, R36, R37
CALL tests.prc_run_test(
	'R25, R35, R36, R37',
	'Acceptance Test',
	'Update the Flavour_Preferences of a Drink_Version, after which its score changes.',
	$test$
		UPDATE flavour_preferences
		SET strength = 0.400, sweetness = 0
		WHERE drink_version_id = 1;

		SELECT tests.assert(
				(
					SELECT dvd.score <> 1105.20
					FROM drink_version_details dvd
					WHERE dvd.drink_version_id = 1
				),
			'the score changes'
		);
	$test$
);


-- Purpose: 	 Rejection Test of Drink_Version_Details.score,
--				 utils.calculate_score.
-- Description:  Update the score of a Drink_Version in Drink_Version_Details.
--				 The test passes, when the database refuses it with an error,
--				 that contains cannot update view "drink_version_details".
-- Requirements: R25, R35, R36, R37
CALL tests.prc_run_test(
	'R25, R35, R36, R37',
	'Rejection Test',
	'Update the score of a Drink_Version in Drink_Version_Details.',
	$test$
		UPDATE drink_version_details
		SET score = 1000
		WHERE drink_version_id = 1;
	$test$,
	'cannot update view "drink_version_details"'
);


-- Purpose: 	 Acceptance Test of utils.calculate_estimated_match.
-- Description:  View the estimated match of a Drink_Version for a User, after
--				 which it is 1098.47. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: R38
CALL tests.prc_run_test(
	'R38',
	'Acceptance Test',
	'View the estimated match of a Drink_Version for a User, after which it is 1098.47.',
	$test$
		SELECT tests.assert(
				utils.calculate_estimated_match(1, 'ania@example.com') = 1098.47,
			'the estimated match is 1098.47'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of utils.calculate_estimated_match.
-- Description:  Update the Flavour_Preferences of a User, after which the
--				 estimated match changes. The test passes, when the database
--				 accepts it and its assertions hold.
-- Requirements: R38
CALL tests.prc_run_test(
	'R38',
	'Acceptance Test',
	'Update the Flavour_Preferences of a User, after which the estimated match changes.',
	$test$
		UPDATE flavour_preferences
		SET strength = 0.000
		WHERE user_email = 'ania@example.com';

		SELECT tests.assert(
				utils.calculate_estimated_match(1, 'ania@example.com') <> 1098.47,
			'the estimated match changes'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of utils.calculate_estimated_match.
-- Description:  View the estimated match for a user_email, that is not in the
--				 database, after which it is empty. The test passes, when the
--				 database accepts it and its assertions hold.
-- Requirements: R38
CALL tests.prc_run_test(
	'R38',
	'Acceptance Test',
	'View the estimated match for a user_email, that is not in the database, after which it is empty.',
	$test$
		SELECT tests.assert(
				utils.calculate_estimated_match(1, 'nobody@example.com') IS NULL,
			'the estimated match is empty'
		);
	$test$
);


-- Purpose: 	 Acceptance Test of utils.suggest_ingredients.
-- Description:  View the suggested Ingredients of a Drink_Version for a User
--				 with amount 20, after which they are White Rum, Gin, Vodka and
--				 Tonic Water. The test passes, when the database accepts it and
--				 its assertions hold.
-- Requirements: R39
CALL tests.prc_run_test(
	'R39',
	'Acceptance Test',
	'View the suggested Ingredients of a Drink_Version for a User with amount 20, after which they are White Rum, Gin, Vodka and Tonic Water.',
	$test$
		SELECT tests.assert(
				(
					SELECT array_agg(s.ingredient_name::text)
					FROM utils.suggest_ingredients(4, 'celina@example.com', 20) s
				) = ARRAY['White Rum', 'Gin', 'Vodka', 'Tonic Water'],
			'the Ingredients are ordered by the score'
		);

		SELECT tests.assert(
				(
					SELECT s.score FROM utils.suggest_ingredients(4, 'celina@example.com', 20) s
					LIMIT 1
				) = 1087.14,
			'the best score is 1087.14'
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
