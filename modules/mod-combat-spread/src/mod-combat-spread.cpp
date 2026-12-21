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

#include "mod-combat-spread.h"

#ifdef BUILD_ELUNA
#include "LuaEngine/LuaEngine.h"
#include "Server/Opcodes.h"
#include "Server/WorldPacket.h"
#include "Server/WorldSession.h"
#include "World/World.h"
#endif

namespace ModCombatSpread
{
    bool OnOutgoingPacket(WorldSession const* session, WorldPacket const& packet)
    {
#ifdef BUILD_ELUNA
        if (!session)
            return true;

        // The combat-spread Lua rules only need the melee white-hit packet.
        // Keep every other outgoing packet off the Eluna dispatch path.
        if (packet.GetOpcode() != SMSG_ATTACKERSTATEUPDATE)
            return true;

        if (Eluna* eluna = sWorld.GetEluna())
            return eluna->OnPacketSend(const_cast<WorldSession*>(session), packet);
#else
        (void)session;
        (void)packet;
#endif
        return true;
    }
}
