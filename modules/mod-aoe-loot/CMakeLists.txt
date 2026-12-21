# mod-aoe-loot: optional AoE corpse looting for Eluna-CMaNGOS-Classic.
# This directory is outside the upstream src tree and can be copied into
# <core>/modules/ without touching any other module.

option(BUILD_MOD_AOE_LOOT "Build the mod-aoe-loot module" ON)

if(NOT BUILD_MOD_AOE_LOOT)
    message(STATUS "Module mod-aoe-loot: disabled")
    return()
endif()

if(NOT TARGET game)
    message(FATAL_ERROR "mod-aoe-loot requires the 'game' target; include modules after add_subdirectory(src)")
endif()

set(MOD_AOE_LOOT_ROOT "${CMAKE_CURRENT_SOURCE_DIR}")

target_sources(game PRIVATE
    "${MOD_AOE_LOOT_ROOT}/src/mod-aoe-loot.cpp"
)

target_include_directories(game PRIVATE
    "${MOD_AOE_LOOT_ROOT}/include"
)

# Enables the small guarded extension point in src/game/Loot/LootHandler.cpp.
target_compile_definitions(game PRIVATE CMANGOS_MOD_AOE_LOOT)

message(STATUS "Module mod-aoe-loot: enabled")
