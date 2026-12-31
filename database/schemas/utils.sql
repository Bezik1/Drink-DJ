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
DECLARE
	v_sql				text;
	v_required_included	integer := 0;
BEGIN
	IF given_sort NOT IN ('popularity', 'average_rating') THEN
		RAISE EXCEPTION 'Drinks can be sorted only by popularity or average_rating, not by %!',
			given_sort;
	END IF;

	v_sql := '
		WITH latest AS MATERIALIZED (
			SELECT DISTINCT ON (dv.drink_id) dv.drink_id, dv.drink_version_id
			FROM drink_version dv
			ORDER BY dv.drink_id, dv.version_number DESC
		),
		base_spirits AS (
			SELECT DISTINCT ON (l.drink_id)
				l.drink_id,
				i.name AS base_spirit
			FROM latest l
			JOIN version_ingredient vi ON vi.drink_version_id = l.drink_version_id
			JOIN ingredient i ON i.name = vi.ingredient_name
			WHERE i.liquid_status = ''liquid''
			AND i.strength > 0
			ORDER BY l.drink_id, vi.amount DESC, i.strength DESC, i.name
		),
		review_stats AS (
			SELECT
				dv.drink_id,
				COUNT(*) AS review_count,
				ROUND(AVG(r.number_of_stars), 2) AS average_rating
			FROM review r
			JOIN drink_version dv ON dv.drink_version_id = r.drink_version_id
			GROUP BY dv.drink_id
		),
		album_stats AS (
			SELECT
				ae.drink_id,
				COUNT(*) AS album_count
			FROM album_entry ae
			GROUP BY ae.drink_id
		),
		drink_rows AS MATERIALIZED (
			SELECT
				d.drink_id,
				d.name,
				l.drink_version_id,
				bs.base_spirit,
				COALESCE(rs.review_count, 0) + COALESCE(alb.album_count, 0) AS popularity,
				rs.average_rating
			FROM drink d
			JOIN latest l ON l.drink_id = d.drink_id
			LEFT JOIN base_spirits bs ON bs.drink_id = d.drink_id
			LEFT JOIN review_stats rs ON rs.drink_id = d.drink_id
			LEFT JOIN album_stats alb ON alb.drink_id = d.drink_id
		)
		SELECT
			dr.drink_id,
			dr.name,
			dr.base_spirit,
			dr.popularity,
			dr.average_rating
		FROM drink_rows dr
		WHERE TRUE';

	IF given_text IS NOT NULL THEN
		v_sql := v_sql || '
		AND (
			dr.name ILIKE ''%'' || $1 || ''%''
			OR EXISTS (
				SELECT 1
				FROM version_ingredient vi
				WHERE vi.drink_version_id = dr.drink_version_id
				AND vi.ingredient_name ILIKE ''%'' || $1 || ''%''
			)
		)';
	END IF;

	IF given_base_spirits IS NOT NULL THEN
		v_sql := v_sql || '
		AND dr.base_spirit = ANY ($2)';
	END IF;

	IF given_is_mocktail IS TRUE THEN
		v_sql := v_sql || '
		AND dr.base_spirit IS NULL';
	ELSIF given_is_mocktail IS FALSE THEN
		v_sql := v_sql || '
		AND dr.base_spirit IS NOT NULL';
	END IF;

	IF COALESCE(cardinality(given_included_ingredients), 0) > 0 THEN
		SELECT COUNT(*) INTO v_required_included
		FROM (
			SELECT DISTINCT g.ingredient_name
			FROM unnest(given_included_ingredients) AS g (ingredient_name)
		) AS req;

		v_sql := v_sql || '
		AND (
			SELECT COUNT(*)
			FROM version_ingredient vi
			WHERE vi.drink_version_id = dr.drink_version_id
			AND vi.ingredient_name = ANY ($3)
		) = $5';
	END IF;

	IF COALESCE(cardinality(given_excluded_ingredients), 0) > 0 THEN
		v_sql := v_sql || '
		AND NOT EXISTS (
			SELECT 1
			FROM version_ingredient vi
			WHERE vi.drink_version_id = dr.drink_version_id
			AND vi.ingredient_name = ANY ($4)
		)';
	END IF;

	IF given_sort = 'average_rating' THEN
		v_sql := v_sql || '
		ORDER BY
			dr.average_rating DESC NULLS LAST,
			dr.popularity DESC,
			dr.name,
			dr.drink_id';
	ELSE
		v_sql := v_sql || '
		ORDER BY
			dr.popularity DESC,
			dr.average_rating DESC NULLS LAST,
			dr.name,
			dr.drink_id';
	END IF;

	RETURN QUERY EXECUTE v_sql
		USING given_text, given_base_spirits, given_included_ingredients,
			given_excluded_ingredients, v_required_included;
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