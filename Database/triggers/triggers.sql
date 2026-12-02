-- Purpose: 	 Ensure that drink in the moment of insertion has a drink version.
-- Description:  Trigger checks, whether drink in the moment of the transaction
--				 COMMIT, already has at least one drink_version assigned to it.
--				 If the drink was deleted in the same transaction, there is
--				 nothing to check.
-- Requirements: R08
CREATE FUNCTION fn_validate_drink_having_version_at_insertion()
RETURNS TRIGGER AS $fn_validate_drink_having_version_at_insertion$
DECLARE
	drink_still_exists boolean := EXISTS (
		SELECT 1 FROM drink d
		WHERE d.drink_id = NEW.drink_id
	);
	drink_versions_count integer :=
		utils.fn_count_drink_versions(NEW.drink_id);
BEGIN
	IF NOT drink_still_exists THEN
		RETURN NULL;
	END IF;

	IF drink_versions_count < 1 THEN
		RAISE EXCEPTION 'Drink % must have at least one drink version!',
			NEW.drink_id;
	END IF;

	RETURN NULL;
END;
$fn_validate_drink_having_version_at_insertion$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_validate_drink_having_version_at_insertion
AFTER INSERT ON drink
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_having_version_at_insertion();


-- Purpose: 	Ensure that version numbers of a drink are consecutive.
-- Description: Trigger checks, whether drink_version that is being inserted,
--				has the version number greater by one than the highest version
--				number of its drink, or 1 for the first drink_version. If it
--				doesn't, then dbms raises an exception, that informs about it.
-- Requirements: R08, R10
CREATE FUNCTION fn_validate_drink_version_number()
RETURNS TRIGGER AS $fn_validate_drink_version_number$
DECLARE
	expected_version_number integer :=
		utils.fn_get_highest_version_number(NEW.drink_id, NEW.drink_version_id) + 1;
BEGIN
	IF NEW.version_number <> expected_version_number THEN
		RAISE EXCEPTION 'Drink version % must have the version number %, not %!',
			NEW.drink_version_id, expected_version_number, NEW.version_number;
	END IF;

	RETURN NEW;
END;
$fn_validate_drink_version_number$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_drink_version_number
BEFORE INSERT ON drink_version
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_version_number();


-- Purpose: 	Ensure that drink version is based on an earlier version of the
--				same drink.
-- Description: Trigger checks, whether the first drink_version of a drink is
--				not based on any drink_version, and whether the drink_version,
--				on which an inserted drink_version is based, belongs to the same
--				drink and has a lower version number. If it doesn't, then dbms
--				raises an exception, that informs about it.
-- Requirements: R11
CREATE FUNCTION fn_validate_drink_version_base()
RETURNS TRIGGER AS $fn_validate_drink_version_base$
DECLARE
	base_drink_version drink_version := (
		SELECT dv FROM drink_version dv
		WHERE dv.drink_version_id = NEW.base_drink_version_id
	);
BEGIN
	IF NEW.version_number = 1 AND NEW.base_drink_version_id IS NOT NULL THEN
		RAISE EXCEPTION 'The first drink version % of drink % cannot be based on another drink version!',
			NEW.drink_version_id, NEW.drink_id;
	END IF;

	IF base_drink_version.drink_id <> NEW.drink_id
	OR base_drink_version.version_number >= NEW.version_number THEN
		RAISE EXCEPTION 'Drink version % must be based on an earlier version of drink %!',
			NEW.drink_version_id, NEW.drink_id;
	END IF;

	RETURN NEW;
END;
$fn_validate_drink_version_base$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_drink_version_base
BEFORE INSERT ON drink_version
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_version_base();


-- Purpose: 	Ensure that a branch is continued only from its latest version.
-- Description: Trigger checks, whether drink_version that is being inserted
--				into a branch, that already has drink versions, is based on the
--				latest drink_version of that branch. If it isn't, then dbms
--				raises an exception, that informs about it.
-- Requirements: R12
CREATE FUNCTION fn_validate_drink_version_branch()
RETURNS TRIGGER AS $fn_validate_drink_version_branch$
DECLARE
	latest_branch_drink_version_id integer := utils.fn_get_latest_branch_drink_version_id(
		NEW.drink_id, NEW.branch, NEW.drink_version_id
	);
BEGIN
	IF latest_branch_drink_version_id IS NOT NULL
	AND NEW.base_drink_version_id IS DISTINCT FROM latest_branch_drink_version_id THEN
		RAISE EXCEPTION 'Branch % of drink % can be continued only from its latest drink version %!',
			NEW.branch, NEW.drink_id, latest_branch_drink_version_id;
	END IF;

	RETURN NEW;
END;
$fn_validate_drink_version_branch$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_drink_version_branch
BEFORE INSERT ON drink_version
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_version_branch();


-- Purpose: 	Ensure that a saved drink version never changes.
-- Description: Trigger checks, whether drink_version that is being updated,
--				changes anything else than removing its author, which happens,
--				when the author deletes its account. A change of a drink is
--				saved as a new drink_version. If it does, then dbms raises an
--				exception, that informs about it.
-- Requirements: R09, R16, R53
CREATE FUNCTION fn_validate_drink_version_immutability()
RETURNS TRIGGER AS $fn_validate_drink_version_immutability$
BEGIN
	IF (NEW.drink_version_id, NEW.drink_id, NEW.version_number, NEW.name, NEW.branch,
		NEW.message, NEW.date_of_creation, NEW.base_drink_version_id)
		IS DISTINCT FROM
		(OLD.drink_version_id, OLD.drink_id, OLD.version_number, OLD.name, OLD.branch,
		OLD.message, OLD.date_of_creation, OLD.base_drink_version_id)
	OR (NEW.author_email IS DISTINCT FROM OLD.author_email AND NEW.author_email IS NOT NULL) THEN
		RAISE EXCEPTION 'Drink version % cannot be changed, a change is saved as a new drink version!',
			OLD.drink_version_id;
	END IF;

	RETURN NEW;
END;
$fn_validate_drink_version_immutability$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_drink_version_immutability
BEFORE UPDATE ON drink_version
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_version_immutability();


-- Purpose: 	 Ensure that drink version in the moment of insertion contains
--				 an ingredient.
-- Description:  Trigger checks, whether drink_version in the moment of the
--				 transaction COMMIT, already contains at least one ingredient.
--				 If the drink_version was deleted in the same transaction, there
--				 is nothing to check.
-- Requirements: R23
CREATE FUNCTION fn_validate_drink_version_having_ingredients_at_insertion()
RETURNS TRIGGER AS $fn_validate_drink_version_having_ingredients_at_insertion$
DECLARE
	drink_version_still_exists boolean := EXISTS (
		SELECT 1 FROM drink_version dv
		WHERE dv.drink_version_id = NEW.drink_version_id
	);
	ingredients_count integer :=
		utils.fn_count_drink_version_ingredients(NEW.drink_version_id);
BEGIN
	IF NOT drink_version_still_exists THEN
		RETURN NULL;
	END IF;

	IF ingredients_count < 1 THEN
		RAISE EXCEPTION 'Drink version % must contain at least one ingredient!',
			NEW.drink_version_id;
	END IF;

	RETURN NULL;
END;
$fn_validate_drink_version_having_ingredients_at_insertion$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_validate_drink_version_having_ingredients_at_insertion
AFTER INSERT ON drink_version
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_version_having_ingredients_at_insertion();


-- Purpose: 	 Ensure that drink version after removal of an ingredient still
--				 contains an ingredient.
-- Description:  Trigger checks, in the moment of the transaction COMMIT,
--				 whether the drink_version of the modified or removed
--				 version_ingredient, still contains at least one ingredient. If
--				 the drink_version was deleted together with its ingredients,
--				 there is nothing to check.
-- Requirements: R23
CREATE FUNCTION fn_validate_drink_version_having_ingredients_at_modification()
RETURNS TRIGGER AS $fn_validate_drink_version_having_ingredients_at_modification$
DECLARE
	drink_version_still_exists boolean := EXISTS (
		SELECT 1 FROM drink_version dv
		WHERE dv.drink_version_id = OLD.drink_version_id
	);
	remaining_ingredients_count integer :=
		utils.fn_count_drink_version_ingredients(OLD.drink_version_id);
BEGIN
	IF NOT drink_version_still_exists THEN
		RETURN NULL;
	END IF;

	IF remaining_ingredients_count < 1 THEN
		RAISE EXCEPTION 'Drink version % must contain at least one ingredient!',
			OLD.drink_version_id;
	END IF;

	RETURN NULL;
END;
$fn_validate_drink_version_having_ingredients_at_modification$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_validate_drink_version_having_ingredients_at_modification
AFTER DELETE OR UPDATE OF drink_version_id ON version_ingredient
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_version_having_ingredients_at_modification();


-- Purpose: 	 Ensure that user and drink version prefer flavour preferences.
-- Description:  Trigger checks, whether user or drink_version in the moment of
--				 the transaction COMMIT, already has its flavour_preferences.
--				 If it was deleted in the same transaction, there is nothing to
--				 check.
-- Requirements: R33, R34
CREATE FUNCTION fn_validate_user_having_flavour_preferences()
RETURNS TRIGGER AS $fn_validate_user_having_flavour_preferences$
DECLARE
	user_still_exists boolean := EXISTS (
		SELECT 1 FROM "user" u
		WHERE u.email = NEW.email
	);
	user_has_preferences boolean := EXISTS (
		SELECT 1 FROM flavour_preferences fp
		WHERE fp.user_email = NEW.email
	);
BEGIN
	IF user_still_exists AND NOT user_has_preferences THEN
		RAISE EXCEPTION 'User % must prefer exactly one flavour preferences!',
			NEW.email;
	END IF;

	RETURN NULL;
END;
$fn_validate_user_having_flavour_preferences$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_validate_user_having_flavour_preferences
AFTER INSERT ON "user"
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_validate_user_having_flavour_preferences();


CREATE FUNCTION fn_validate_drink_version_having_flavour_preferences()
RETURNS TRIGGER AS $fn_validate_drink_version_having_flavour_preferences$
DECLARE
	drink_version_still_exists boolean := EXISTS (
		SELECT 1 FROM drink_version dv
		WHERE dv.drink_version_id = NEW.drink_version_id
	);
	drink_version_has_preferences boolean := EXISTS (
		SELECT 1 FROM flavour_preferences fp
		WHERE fp.drink_version_id = NEW.drink_version_id
	);
BEGIN
	IF drink_version_still_exists AND NOT drink_version_has_preferences THEN
		RAISE EXCEPTION 'Drink version % must prefer exactly one flavour preferences!',
			NEW.drink_version_id;
	END IF;

	RETURN NULL;
END;
$fn_validate_drink_version_having_flavour_preferences$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_validate_drink_version_having_flavour_preferences
AFTER INSERT ON drink_version
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_validate_drink_version_having_flavour_preferences();


-- Purpose: 	 Ensure that flavour preferences are not taken from their owner.
-- Description:  Trigger checks, in the moment of the transaction COMMIT,
--				 whether the user or the drink_version, that owned the removed
--				 or moved flavour_preferences, still has its flavour
--				 preferences. If the owner was deleted, there is nothing to
--				 check.
-- Requirements: R33, R34
CREATE FUNCTION fn_validate_flavour_preferences_owner_at_modification()
RETURNS TRIGGER AS $fn_validate_flavour_preferences_owner_at_modification$
BEGIN
	IF OLD.user_email IS NOT NULL
	AND EXISTS (SELECT 1 FROM "user" u WHERE u.email = OLD.user_email)
	AND NOT EXISTS (SELECT 1 FROM flavour_preferences fp WHERE fp.user_email = OLD.user_email) THEN
		RAISE EXCEPTION 'User % must prefer exactly one flavour preferences!',
			OLD.user_email;
	END IF;

	IF OLD.drink_version_id IS NOT NULL
	AND EXISTS (SELECT 1 FROM drink_version dv WHERE dv.drink_version_id = OLD.drink_version_id)
	AND NOT EXISTS (SELECT 1 FROM flavour_preferences fp WHERE fp.drink_version_id = OLD.drink_version_id) THEN
		RAISE EXCEPTION 'Drink version % must prefer exactly one flavour preferences!',
			OLD.drink_version_id;
	END IF;

	RETURN NULL;
END;
$fn_validate_flavour_preferences_owner_at_modification$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_validate_flavour_preferences_owner_at_modification
AFTER DELETE OR UPDATE OF user_email, drink_version_id ON flavour_preferences
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_validate_flavour_preferences_owner_at_modification();


-- Purpose: 	 Ensure that every user has its system albums.
-- Description:  Trigger checks, whether user in the moment of the transaction
--				 COMMIT, owns one album of each kind favourites, to_check_out
--				 and your_drinks. If the user was deleted in the same
--				 transaction, there is nothing to check.
-- Requirements: R47
CREATE FUNCTION fn_validate_user_having_system_albums()
RETURNS TRIGGER AS $fn_validate_user_having_system_albums$
DECLARE
	user_still_exists boolean := EXISTS (
		SELECT 1 FROM "user" u
		WHERE u.email = NEW.email
	);
BEGIN
	IF user_still_exists AND utils.fn_count_user_system_albums(NEW.email) < 3 THEN
		RAISE EXCEPTION 'User % must own the favourites, to_check_out and your_drinks albums!',
			NEW.email;
	END IF;

	RETURN NULL;
END;
$fn_validate_user_having_system_albums$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_validate_user_having_system_albums
AFTER INSERT ON "user"
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION fn_validate_user_having_system_albums();


-- Purpose: 	Ensure that system albums cannot be deleted or changed into
--				other albums.
-- Description: Trigger checks, whether album that is being deleted or whose
--				kind or owner is being changed, is a favourites, to_check_out
--				or your_drinks album of a user, that still exists. If it is,
--				then dbms raises an exception, that informs about it. Albums of
--				a deleted user are deleted with it.
-- Requirements: R47, R48
CREATE FUNCTION fn_validate_system_album_modification()
RETURNS TRIGGER AS $fn_validate_system_album_modification$
DECLARE
	owner_still_exists boolean := EXISTS (
		SELECT 1 FROM "user" u
		WHERE u.email = OLD.user_email
	);
BEGIN
	IF OLD.kind <> 'custom' AND owner_still_exists
	AND (TG_OP = 'DELETE' OR NEW.kind <> OLD.kind OR NEW.user_email <> OLD.user_email) THEN
		RAISE EXCEPTION 'Album % of the kind % cannot be deleted or changed!',
			OLD.album_id, OLD.kind;
	END IF;

	IF TG_OP = 'DELETE' THEN
		RETURN OLD;
	END IF;

	RETURN NEW;
END;
$fn_validate_system_album_modification$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_system_album_modification
BEFORE DELETE OR UPDATE OF kind, user_email ON album
FOR EACH ROW
EXECUTE FUNCTION fn_validate_system_album_modification();


-- Purpose: 	Ensure that a new album is private.
-- Description: Trigger checks, whether album that is being inserted, has the
--				public status private. An album becomes public only, when its
--				owner shares it later. If it doesn't, then dbms raises an
--				exception, that informs about it.
-- Requirements: R51
CREATE FUNCTION fn_validate_new_album_private()
RETURNS TRIGGER AS $fn_validate_new_album_private$
BEGIN
	IF NEW.public_status <> 'private' THEN
		RAISE EXCEPTION 'New album % must be private!',
			NEW.album_id;
	END IF;

	RETURN NEW;
END;
$fn_validate_new_album_private$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_new_album_private
BEFORE INSERT ON album
FOR EACH ROW
EXECUTE FUNCTION fn_validate_new_album_private();


-- Purpose: 	Ensure that the your drinks album includes the drinks of its
--				owner.
-- Description: Trigger adds the drink of an inserted drink_version with an
--				author to the your_drinks album of the author, when the album
--				does not include it yet.
-- Requirements: R50
CREATE FUNCTION fn_add_drink_to_your_drinks_album()
RETURNS TRIGGER AS $fn_add_drink_to_your_drinks_album$
DECLARE
	your_drinks_album_id integer := (
		SELECT a.album_id FROM album a
		WHERE a.user_email = NEW.author_email
		AND a.kind = 'your_drinks'
	);
BEGIN
	IF your_drinks_album_id IS NOT NULL AND NOT EXISTS (
		SELECT 1 FROM album_entry ae
		WHERE ae.album_id = your_drinks_album_id
		AND ae.drink_id = NEW.drink_id
	) THEN
		INSERT INTO album_entry (album_entry_id, album_id, drink_id)
		VALUES (
			(SELECT COALESCE(MAX(ae.album_entry_id), 0) + 1 FROM album_entry ae),
			your_drinks_album_id,
			NEW.drink_id
		);
	END IF;

	RETURN NULL;
END;
$fn_add_drink_to_your_drinks_album$ LANGUAGE plpgsql;

CREATE TRIGGER trg_add_drink_to_your_drinks_album
AFTER INSERT ON drink_version
FOR EACH ROW
EXECUTE FUNCTION fn_add_drink_to_your_drinks_album();


-- Purpose: 	Ensure that the your drinks album includes only the drinks of
--				its owner.
-- Description: Trigger checks, whether album_entry that is being inserted
--				into or removed from a your_drinks album, keeps the album equal
--				to the drinks, that have a drink_version authored by its owner.
--				Entries of a deleted album or drink are removed with it. If it
--				doesn't, then dbms raises an exception, that informs about it.
-- Requirements: R50
CREATE FUNCTION fn_validate_your_drinks_album_entry()
RETURNS TRIGGER AS $fn_validate_your_drinks_album_entry$
DECLARE
	entry album_entry;
	owner_email varchar;
	drink_still_exists boolean;
BEGIN
	IF TG_OP = 'DELETE' THEN
		entry := OLD;
	ELSE
		entry := NEW;
	END IF;

	owner_email := utils.fn_get_album_owner_email(entry.album_id);
	drink_still_exists := EXISTS (
		SELECT 1 FROM drink d
		WHERE d.drink_id = entry.drink_id
	);

	IF utils.fn_get_album_kind(entry.album_id) IS DISTINCT FROM 'your_drinks' THEN
		RETURN entry;
	END IF;

	IF TG_OP = 'INSERT'
	AND NOT utils.fn_check_if_user_authors_drink(owner_email, entry.drink_id) THEN
		RAISE EXCEPTION 'Album % includes only the drinks authored by its owner, not drink %!',
			entry.album_id, entry.drink_id;
	END IF;

	IF TG_OP = 'DELETE' AND drink_still_exists
	AND utils.fn_check_if_user_authors_drink(owner_email, entry.drink_id) THEN
		RAISE EXCEPTION 'Drink % authored by the owner cannot be removed from album %!',
			entry.drink_id, entry.album_id;
	END IF;

	RETURN entry;
END;
$fn_validate_your_drinks_album_entry$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_your_drinks_album_entry
BEFORE INSERT OR DELETE ON album_entry
FOR EACH ROW
EXECUTE FUNCTION fn_validate_your_drinks_album_entry();
