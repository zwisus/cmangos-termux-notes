/*
 * This file is part of the CMaNGOS Project. See AUTHORS file for Copyright information
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software
 * Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA  02111-1307  USA
 */

#include "mod-aoe-loot.h"

#include <cstdio>
#include <string>

#include "Common.h"
#include "Log/Log.h"
#include "Loot/LootMgr.h"
#include "Entities/Player.h"
#include "Entities/Creature.h"
#include "Globals/SharedDefines.h"
#include "Grids/GridNotifiers.h"
#include "Grids/GridNotifiersImpl.h"
#include "Grids/CellImpl.h"

namespace
{
    // Loot radius in yards.
    float const AOE_LOOT_RANGE = 40.0f;

    // Upper bound per click to avoid a main-thread stall in very dense camps.
    uint32 const AOE_LOOT_MAX = 30;

    // Diagnostic switch: rebuild with true to log every candidate corpse.
    bool const AOE_LOOT_DEBUG = false;

    struct AoeLootRangeCheck
    {
        Player* player;
        float range;

        AoeLootRangeCheck(Player* p, float r) : player(p), range(r) {}

        bool operator()(Creature* creature) const
        {
            if (!creature)
                return false;

            if (creature->IsAlive())
                return false;

            return player->IsWithinDistInMap(creature, range);
        }
    };
}

namespace ModAoeLoot
{
    void OnLootCorpseOpened(Player* player, Loot* mainLoot)
    {
        if (!player || !mainLoot)
            return;

        // Only corpse loot. Chests, items, pickpocketing and skinning are untouched.
        if (mainLoot->GetLootType() != LOOT_CORPSE)
            return;

        // The corpse clicked by the player keeps its normal window flow.
        ObjectGuid const mainGuid = mainLoot->GetLootGuid();

        CreatureList corpses;
        AoeLootRangeCheck check(player, AOE_LOOT_RANGE);
        MaNGOS::CreatureListSearcher<AoeLootRangeCheck> searcher(corpses, check);
        Cell::VisitGridObjects(player, searcher, AOE_LOOT_RANGE);

        if (AOE_LOOT_DEBUG)
            sLog.outString("[AoeLoot] enter: player=%s map=%u range=%.0f dead=%u clicked=%s",
                          player->GetName(), player->GetMapId(), AOE_LOOT_RANGE,
                          uint32(corpses.size()), mainGuid.GetString().c_str());

        uint32 processed = 0;
        uint32 stored = 0;

        for (CreatureList::const_iterator itr = corpses.begin(); itr != corpses.end(); ++itr)
        {
            Creature* creature = *itr;
            if (!creature)
                continue;

            if (creature->GetObjectGuid() == mainGuid)
                continue;

            Loot* loot = creature->m_loot;

            if (AOE_LOOT_DEBUG)
                sLog.outString("[AoeLoot]   %s entry=%u dist=%.1f loot=%d type=%d owner=%u gold=%u canLoot=%d looted=%d",
                              creature->GetGuidStr().c_str(),
                              creature->GetEntry(),
                              player->GetDistance(creature),
                              loot ? 1 : 0,
                              loot ? int(loot->GetLootType()) : -1,
                              loot ? uint32(loot->GetOwnerSet().size()) : 0,
                              loot ? loot->GetGoldAmount() : 0,
                              loot ? int(loot->CanLoot(player)) : 0,
                              loot ? int(loot->IsLootedFor(player)) : 0);

            if (!loot)
                continue;

            // Only normal corpse loot; leave skinning/pickpocketing/chests alone.
            if (loot->GetLootType() != LOOT_CORPSE)
                continue;

            // Leave active group rolls to the core.
            if (loot->HasPendingRoll())
                continue;

            // Respect owner/group/master-loot rights through the core's own check.
            if (!loot->CanLoot(player))
                continue;

            // Nothing left for this player.
            if (loot->IsLootedFor(player))
                continue;

            if (processed >= AOE_LOOT_MAX)
                break;

            ++processed;

            if (AOE_LOOT_DEBUG)
            {
                LootItemList dbgItems;
                loot->GetLootItemsListFor(player, dbgItems);
                std::string detail;
                for (LootItemList::const_iterator it2 = dbgItems.begin(); it2 != dbgItems.end(); ++it2)
                {
                    char buf[64];
                    snprintf(buf, sizeof(buf), " %u x%u", (*it2)->itemId, uint32((*it2)->count));
                    detail += buf;
                }
                sLog.outString("[AoeLoot]     visible items %u:%s", uint32(dbgItems.size()),
                               detail.empty() ? " (none)" : detail.c_str());
            }

            // Store eligible items and pay out gold without opening another window.
            bool storedAll = loot->AutoLootAll(player);

            if (AOE_LOOT_DEBUG)
            {
                LootItemList dbgLeft;
                loot->GetLootItemsListFor(player, dbgLeft);
                sLog.outString("[AoeLoot]     AutoLootAll=%d remaining items=%u remaining gold=%u",
                               storedAll ? 1 : 0, uint32(dbgLeft.size()), loot->GetGoldAmount());
            }

            // Inventory full: leave this corpse lootable for a retry.
            if (!storedAll)
                continue;

            if (!loot->IsLootedFor(player))
                continue;

            // Finished: remove the sparkle and let the corpse decay normally.
            creature->SetLootStatus(CREATURE_LOOT_STATUS_LOOTED);
            creature->ForceValuesUpdateAtIndex(UNIT_DYNAMIC_FLAGS);

            ++stored;
        }

        if (AOE_LOOT_DEBUG)
            sLog.outString("[AoeLoot] exit: processed=%u finished=%u", processed, stored);
    }
}
