DROP SCHEMA IF EXISTS tests CASCADE;


DROP VIEW IF EXISTS public_album_entry;
DROP VIEW IF EXISTS public_album;
DROP VIEW IF EXISTS album_details;
DROP VIEW IF EXISTS drink_details;
DROP VIEW IF EXISTS drink_version_details;


DROP TABLE IF EXISTS album_entry;
DROP TABLE IF EXISTS album;
DROP TABLE IF EXISTS "like";
DROP TABLE IF EXISTS review;
DROP TABLE IF EXISTS version_ingredient;
DROP TABLE IF EXISTS ingredient_pair;
DROP TABLE IF EXISTS ingredient;
DROP TABLE IF EXISTS flavour_preferences;
DROP TABLE IF EXISTS drink_version;
DROP TABLE IF EXISTS drink;
DROP TABLE IF EXISTS passkey;
DROP TABLE IF EXISTS "user";


DROP TYPE IF EXISTS public_status;
DROP TYPE IF EXISTS album_kind;
DROP TYPE IF EXISTS perception;
DROP TYPE IF EXISTS liquid_status;
DROP TYPE IF EXISTS base_spirit;


DROP SCHEMA IF EXISTS utils CASCADE;


DROP FUNCTION IF EXISTS fn_validate_drink_having_version_at_insertion();
DROP FUNCTION IF EXISTS fn_validate_drink_version_number();
DROP FUNCTION IF EXISTS fn_validate_drink_version_base();
DROP FUNCTION IF EXISTS fn_validate_drink_version_branch();
DROP FUNCTION IF EXISTS fn_validate_drink_version_immutability();
DROP FUNCTION IF EXISTS fn_validate_drink_version_having_ingredients_at_insertion();
DROP FUNCTION IF EXISTS fn_validate_drink_version_having_ingredients_at_modification();
DROP FUNCTION IF EXISTS fn_validate_user_having_flavour_preferences();
DROP FUNCTION IF EXISTS fn_validate_drink_version_having_flavour_preferences();
DROP FUNCTION IF EXISTS fn_validate_flavour_preferences_owner_at_modification();
DROP FUNCTION IF EXISTS fn_validate_user_having_system_albums();
DROP FUNCTION IF EXISTS fn_validate_system_album_modification();
DROP FUNCTION IF EXISTS fn_validate_new_album_private();
DROP FUNCTION IF EXISTS fn_add_drink_to_your_drinks_album();
DROP FUNCTION IF EXISTS fn_validate_your_drinks_album_entry();
