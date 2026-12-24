-- CMaNGOS Classic 1.12 / classicmangos.npc_text + locales_npc_text
-- Custom header texts for the item-50000 PlayerBots manager gossip window.
-- IDs 59100..59110 are unused in the live classicmangos database (verified before insert).
-- The window itself is built in Lua with Player:GossipMenuAddItem/GossipSendMenu(header, item).
-- Locale 4 is zhCN in this CMaNGOS world database; English/default columns also hold the
-- same Chinese text so any client locale sees a readable header.
--
-- Idempotent via custom_sql_patch_history. Existing rows are never overwritten: the plain
-- INSERT would fail on a pre-existing ID instead of clobbering another author's text.

CREATE TABLE IF NOT EXISTS `custom_sql_patch_history` (
  `patch_id` varchar(100) NOT NULL,
  `applied_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `description` varchar(255) NOT NULL DEFAULT '',
  PRIMARY KEY (`patch_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

START TRANSACTION;

SET @patch_id = 'z20261224_02_mangos_playerbot_manager_gossip_ui';
SET @already_applied = (
  SELECT COUNT(*) FROM `custom_sql_patch_history` WHERE `patch_id` = @patch_id
);

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59100, '机器人管理器$B$B点击下面的选项打开功能窗口；所有操作都在本窗口完成。', '机器人管理器$B$B点击下面的选项打开功能窗口；所有操作都在本窗口完成。', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59101, '我的机器人$B$B选择要管理的机器人：', '我的机器人$B$B选择要管理的机器人：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59102, '随机机器人$B$B选择要管理的机器人：', '随机机器人$B$B选择要管理的机器人：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59103, '机器人操作$B$B选择动作：', '机器人操作$B$B选择动作：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59104, '下指令$B$B选择要发送给机器人的指令：', '下指令$B$B选择要发送给机器人的指令：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59105, '全局管理$B$B调整随机机器人系统（需要 GM 权限）：', '全局管理$B$B调整随机机器人系统（需要 GM 权限）：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59106, '作弊 / 辅助$B$B点击开关切换；仅用于自己的测试机器人：', '作弊 / 辅助$B$B点击开关切换；仅用于自己的测试机器人：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59107, '诊断$B$B实时查看当前机器人状态：', '诊断$B$B实时查看当前机器人状态：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59108, '添加 / 创建 / 高级$B$B点击带“输入”的选项，会弹出文本输入框：', '添加 / 创建 / 高级$B$B点击带“输入”的选项，会弹出文本输入框：', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59109, '帮助 / 关于$B$B机器人管理器 v2.0 对话窗口', '帮助 / 关于$B$B机器人管理器 v2.0 对话窗口', 0, 1
WHERE @already_applied = 0;

INSERT INTO `npc_text` (`ID`, `text0_0`, `text0_1`, `lang0`, `prob0`)
SELECT 59110, '命令输出$B$B返回内容：', '命令输出$B$B返回内容：', 0, 1
WHERE @already_applied = 0;

-- zhCN locale (loc4) text for the gossip window headers.
INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59100, '机器人管理器$B$B点击下面的选项打开功能窗口；所有操作都在本窗口完成。', '机器人管理器$B$B点击下面的选项打开功能窗口；所有操作都在本窗口完成。'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59101, '我的机器人$B$B选择要管理的机器人：', '我的机器人$B$B选择要管理的机器人：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59102, '随机机器人$B$B选择要管理的机器人：', '随机机器人$B$B选择要管理的机器人：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59103, '机器人操作$B$B选择动作：', '机器人操作$B$B选择动作：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59104, '下指令$B$B选择要发送给机器人的指令：', '下指令$B$B选择要发送给机器人的指令：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59105, '全局管理$B$B调整随机机器人系统（需要 GM 权限）：', '全局管理$B$B调整随机机器人系统（需要 GM 权限）：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59106, '作弊 / 辅助$B$B点击开关切换；仅用于自己的测试机器人：', '作弊 / 辅助$B$B点击开关切换；仅用于自己的测试机器人：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59107, '诊断$B$B实时查看当前机器人状态：', '诊断$B$B实时查看当前机器人状态：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59108, '添加 / 创建 / 高级$B$B点击带“输入”的选项，会弹出文本输入框：', '添加 / 创建 / 高级$B$B点击带“输入”的选项，会弹出文本输入框：'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59109, '帮助 / 关于$B$B机器人管理器 v2.0 对话窗口', '帮助 / 关于$B$B机器人管理器 v2.0 对话窗口'
WHERE @already_applied = 0;

INSERT INTO `locales_npc_text` (`entry`, `Text0_0_loc4`, `Text0_1_loc4`)
SELECT 59110, '命令输出$B$B返回内容：', '命令输出$B$B返回内容：'
WHERE @already_applied = 0;

INSERT INTO `custom_sql_patch_history` (`patch_id`, `description`)
VALUES (@patch_id, 'PlayerBots manager gossip window headers npc_text 59100..59110 + zhCN locale4')
ON DUPLICATE KEY UPDATE `patch_id` = VALUES(`patch_id`);

COMMIT;
