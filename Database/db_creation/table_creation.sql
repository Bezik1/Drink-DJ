-- Type: 			Base_Spirit
-- Requirements: 	R14, R55
CREATE TYPE base_spirit AS ENUM (
	'vodka',
	'gin',
	'rum',
	'tequila',
	'whisky'
);


-- Type: 			Liquid_Status
-- Requirements: 	R20, R26, R27
CREATE TYPE liquid_status AS ENUM (
	'liquid',
	'non_liquid'
);


-- Type: 			Perception
-- Requirements: 	R40, R41
CREATE TYPE perception AS ENUM (
	'not_rated',
	'too_little',
	'just_right',
	'too_much'
);


-- Type: 			Album_Kind
-- Requirements: 	R46, R47, R48, R50
CREATE TYPE album_kind AS ENUM (
	'favourites',
	'to_check_out',
	'your_drinks',
	'custom'
);


-- Type: 			Public_Status
-- Requirements: 	R46, R51, R52
CREATE TYPE public_status AS ENUM (
	'private',
	'public'
);


-- Table: 			User
-- Requirements: 	R01, R02, R03, R54
CREATE TABLE "user" (
	email						varchar(100),
	username					varchar(100)	NOT NULL,
	password					varchar(255)	NOT NULL,
	profile_image				varchar(255)	DEFAULT NULL,
	date_of_account_creation	timestamp		NOT NULL	DEFAULT CURRENT_TIMESTAMP,

	CONSTRAINT pk_user PRIMARY KEY (email),

	CONSTRAINT unique_user_username UNIQUE (username),

	CONSTRAINT check_email CHECK (
		email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$'
	),
	CONSTRAINT check_username CHECK (
		TRIM(username) <> ''
	),
	CONSTRAINT check_password CHECK (
		password ~ '^\$2[aby]\$(0[4-9]|[12][0-9]|3[01])\$[./A-Za-z0-9]{53}$'
	)
);


-- Table: 			Passkey
-- Requirements: 	R04, R05, R53, R54
CREATE TABLE passkey (
	credential_identifier	varchar(255),
	user_email				varchar(100)	NOT NULL,
	public_key				varchar(1000)	NOT NULL,
	date_of_creation		timestamp		NOT NULL	DEFAULT CURRENT_TIMESTAMP,

	CONSTRAINT pk_passkey PRIMARY KEY (credential_identifier),

	CONSTRAINT fk_passkey_to_user FOREIGN KEY (user_email)
		REFERENCES "user" (email)
		ON DELETE CASCADE,

	CONSTRAINT check_public_key CHECK (
		TRIM(public_key) <> ''
	)
);


-- Table: 			Drink
-- Requirements: 	R07, R08
CREATE TABLE drink (
	drink_id			integer,
	name				varchar(100)	NOT NULL,
	description			varchar(1000)	DEFAULT NULL,
	photo				varchar(255)	DEFAULT NULL,
	date_of_creation	timestamp		NOT NULL	DEFAULT CURRENT_TIMESTAMP,

	CONSTRAINT pk_drink PRIMARY KEY (drink_id),

	CONSTRAINT check_name CHECK (
		TRIM(name) <> ''
	)
);


-- Table: 			Drink_Version
-- Requirements: 	R08, R09, R10, R11, R12, R13, R15, R16, R53
CREATE TABLE drink_version (
	drink_version_id		integer,
	drink_id				integer			NOT NULL,
	base_drink_version_id	integer			DEFAULT NULL,
	author_email			varchar(100)	DEFAULT NULL,
	version_number			integer			NOT NULL,
	name					varchar(100)	NOT NULL,
	branch					varchar(100)	NOT NULL,
	message					varchar(1000)	DEFAULT NULL,
	date_of_creation		timestamp		NOT NULL	DEFAULT CURRENT_TIMESTAMP,

	CONSTRAINT pk_drink_version PRIMARY KEY (drink_version_id),

	CONSTRAINT fk_drink_version_to_drink FOREIGN KEY (drink_id)
		REFERENCES drink (drink_id)
		ON DELETE CASCADE,
	CONSTRAINT fk_drink_version_to_user FOREIGN KEY (author_email)
		REFERENCES "user" (email)
		ON DELETE SET NULL,
	CONSTRAINT fk_drink_version_to_base_drink_version FOREIGN KEY (base_drink_version_id)
		REFERENCES drink_version (drink_version_id)
		ON DELETE CASCADE,

	CONSTRAINT unique_drink_version_number UNIQUE (drink_id, version_number),

	CONSTRAINT check_version_number CHECK (
		version_number > 0
	),
	CONSTRAINT check_branch CHECK (
		TRIM(branch) <> ''
	)
);


-- Table: 			Flavour_Preferences
-- Requirements: 	R19, R32, R33, R34, R53
CREATE TABLE flavour_preferences (
	flavour_preferences_id	integer,
	user_email				varchar(100)	DEFAULT NULL,
	drink_version_id		integer			DEFAULT NULL,
	strength				decimal(4, 3)	NOT NULL,
	sweetness				integer			NOT NULL,
	sourness				integer			NOT NULL,
	spiciness				integer			NOT NULL,
	bitterness				integer			NOT NULL,
	fruitiness				integer			NOT NULL,
	herbalness				integer			NOT NULL,
	smokiness				integer			NOT NULL,
	fizziness				integer			NOT NULL,

	CONSTRAINT pk_flavour_preferences PRIMARY KEY (flavour_preferences_id),

	CONSTRAINT fk_flavour_preferences_to_user FOREIGN KEY (user_email)
		REFERENCES "user" (email)
		ON DELETE CASCADE,
	CONSTRAINT fk_flavour_preferences_to_drink_version FOREIGN KEY (drink_version_id)
		REFERENCES drink_version (drink_version_id)
		ON DELETE CASCADE,

	CONSTRAINT unique_flavour_preferences_user UNIQUE (user_email),
	CONSTRAINT unique_flavour_preferences_drink_version UNIQUE (drink_version_id),

	CONSTRAINT check_flavour_preferences_owner CHECK (
		(user_email IS NULL) <> (drink_version_id IS NULL)
	),
	CONSTRAINT check_strength CHECK (
		strength BETWEEN 0 AND 1
	),
	CONSTRAINT check_flavour_levels CHECK (
		sweetness BETWEEN 0 AND 10
		AND sourness BETWEEN 0 AND 10
		AND spiciness BETWEEN 0 AND 10
		AND bitterness BETWEEN 0 AND 10
		AND fruitiness BETWEEN 0 AND 10
		AND herbalness BETWEEN 0 AND 10
		AND smokiness BETWEEN 0 AND 10
		AND fizziness BETWEEN 0 AND 10
	)
);


-- Table: 			Ingredient
-- Requirements: 	R14, R17, R18, R19, R20, R55
CREATE TABLE ingredient (
	name			varchar(100),
	strength		decimal(4, 3)	NOT NULL,
	sweetness		integer			NOT NULL,
	sourness		integer			NOT NULL,
	spiciness		integer			NOT NULL,
	bitterness		integer			NOT NULL,
	fruitiness		integer			NOT NULL,
	herbalness		integer			NOT NULL,
	smokiness		integer			NOT NULL,
	fizziness		integer			NOT NULL,
	intensity		integer			NOT NULL,
	liquid_status	liquid_status	NOT NULL,
	base_spirit		base_spirit		DEFAULT NULL,

	CONSTRAINT pk_ingredient PRIMARY KEY (name),

	CONSTRAINT check_name CHECK (
		TRIM(name) <> ''
	),
	CONSTRAINT check_strength CHECK (
		strength BETWEEN 0 AND 1
	),
	CONSTRAINT check_flavour_levels CHECK (
		sweetness BETWEEN 0 AND 10
		AND sourness BETWEEN 0 AND 10
		AND spiciness BETWEEN 0 AND 10
		AND bitterness BETWEEN 0 AND 10
		AND fruitiness BETWEEN 0 AND 10
		AND herbalness BETWEEN 0 AND 10
		AND smokiness BETWEEN 0 AND 10
		AND fizziness BETWEEN 0 AND 10
	),
	CONSTRAINT check_intensity CHECK (
		intensity BETWEEN 0 AND 10
	),
	CONSTRAINT check_base_spirit CHECK (
		base_spirit IS NULL
		OR (strength > 0 AND liquid_status = 'liquid')
	)
);


-- Table: 			Ingredient_Pair
-- Requirements: 	R21, R22
CREATE TABLE ingredient_pair (
	ingredient_pair_id		integer,
	first_ingredient_name	varchar(100)	NOT NULL,
	second_ingredient_name	varchar(100)	NOT NULL,
	compatibility			decimal(3, 2)	NOT NULL,

	CONSTRAINT pk_ingredient_pair PRIMARY KEY (ingredient_pair_id),

	CONSTRAINT fk_ingredient_pair_first_to_ingredient FOREIGN KEY (first_ingredient_name)
		REFERENCES ingredient (name)
		ON DELETE CASCADE,
	CONSTRAINT fk_ingredient_pair_second_to_ingredient FOREIGN KEY (second_ingredient_name)
		REFERENCES ingredient (name)
		ON DELETE CASCADE,

	CONSTRAINT unique_ingredient_pair UNIQUE (first_ingredient_name, second_ingredient_name),

	CONSTRAINT check_ingredient_pair_order CHECK (
		first_ingredient_name < second_ingredient_name
	),
	CONSTRAINT check_compatibility CHECK (
		compatibility BETWEEN 0 AND 1
	)
);


-- Table: 			Version_Ingredient
-- Requirements: 	R23, R24
CREATE TABLE version_ingredient (
	version_ingredient_id	integer,
	drink_version_id		integer			NOT NULL,
	ingredient_name			varchar(100)	NOT NULL,
	amount					integer			NOT NULL,

	CONSTRAINT pk_version_ingredient PRIMARY KEY (version_ingredient_id),

	CONSTRAINT fk_version_ingredient_to_drink_version FOREIGN KEY (drink_version_id)
		REFERENCES drink_version (drink_version_id)
		ON DELETE CASCADE,
	CONSTRAINT fk_version_ingredient_to_ingredient FOREIGN KEY (ingredient_name)
		REFERENCES ingredient (name),

	CONSTRAINT unique_version_ingredient UNIQUE (drink_version_id, ingredient_name),

	CONSTRAINT check_amount CHECK (
		amount > 0
	)
);


-- Table: 			Review
-- Requirements: 	R40, R41, R42, R53
CREATE TABLE review (
	review_id				integer,
	user_email				varchar(100)	NOT NULL,
	drink_version_id		integer			NOT NULL,
	number_of_stars			integer			NOT NULL,
	notes					varchar(1000)	DEFAULT NULL,
	date_of_creation		timestamp		NOT NULL	DEFAULT CURRENT_TIMESTAMP,
	sweetness_perception	perception		NOT NULL	DEFAULT 'not_rated',
	sourness_perception		perception		NOT NULL	DEFAULT 'not_rated',
	bitterness_perception	perception		NOT NULL	DEFAULT 'not_rated',
	strength_perception		perception		NOT NULL	DEFAULT 'not_rated',

	CONSTRAINT pk_review PRIMARY KEY (review_id),

	CONSTRAINT fk_review_to_user FOREIGN KEY (user_email)
		REFERENCES "user" (email)
		ON DELETE CASCADE,
	CONSTRAINT fk_review_to_drink_version FOREIGN KEY (drink_version_id)
		REFERENCES drink_version (drink_version_id)
		ON DELETE CASCADE,

	CONSTRAINT check_number_of_stars CHECK (
		number_of_stars BETWEEN 1 AND 5
	)
);


-- Table: 			Like
-- Requirements: 	R45, R53
CREATE TABLE "like" (
	like_id			integer,
	user_email		varchar(100)	NOT NULL,
	ingredient_name	varchar(100)	NOT NULL,

	CONSTRAINT pk_like PRIMARY KEY (like_id),

	CONSTRAINT fk_like_to_user FOREIGN KEY (user_email)
		REFERENCES "user" (email)
		ON DELETE CASCADE,
	CONSTRAINT fk_like_to_ingredient FOREIGN KEY (ingredient_name)
		REFERENCES ingredient (name)
		ON DELETE CASCADE,

	CONSTRAINT unique_like UNIQUE (user_email, ingredient_name)
);


-- Table: 			Album
-- Requirements: 	R46, R47, R48, R51, R53
CREATE TABLE album (
	album_id			integer,
	user_email			varchar(100)	NOT NULL,
	name				varchar(100)	NOT NULL,
	icon				varchar(255)	DEFAULT NULL,
	photo				varchar(255)	DEFAULT NULL,
	kind				album_kind		NOT NULL	DEFAULT 'custom',
	public_status		public_status	NOT NULL	DEFAULT 'private',
	date_of_creation	timestamp		NOT NULL	DEFAULT CURRENT_TIMESTAMP,

	CONSTRAINT pk_album PRIMARY KEY (album_id),

	CONSTRAINT fk_album_to_user FOREIGN KEY (user_email)
		REFERENCES "user" (email)
		ON DELETE CASCADE,

	CONSTRAINT check_name CHECK (
		TRIM(name) <> ''
	)
);

CREATE UNIQUE INDEX unique_album_system_kind ON album (user_email, kind)
	WHERE kind <> 'custom';


-- Table: 			Album_Entry
-- Requirements: 	R49, R50
CREATE TABLE album_entry (
	album_entry_id	integer,
	album_id		integer		NOT NULL,
	drink_id		integer		NOT NULL,
	date_of_adding	timestamp	NOT NULL	DEFAULT CURRENT_TIMESTAMP,

	CONSTRAINT pk_album_entry PRIMARY KEY (album_entry_id),

	CONSTRAINT fk_album_entry_to_album FOREIGN KEY (album_id)
		REFERENCES album (album_id)
		ON DELETE CASCADE,
	CONSTRAINT fk_album_entry_to_drink FOREIGN KEY (drink_id)
		REFERENCES drink (drink_id)
		ON DELETE CASCADE,

	CONSTRAINT unique_album_entry UNIQUE (album_id, drink_id)
);


-- Indexes: 		Search, filters and deletion of a User
-- Requirements: 	NFR06, NFR09
CREATE INDEX index_ingredient_base_spirit ON ingredient (base_spirit);
CREATE INDEX index_drink_lower_name ON drink (LOWER(name) varchar_pattern_ops);
CREATE INDEX index_drink_version_author_email ON drink_version (author_email);
CREATE INDEX index_drink_version_base_drink_version_id ON drink_version (base_drink_version_id);
CREATE INDEX index_version_ingredient_ingredient_name ON version_ingredient (ingredient_name);
CREATE INDEX index_ingredient_pair_second_ingredient_name ON ingredient_pair (second_ingredient_name);
CREATE INDEX index_review_drink_version_id ON review (drink_version_id);
CREATE INDEX index_review_user_email ON review (user_email);
CREATE INDEX index_like_ingredient_name ON "like" (ingredient_name);
CREATE INDEX index_album_user_email ON album (user_email);
CREATE INDEX index_album_entry_drink_id ON album_entry (drink_id);
CREATE INDEX index_passkey_user_email ON passkey (user_email);


-- View: 			Drink_Version_Details
-- Requirements: 	R25, R26, R27, R28, R29, R30, R31, R35, R36, R37
CREATE VIEW drink_version_details AS
SELECT
	dv.drink_version_id,
	ROUND(utils.fn_calculate_strength(m.names, m.amounts), 3)						AS strength,
	COALESCE(utils.fn_calculate_strength(m.names, m.amounts), 0) = 0				AS is_mocktail,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'sweetness'), 2)		AS sweetness,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'sourness'), 2)		AS sourness,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'spiciness'), 2)		AS spiciness,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'bitterness'), 2)		AS bitterness,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'fruitiness'), 2)		AS fruitiness,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'herbalness'), 2)		AS herbalness,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'smokiness'), 2)		AS smokiness,
	ROUND(utils.fn_calculate_flavour(m.names, m.amounts, 'fizziness'), 2)		AS fizziness,
	ROUND(utils.fn_calculate_compatibility_score(m.names), 2)					AS compatibility_score,
	ROUND(utils.fn_calculate_score(m.names, m.amounts, fp.flavour_preferences_id), 2)	AS score
FROM drink_version dv
CROSS JOIN LATERAL (
	SELECT
		utils.fn_get_drink_version_ingredient_names(dv.drink_version_id)	AS names,
		utils.fn_get_drink_version_amounts(dv.drink_version_id)			AS amounts
) m
LEFT JOIN flavour_preferences fp ON fp.drink_version_id = dv.drink_version_id;


-- View: 			Drink_Details
-- Requirements: 	R07, R14, R43, R44, R55
CREATE VIEW drink_details AS
SELECT
	d.drink_id,
	utils.fn_get_drink_base_spirits(d.drink_id)	AS base_spirits,
	(
		SELECT COUNT(*) FROM review r
		JOIN drink_version dv ON dv.drink_version_id = r.drink_version_id
		WHERE dv.drink_id = d.drink_id
	) + (
		SELECT COUNT(*) FROM album_entry ae
		WHERE ae.drink_id = d.drink_id
	)	AS popularity,
	(
		SELECT ROUND(AVG(r.number_of_stars), 2) FROM review r
		JOIN drink_version dv ON dv.drink_version_id = r.drink_version_id
		WHERE dv.drink_id = d.drink_id
	)	AS average_rating
FROM drink d;


-- View: 			Album_Details
-- Requirements: 	R48, R50
CREATE VIEW album_details AS
SELECT
	a.album_id,
	COALESCE(a.icon, 'default_album_icon')	AS icon,
	COUNT(ae.album_entry_id)				AS number_of_drinks
FROM album a
LEFT JOIN album_entry ae ON ae.album_id = a.album_id
GROUP BY a.album_id;


-- View: 			Public_Album
-- Requirements: 	R06, R52
CREATE VIEW public_album AS
SELECT
	a.album_id,
	a.name,
	ad.icon,
	a.photo,
	a.kind,
	ad.number_of_drinks,
	u.username
FROM album a
JOIN album_details ad ON ad.album_id = a.album_id
JOIN "user" u ON u.email = a.user_email
WHERE a.public_status = 'public';


-- View: 			Public_Album_Entry
-- Requirements: 	R06, R52
CREATE VIEW public_album_entry AS
SELECT
	ae.album_id,
	ae.drink_id,
	ae.date_of_adding
FROM album_entry ae
JOIN album a ON a.album_id = ae.album_id
WHERE a.public_status = 'public';
