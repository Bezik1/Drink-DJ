CREATE SCHEMA utils;


CREATE FUNCTION utils.calculate_strength (
	given_ingredient_names	varchar[],
	given_amounts			integer[]
)
RETURNS decimal AS $calculate_strength$
BEGIN
	RETURN (
		SELECT SUM(i.strength * m.amount) / NULLIF(SUM(m.amount), 0)
		FROM unnest(given_ingredient_names, given_amounts) AS m (ingredient_name, amount)
		JOIN ingredient i ON i.name = m.ingredient_name
		WHERE i.liquid_status = 'liquid'
	);
END;
$calculate_strength$ LANGUAGE plpgsql;


CREATE FUNCTION utils.count_drink_versions (
	given_drink_id	integer
)
RETURNS integer AS $count_drink_versions$
BEGIN
	RETURN (
		SELECT COUNT(*) FROM drink_version dv
		WHERE dv.drink_id = given_drink_id
	);
END;
$count_drink_versions$ LANGUAGE plpgsql;


CREATE FUNCTION utils.get_highest_version_number (
	given_drink_id				integer,
	skipped_drink_version_id	integer	DEFAULT NULL
)
RETURNS integer AS $get_highest_version_number$
BEGIN
	RETURN COALESCE((
		SELECT MAX(dv.version_number) FROM drink_version dv
		WHERE dv.drink_id = given_drink_id
		AND dv.drink_version_id IS DISTINCT FROM skipped_drink_version_id
	), 0);
END;
$get_highest_version_number$ LANGUAGE plpgsql;


CREATE FUNCTION utils.get_latest_branch_drink_version_id (
	given_drink_id				integer,
	given_branch				varchar,
	skipped_drink_version_id	integer	DEFAULT NULL
)
RETURNS integer AS $get_latest_branch_drink_version_id$
BEGIN
	RETURN (
		SELECT dv.drink_version_id FROM drink_version dv
		WHERE dv.drink_id = given_drink_id
		AND dv.branch = given_branch
		AND dv.drink_version_id IS DISTINCT FROM skipped_drink_version_id
		ORDER BY dv.version_number DESC
		LIMIT 1
	);
END;
$get_latest_branch_drink_version_id$ LANGUAGE plpgsql;


CREATE FUNCTION utils.count_drink_version_ingredients (
	given_drink_version_id	integer
)
RETURNS integer AS $count_drink_version_ingredients$
BEGIN
	RETURN (
		SELECT COUNT(*) FROM version_ingredient vi
		WHERE vi.drink_version_id = given_drink_version_id
	);
END;
$count_drink_version_ingredients$ LANGUAGE plpgsql;



CREATE FUNCTION utils.get_latest_drink_version_id (
	given_drink_id	integer
)
RETURNS integer AS $get_latest_drink_version_id$
BEGIN
	RETURN (
		SELECT dv.drink_version_id FROM drink_version dv
		WHERE dv.drink_id = given_drink_id
		ORDER BY dv.version_number DESC
		LIMIT 1
	);
END;
$get_latest_drink_version_id$ LANGUAGE plpgsql STABLE;


CREATE FUNCTION utils.get_drink_version_base_spirit (
	given_drink_version_id	integer
)
RETURNS varchar AS $get_drink_version_base_spirit$
BEGIN
	RETURN (
		SELECT i.name
		FROM version_ingredient vi
		JOIN ingredient i ON i.name = vi.ingredient_name
		WHERE vi.drink_version_id = given_drink_version_id
		AND i.liquid_status = 'liquid'
		AND i.strength > 0
		ORDER BY vi.amount DESC, i.strength DESC, i.name
		LIMIT 1
	);
END;
$get_drink_version_base_spirit$ LANGUAGE plpgsql STABLE;


CREATE FUNCTION utils.get_drink_base_spirit (
	given_drink_id	integer
)
RETURNS varchar AS $get_drink_base_spirit$
BEGIN
	RETURN utils.get_drink_version_base_spirit(
		utils.get_latest_drink_version_id(given_drink_id)
	);
END;
$get_drink_base_spirit$ LANGUAGE plpgsql STABLE;


CREATE FUNCTION utils.search_drinks (
	given_text					varchar		DEFAULT NULL,
	given_base_spirits			varchar[]	DEFAULT NULL,
	given_is_mocktail			boolean		DEFAULT NULL,
	given_included_ingredients	varchar[]	DEFAULT NULL,
	given_excluded_ingredients	varchar[]	DEFAULT NULL,
	given_sort					varchar		DEFAULT 'popularity'
)
RETURNS TABLE (
	drink_id		integer,
	name			varchar,
	base_spirit		varchar,
	popularity		bigint,
	average_rating	decimal
) AS $search_drinks$
BEGIN
	IF given_sort NOT IN ('popularity', 'average_rating') THEN
		RAISE EXCEPTION 'Drinks can be sorted only by popularity or average_rating, not by %!',
			given_sort;
	END IF;

	RETURN QUERY
	WITH latest AS (
		SELECT
			lv.drink_id,
			lv.drink_version_id,
			utils.get_drink_version_base_spirit(lv.drink_version_id)	AS base_spirit
		FROM (
			SELECT DISTINCT ON (dv.drink_id) dv.drink_id, dv.drink_version_id
			FROM drink_version dv
			ORDER BY dv.drink_id, dv.version_number DESC
		) lv
	)
	SELECT
		d.drink_id,
		d.name,
		l.base_spirit,
		dd.popularity,
		dd.average_rating
	FROM drink d
	JOIN latest l ON l.drink_id = d.drink_id
	JOIN drink_details dd ON dd.drink_id = d.drink_id
	WHERE (
		given_text IS NULL
		OR d.name ILIKE '%' || given_text || '%'
		OR l.base_spirit ILIKE '%' || given_text || '%'
		OR EXISTS (
			SELECT 1 FROM version_ingredient vi
			WHERE vi.drink_version_id = l.drink_version_id
			AND vi.ingredient_name ILIKE '%' || given_text || '%'
		)
	)
	AND (
		given_base_spirits IS NULL
		OR l.base_spirit = ANY (given_base_spirits)
	)
	AND (
		given_is_mocktail IS NULL
		OR NOT EXISTS (
			SELECT 1 FROM version_ingredient vi
			JOIN ingredient i ON i.name = vi.ingredient_name
			WHERE vi.drink_version_id = l.drink_version_id
			AND i.liquid_status = 'liquid'
			AND i.strength > 0
		) = given_is_mocktail
	)
	AND NOT EXISTS (
		SELECT 1 FROM unnest(COALESCE(given_included_ingredients, '{}')) AS g (ingredient_name)
		WHERE NOT EXISTS (
			SELECT 1 FROM version_ingredient vi
			WHERE vi.drink_version_id = l.drink_version_id
			AND vi.ingredient_name = g.ingredient_name
		)
	)
	AND NOT EXISTS (
		SELECT 1 FROM version_ingredient vi
		WHERE vi.drink_version_id = l.drink_version_id
		AND vi.ingredient_name = ANY (COALESCE(given_excluded_ingredients, '{}'))
	)
	ORDER BY
		CASE WHEN given_sort = 'average_rating' THEN dd.average_rating END DESC NULLS LAST,
		dd.popularity DESC,
		dd.average_rating DESC NULLS LAST,
		d.name,
		d.drink_id;
END;
$search_drinks$ LANGUAGE plpgsql;


CREATE FUNCTION utils.match_drinks (
	given_ingredient_names	varchar[]
)
RETURNS TABLE (
	drink_id	integer,
	name		varchar
) AS $match_drinks$
BEGIN
	RETURN QUERY
	WITH latest AS (
		SELECT DISTINCT ON (dv.drink_id) dv.drink_id, dv.drink_version_id
		FROM drink_version dv
		ORDER BY dv.drink_id, dv.version_number DESC
	)
	SELECT
		d.drink_id,
		d.name
	FROM drink d
	JOIN latest l ON l.drink_id = d.drink_id
	WHERE NOT EXISTS (
		SELECT 1 FROM version_ingredient vi
		WHERE vi.drink_version_id = l.drink_version_id
		AND NOT vi.ingredient_name = ANY (COALESCE(given_ingredient_names, '{}'))
	)
	ORDER BY d.name, d.drink_id;
END;
$match_drinks$ LANGUAGE plpgsql;

CREATE FUNCTION utils.get_album_owner_email (
	given_album_id	integer
)
RETURNS varchar AS $get_album_owner_email$
BEGIN
	RETURN (
		SELECT a.user_email FROM album a
		WHERE a.album_id = given_album_id
	);
END;
$get_album_owner_email$ LANGUAGE plpgsql;


CREATE FUNCTION utils.get_album_kind (
	given_album_id	integer
)
RETURNS varchar AS $get_album_kind$
BEGIN
	RETURN (
		SELECT a.kind::varchar FROM album a
		WHERE a.album_id = given_album_id
	);
END;
$get_album_kind$ LANGUAGE plpgsql;


CREATE FUNCTION utils.check_if_user_authors_drink (
	given_user_email	varchar,
	given_drink_id		integer
)
RETURNS boolean AS $check_if_user_authors_drink$
BEGIN
	RETURN EXISTS (
		SELECT 1 FROM drink_version dv
		WHERE dv.drink_id = given_drink_id
		AND dv.author_email = given_user_email
	);
END;
$check_if_user_authors_drink$ LANGUAGE plpgsql;


CREATE FUNCTION utils.count_user_system_albums (
	given_user_email	varchar
)
RETURNS integer AS $count_user_system_albums$
BEGIN
	RETURN (
		SELECT COUNT(DISTINCT a.kind) FROM album a
		WHERE a.user_email = given_user_email
		AND a.kind <> 'custom'
	);
END;
$count_user_system_albums$ LANGUAGE plpgsql;


CREATE PROCEDURE utils.prc_create_user_defaults (given_user_email varchar) AS $prc_create_user_defaults$
BEGIN
	INSERT INTO flavour_preferences (user_email, strength, sweetness, sourness,
		spiciness, bitterness, fruitiness, herbalness, smokiness, fizziness)
	VALUES (given_user_email, 0.150, 5, 5, 5, 5, 5, 5, 5, 5);

	INSERT INTO album (user_email, name, icon, kind)
	VALUES
		(given_user_email, 'Favourites', 'heart', 'favourites'),
		(given_user_email, 'To Check Out', 'bookmark', 'to_check_out'),
		(given_user_email, 'Your Drinks', 'glass', 'your_drinks');
END;
$prc_create_user_defaults$ LANGUAGE plpgsql;