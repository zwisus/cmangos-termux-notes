-- CMaNGOS Classic 1.12 / classicmangos.item_template
-- Custom patch: ordinary backpack capacity +6; all stackable items (>1) set to 200.
--
-- Ordinary bags are identified by:
--   class = 1 (container), subclass = 0 (generic bag), BagFamily = 0, ContainerSlots > 0
-- Excluded special containers:
--   class = 11 quivers / ammunition pouches, class 1 subclasses 1/2/3
--   (soul bags, herb bags, enchanting bags), and any BagFamily != 0.
--
-- The patch is one-shot/idempotent using custom_sql_patch_history: a second run
-- does not add another +6 or change anything. Stackable is set to exactly 200
-- for every row with stackable > 1, including existing 250/255 values.

CREATE TABLE IF NOT EXISTS `custom_sql_patch_history` (
  `patch_id` varchar(100) NOT NULL,
  `applied_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `description` varchar(255) NOT NULL DEFAULT '',
  PRIMARY KEY (`patch_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

START TRANSACTION;

SET @patch_id = 'z20261221_01_mangos_bag_capacity_plus6_stackable_200';
SET @already_applied = (
  SELECT COUNT(*) FROM `custom_sql_patch_history` WHERE `patch_id` = @patch_id
);

-- 83 ordinary bags in the current classic-db; special bags are not touched.
UPDATE `item_template`
SET `ContainerSlots` = `ContainerSlots` + 6
WHERE @already_applied = 0
  AND `class` = 1
  AND `subclass` = 0
  AND `BagFamily` = 0
  AND `ContainerSlots` > 0;

-- 2319 rows in the current classic-db (stackable values 2..255).
UPDATE `item_template`
SET `stackable` = 200
WHERE @already_applied = 0
  AND `stackable` > 1;

INSERT INTO `custom_sql_patch_history` (`patch_id`, `description`)
VALUES (@patch_id, 'Ordinary bag ContainerSlots +6; all item_template.stackable > 1 set to 200')
ON DUPLICATE KEY UPDATE `patch_id` = VALUES(`patch_id`);

COMMIT;
