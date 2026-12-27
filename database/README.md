# Drink DJ Database

PostgreSQL scripts of the Drink DJ database. They build the relational model
(`spec/logical/documents/relational_model_diagram.pdf`) with the rules of
`spec/logical/documents/relational_model_constraints.pdf`. For every
requirement,
`spec/physical/documents/requirements_to_implementation_matrix.pdf` names the
structure, that enforces it, and its tests.

They need PostgreSQL 14 or newer.

## Files

The scripts are in five folders: `schemas`, `db`, `triggers`, `data` and `tests`.

| File | Content |
| --- | --- |
| `schemas/utils.sql` | The schema `utils` with the functions, that calculate the strength, flavour profile, compatibility score and score of a Drink Version, the estimated match and the suggested Ingredients, that search, filter, sort and match Drinks, and the helpers of the triggers. |
| `db/table_creation.sql` | The types, tables, constraints, indexes and views. |
| `triggers/triggers.sql` | The trigger functions and triggers. |
| `data/ingredient_catalogue.sql` | The 318 Ingredients of the recommendation algorithm with their usual amounts, and the compatibility of every pair of them. |
| `db/table_deletion.sql` | Deletes everything, that the scripts above and the tests create. |
| `schemas/tests.sql` | The schema `tests` with the test procedures and the test data. |
| `tests/*_tests.sql` | The acceptance and rejection tests of the matrix: `user_tests.sql`, `drink_tests.sql`, `ingredient_tests.sql`, `review_tests.sql` and `album_tests.sql`. |
| `tests/search_tests.sql` | The tests of the search, the filters, the sorting and the matcher of Drinks (FR10, FR11, FR12, FR14) and of the search time for 10,000 Drinks (NFR09). They are not in the matrix, because they check functional and non-functional requirements. |

Every type, table and view starts with a comment, that names its
requirements:

```sql
-- Table: 			Drink_Version
-- Requirements: 	R08, R09, R10, R11, R12, R13, R15, R16, R53
CREATE TABLE drink_version (
```

and every trigger with its purpose, description and requirements.

## Usage

Run the scripts in this order, from the root of the repository:

```bash
createdb drink_dj
psql -d drink_dj -f database/schemas/utils.sql
psql -d drink_dj -f database/db/table_creation.sql
psql -d drink_dj -f database/triggers/triggers.sql
psql -d drink_dj -f database/schemas/tests.sql
```

`schemas/utils.sql` runs first, because the views of `table_creation.sql` use its
functions. The scripts use no `psql` commands, so they also run in the SQL
editor of DBeaver.

The catalogue of Ingredients is loaded separately, because the tests need a
database without it:

```bash
psql -d drink_dj -f database/data/ingredient_catalogue.sql
```

It does not change an Ingredient or a pair, that is already in the database, so
it can run after the test data and more than once.

## Base spirit of a Drink

Neither a Drink nor an Ingredient stores a base spirit. The view
`drink_details` calculates the `base_spirit` of a Drink with
`utils.fn_get_drink_base_spirit`: it is the name of the alcoholic Ingredient,
that is liquid and has strength greater than 0, with the largest amount in the
latest Drink Version, for example White Rum for Mojito. A tie of amounts is
won by the Ingredient with the greater strength, and then by the first name in
alphabetical order. A Drink without an alcoholic Ingredient, for example a
mocktail, has an empty `base_spirit` (R14).

## Search

```sql
SELECT * FROM utils.fn_search_drinks(
	given_text => 'mint',
	given_base_spirits => ARRAY['White Rum', 'Gin'],
	given_is_mocktail => false,
	given_included_ingredients => ARRAY['Lime Juice'],
	given_excluded_ingredients => ARRAY['Soda Water'],
	given_sort => 'average_rating'
);

SELECT * FROM utils.fn_match_drinks(ARRAY['White Rum', 'Lime Juice', 'Mint']);
```

`utils.fn_search_drinks` finds the Drinks, whose name, base spirit or an
Ingredient of the latest Drink Version contains the text, filters them and sorts
them by `popularity` or `average_rating`. Every argument is optional, and
`SELECT COUNT(*) FROM utils.fn_search_drinks(...)` gives the number of matching
Drinks before the filters are applied. `utils.fn_match_drinks` returns the
Drinks, whose all Ingredients are among the given ones. The indexes of
`table_creation.sql` keep each of them under 1 second for 10,000 Drinks.

Guests read only the views `public_album` and `public_album_entry`, which show
public Albums and their Drinks, but never the email of the owner.

## Tests

Each test file starts with `CALL tests.prc_start_tests();` and ends with a
table of the results:

```bash
psql -d drink_dj -f database/tests/user_tests.sql
```

Every test loads the test data of `tests.prc_load_test_data()`, runs its
statements, checks the deferred constraints as at COMMIT and rolls everything
back, so the tests leave the database empty. An acceptance test passes, when
the database accepts its statements and its assertions hold, and a rejection
test, when the database refuses them with the expected error. Every test
description is a bullet of "Verification Needed" in the matrix.

## Deleting the database

```bash
psql -d drink_dj -f database/db/table_deletion.sql
```

deletes the tables, views, types, functions, triggers and the schemas `utils`
and `tests`, but keeps the database. `dropdb drink_dj` deletes the whole
database and cannot be undone.
