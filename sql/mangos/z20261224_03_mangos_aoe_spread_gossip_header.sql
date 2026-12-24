-- CMaNGOS Classic 1.12 / classicmangos.npc_text + locales_npc_text
-- Header 59111 for the manager's AoE attack spread switch page.
-- IDs 59100..59110 are from z20261224_02; 59111 is unused (verified).
-- Idempotent via custom_sql_patch_history.

START TRANSACTION;

SET @patch_id = 'z20261224_03_mangos_aoe_spread_gossip_header';
SET @already_applied = (
  SELECT COUNT(*) FROM `custom_sql_patch_history` WHERE `patch_id` = @patch_id
);

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59111,
  'AoE 攻击脚本$B$B总开关默认关闭；可分别管理普通攻击、技能、远程扩散：',
  'AoE 攻击脚本$B$B总开关默认关闭；可分别管理普通攻击、技能、远程扩散：',
  0, 1
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59111,
  'AoE 攻击脚本$B$B总开关默认关闭；可分别管理普通攻击、技能、远程扩散：',
  'AoE 攻击脚本$B$B总开关默认关闭；可分别管理普通攻击、技能、远程扩散：'
WHERE @already_applied = 0;

INSERT INTO `custom_sql_patch_history` (`patch_id`, `description`)
VALUES (@patch_id, 'PlayerBots manager AoE attack spread switch gossip header 59111')
ON DUPLICATE KEY UPDATE `patch_id` = VALUES(`patch_id`);

COMMIT;
