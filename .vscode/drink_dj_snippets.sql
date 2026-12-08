-- Purpose:      Writes the VS Code snippets of the routines of the utils and
--               tests schemas of drink_dj to .vscode/drink_dj.code-snippets.
-- Description:  The PostgreSQL extension completes no routine after CALL and
--               none inside dollar-quoted bodies, so every function and
--               procedure gets a snippet with its arguments as placeholders.
--               The arguments with a default are one optional placeholder in
--               named notation, that Backspace deletes at once. Run it with
--               the task "drink_dj: refresh routine snippets".
WITH routine AS (
	SELECT
		p.oid,
		n.nspname AS schema_name,
		p.proname AS routine_name,
		p.prokind,
		p.pronargs,
		p.pronargdefaults,
		p.proargnames,
		p.proargmodes,
		pg_catalog.pg_get_function_arguments(p.oid) AS arguments,
		pg_catalog.pg_get_function_identity_arguments(p.oid) AS identity_arguments,
		CASE
			WHEN p.prokind = 'p' THEN 'Procedure, run it with CALL.'
			ELSE 'Returns ' || pg_catalog.pg_get_function_result(p.oid) || '.'
		END AS result,
		regexp_split_to_array(
			pg_catalog.pg_get_expr(p.proargdefaults, 0),
			', (?=(?:[^'']*''[^'']*'')*[^'']*$)'
		) AS default_values,
		pg_catalog.obj_description(p.oid, 'pg_proc') AS comment
	FROM pg_catalog.pg_proc AS p
	JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
	WHERE n.nspname IN ('utils', 'tests')
		AND p.prokind IN ('f', 'p')
		AND p.prorettype <> 'trigger'::regtype
),
argument AS (
	SELECT
		r.oid,
		a.position,
		coalesce(nullif(a.name, ''), 'arg' || a.position) AS name,
		CASE
			WHEN a.position > r.pronargs - r.pronargdefaults THEN
				coalesce(
					regexp_replace(
						r.default_values[a.position - (r.pronargs - r.pronargdefaults)],
						'::[a-z_ ]+(\[\])*$',
						''
					),
					a.name
				)
		END AS default_value
	FROM routine AS r
	CROSS JOIN LATERAL (
		SELECT row_number() OVER (ORDER BY x.ordinality) AS position, x.name
		FROM unnest(
			coalesce(r.proargnames, array_fill(''::text, ARRAY[r.pronargs])),
			coalesce(r.proargmodes::text[], array_fill('i'::text, ARRAY[r.pronargs]))
		) WITH ORDINALITY AS x(name, mode, ordinality)
		WHERE x.mode IN ('i', 'b', 'v')
	) AS a
),
escaped_argument AS (
	SELECT
		oid,
		position,
		replace(replace(replace(name, '\', '\\'), '$', '\$'), '}', '\}') AS name,
		replace(replace(replace(default_value, '\', '\\'), '$', '\$'), '}', '\}') AS default_value
	FROM argument
),
call_text AS (
	SELECT
		r.oid,
		coalesce(
			string_agg('${' || a.position || ':' || a.name || '}', ', ' ORDER BY a.position)
				FILTER (WHERE a.default_value IS NULL),
			''
		) AS required_arguments,
		count(*) FILTER (WHERE a.default_value IS NULL) AS required_count,
		string_agg(a.name || ' => ' || a.default_value, ', ' ORDER BY a.position)
			FILTER (WHERE a.default_value IS NOT NULL) AS optional_arguments
	FROM routine AS r
	LEFT JOIN escaped_argument AS a ON a.oid = r.oid
	GROUP BY r.oid
)
SELECT jsonb_pretty(coalesce(jsonb_object_agg(
	r.schema_name || '.' || r.routine_name || '(' || r.identity_arguments || ')',
	jsonb_build_object(
		'scope', 'sql',
		'prefix', jsonb_build_array(r.schema_name || '.' || r.routine_name, r.routine_name),
		'body', r.schema_name || '.' || r.routine_name || '('
			|| c.required_arguments
			|| CASE
				WHEN c.optional_arguments IS NULL THEN ''
				ELSE '${' || (c.required_count + 1) || ':'
					|| CASE WHEN c.required_count > 0 THEN ', ' ELSE '' END
					|| c.optional_arguments || '}'
			END
			|| ')',
		'description', r.schema_name || '.' || r.routine_name || '(' || r.arguments || ')'
			|| E'\n' || r.result
			|| coalesce(E'\n\n' || r.comment, '')
	)
), '{}'::jsonb))
FROM routine AS r
JOIN call_text AS c ON c.oid = r.oid;
