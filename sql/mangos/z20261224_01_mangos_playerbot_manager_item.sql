-- CMaNGOS Classic 1.12 / classicmangos.item_template
-- Create the PlayerBots manager item as a copy of Hearthstone:
--   entry 50000 (checked unused; existing max entry was 25818)
--   name / icon changed, harmless existing no-description spell 18282 ("Dummy Spell")
--   description cleared; handler logic is in modules/mod-playerbots-lua/lua/playerbots_manager.lua
--
-- Preconditions verified on live classicmangos:
--   item_template entry 50000 is free; spell 18282 exists and is the instant,
--   zero-mana, no-aura "假人法术 / Dummy Spell" with no client description or tooltip.
-- The Lua ITEM_EVENT_ON_USE handler returns false, so 18282 never actually casts.
--
-- Idempotent: custom_sql_patch_history prevents a second insert. If 50000 already
-- exists on another DB before this patch, INSERT fails and nothing is overwritten.

CREATE TABLE IF NOT EXISTS `custom_sql_patch_history` (
  `patch_id` varchar(100) NOT NULL,
  `applied_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `description` varchar(255) NOT NULL DEFAULT '',
  PRIMARY KEY (`patch_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

START TRANSACTION;

SET @patch_id = 'z20261224_01_mangos_playerbot_manager_item';
SET @already_applied = (
  SELECT COUNT(*) FROM `custom_sql_patch_history` WHERE `patch_id` = @patch_id
);

DROP TEMPORARY TABLE IF EXISTS `tmp_playerbot_manager_item_50000`;
CREATE TEMPORARY TABLE `tmp_playerbot_manager_item_50000` AS
  SELECT * FROM `item_template` WHERE `entry` = 6948 AND @already_applied = 0;

UPDATE `tmp_playerbot_manager_item_50000`
SET
  `entry` = 50000,
  `name` = '机器人管理器',
  `displayid` = 15150,              -- Gnomish Universal Remote icon, distinct from Hearthstone 6418
  `spellid_1` = 18282,              -- Dummy Spell / 假人法术: instant, harmless, no description
  `spelltrigger_1` = 0,
  `spellcharges_1` = 0,
  `spellcooldown_1` = -1,
  `spellcategory_1` = 0,
  `spellcategorycooldown_1` = -1,
  `description` = ''                -- no item description text
WHERE @already_applied = 0;

INSERT INTO `item_template`
  SELECT * FROM `tmp_playerbot_manager_item_50000`
  WHERE @already_applied = 0;

DROP TEMPORARY TABLE IF EXISTS `tmp_playerbot_manager_item_50000`;

INSERT INTO `custom_sql_patch_history` (`patch_id`, `description`)
VALUES (@patch_id, 'PlayerBots manager item entry 50000: Hearthstone copy, icon 15150, harmless spell 18282, no description')
ON DUPLICATE KEY UPDATE `patch_id` = VALUES(`patch_id`);

COMMIT;
